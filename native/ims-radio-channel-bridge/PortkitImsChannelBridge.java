package com.portkit.ims;

import android.os.Binder;
import android.os.HwBinder;
import android.os.IBinder;
import android.os.IHwBinder;
import android.os.Process;
import android.os.RemoteException;
import android.os.ServiceManager;
import android.util.Log;
import com.android.internal.os.BinderInternal;
import java.util.ArrayList;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.ScheduledFuture;
import java.util.concurrent.TimeUnit;
import vendor.samsung.hardware.radio.channel.ISehRadioChannel;
import vendor.samsung.hardware.radio.channel.ISehRadioChannelCallback;
import vendor.samsung.hardware.radio.channel.V2_0.ISehChannel;
import vendor.samsung.hardware.radio.channel.V2_0.ISehChannelCallback;

/** Genuine transport forwarding only; there is no fabricated modem response. */
public final class PortkitImsChannelBridge {
    private static final String TAG = "PortkitImsChannelBridge";
    private static final String HIDL_DESCRIPTOR = "vendor.samsung.hardware.radio.channel@2.0::ISehChannel";
    private static final String[] INSTANCES = {"imsd", "imsd2"};
    private static final int IMS_UID = 1000;
    private static final int BRIDGE_UID = 1001;
    private static final long OPERATION_TIMEOUT_SECONDS = 5;
    private static final ScheduledExecutorService WATCHDOG = Executors.newSingleThreadScheduledExecutor(r -> {
        Thread t = new Thread(r, "PortkitImsWatchdog");
        t.setDaemon(true);
        return t;
    });
    private static final ArrayList<Endpoint> ENDPOINTS = new ArrayList<>();

    private static void fatal(String reason, Throwable error) {
        // Do not log payloads, subscriber IDs, SIP/authentication material or an
        // exception message which might contain those values.
        Log.e(TAG, "FATAL " + reason + (error == null ? "" : " type=" + error.getClass().getSimpleName()));
        Process.killProcess(Process.myPid());
        System.exit(71);
        throw new AssertionError("Fatal bridge shutdown returned");
    }

    private interface RemoteOperation<T> { T run() throws RemoteException; }
    private static <T> T bounded(String operation, RemoteOperation<T> work) throws RemoteException {
        ScheduledFuture<?> timeout = WATCHDOG.schedule(() -> fatal("TIMEOUT " + operation, null),
                OPERATION_TIMEOUT_SECONDS, TimeUnit.SECONDS);
        try { return work.run(); }
        finally { timeout.cancel(false); }
    }

    private static final class Client {
        final ISehRadioChannelCallback callback;
        final IBinder binder;
        final IBinder.DeathRecipient recipient;
        final long generation;
        Client(ISehRadioChannelCallback callback, IBinder.DeathRecipient recipient, long generation) {
            this.callback = callback;
            this.binder = callback.asBinder();
            this.recipient = recipient;
            this.generation = generation;
        }
    }

    private static final class Endpoint extends ISehRadioChannel.Stub {
        final String instance;
        final ISehChannel backend;
        final IHwBinder.DeathRecipient backendDeath;
        final ISehChannelCallback.Stub receiver;
        // Serialize AIDL setCallback/send, but never hold stateLock over any
        // remote invocation. HIDL setCallback can synchronously call receive.
        final Object txLock = new Object();
        final Object stateLock = new Object();
        final Object rxLock = new Object();
        Client client;
        long generation;
        long txCount;
        long rxCount;
        long unownedRxCount;

        Endpoint(String instance) throws RemoteException {
            this.instance = instance;
            IHwBinder binder = bounded(instance + " lookup", () -> HwBinder.getService(HIDL_DESCRIPTOR, instance, false));
            if (binder == null) throw new RemoteException("No genuine HIDL channel");
            backend = bounded(instance + " interface", () -> ISehChannel.asInterface(binder));
            if (backend == null) throw new RemoteException("Genuine HIDL descriptor absent");
            ArrayList<String> chain = bounded(instance + " interfaceChain", () -> backend.interfaceChain());
            if (chain == null || !chain.contains(HIDL_DESCRIPTOR)) throw new RemoteException("Wrong HIDL descriptor");
            backendDeath = cookie -> fatal("BACKEND_DEAD " + instance, null);
            boolean linked = bounded(instance + " linkToDeath", () -> backend.linkToDeath(backendDeath, 1));
            if (!linked) throw new RemoteException("HIDL death link refused");
            receiver = new ISehChannelCallback.Stub() {
                @Override public void receive(ArrayList<Byte> bytes) throws RemoteException {
                    forwardReceive(bytes);
                }
            };
            // Callback ownership is acquired only after the actual IMS AIDL
            // consumer attaches; startup never steals a HIDL callback by probe.
            Log.i(TAG, "BACKEND_CONNECTED " + instance);
        }

        private void enforceClientUid() {
            if (Binder.getCallingUid() != IMS_UID) throw new SecurityException("IMS system UID required");
        }

        @Override public int getInterfaceVersion() { return ISehRadioChannel.VERSION; }
        @Override public String getInterfaceHash() { return ISehRadioChannel.HASH; }

        @Override public void setCallback(ISehRadioChannelCallback callback) throws RemoteException {
            enforceClientUid();
            if (callback == null || callback.asBinder() == null) throw new IllegalArgumentException("Callback required");
            synchronized (txLock) {
                final long token;
                synchronized (stateLock) { token = ++generation; }
                IBinder.DeathRecipient death = () -> clientDied(token);
                Client next = new Client(callback, death, token);
                next.binder.linkToDeath(death, 0);
                Client old;
                synchronized (stateLock) {
                    old = client;
                    client = next;
                }
                if (old != null) old.binder.unlinkToDeath(old.recipient, 0);
                long identity = Binder.clearCallingIdentity();
                try {
                    // AIDL request is one-way; HIDL callback registration is
                    // synchronous. Complete it before processing a later send.
                    bounded(instance + " setCallback", () -> { backend.setCallback(receiver); return null; });
                } catch (RemoteException | RuntimeException error) {
                    fatal("BACKEND_CALLBACK_FAILURE " + instance, error);
                } finally { Binder.restoreCallingIdentity(identity); }
                Log.i(TAG, "CLIENT_ATTACHED " + instance + " generation=" + token);
            }
        }

        private void clientDied(long token) {
            synchronized (stateLock) {
                if (client == null || client.generation != token) return;
                client = null;
            }
            // Never install null or a substitute response callback in rild.
            // A new real client may attach again; packets are never queued.
            Log.i(TAG, "CLIENT_DEAD " + instance + " generation=" + token);
        }

        @Override public void send(byte[] bytes) throws RemoteException {
            enforceClientUid();
            if (bytes == null) throw new IllegalArgumentException("IPC bytes required");
            synchronized (txLock) {
                synchronized (stateLock) {
                    if (client == null) throw new RemoteException("Real IMS callback is not attached");
                }
                ArrayList<Byte> vector = new ArrayList<>(bytes.length);
                for (byte value : bytes) vector.add(value);
                long identity = Binder.clearCallingIdentity();
                try {
                    bounded(instance + " send", () -> { backend.send(vector); return null; });
                    synchronized (stateLock) { txCount++; }
                } catch (RemoteException | RuntimeException error) {
                    // Never acknowledge a failed transport by continuing with a
                    // stale handle. Process exit gives the real client binder
                    // death; no pending command is replayed after restart.
                    fatal("BACKEND_SEND_FAILURE " + instance, error);
                } finally { Binder.restoreCallingIdentity(identity); }
            }
        }

        private void forwardReceive(ArrayList<Byte> vector) throws RemoteException {
            if (vector == null) { fatal("NULL_BACKEND_FRAME " + instance, null); return; }
            synchronized (rxLock) {
                byte[] bytes = new byte[vector.size()];
                for (int i = 0; i < vector.size(); i++) {
                    Byte value = vector.get(i);
                    if (value == null) { fatal("NULL_BACKEND_BYTE " + instance, null); return; }
                    bytes[i] = value;
                }
                Client target;
                synchronized (stateLock) { target = client; }
                if (target == null) {
                    synchronized (stateLock) { unownedRxCount++; }
                    return;
                }
                try {
                    // Payload is forwarded unchanged, with no interpretation,
                    // serial substitution, synthetic result, queue or replay.
                    target.callback.receive(bytes);
                    synchronized (stateLock) { rxCount++; }
                } catch (RemoteException error) {
                    clientDied(target.generation);
                    Log.i(TAG, "CLIENT_CALLBACK_FAILURE " + instance + " generation=" + target.generation);
                }
            }
        }
    }

    public static void main(String[] args) {
        if (args.length != 0) throw new IllegalArgumentException("This bridge has exactly two pinned IMS instances");
        if (Process.myUid() != BRIDGE_UID) throw new SecurityException("Dedicated radio UID required");
        try {
            for (String instance : INSTANCES) {
                String name = ISehRadioChannel.DESCRIPTOR + "/" + instance;
                if (!ServiceManager.isDeclared(name)) throw new IllegalStateException("Implemented adapter must be in VINTF");
                if (ServiceManager.checkService(name) != null) throw new IllegalStateException("Refuse to replace an existing AIDL channel");
                ENDPOINTS.add(new Endpoint(instance));
            }
            for (Endpoint endpoint : ENDPOINTS) {
                String name = ISehRadioChannel.DESCRIPTOR + "/" + endpoint.instance;
                ServiceManager.addService(name, endpoint);
                Log.i(TAG, "AIDL_REGISTERED " + endpoint.instance + " real_backend=HIDL2.0 version=1");
            }
            WATCHDOG.scheduleAtFixedRate(() -> {
                for (Endpoint endpoint : ENDPOINTS) {
                    synchronized (endpoint.stateLock) {
                        Log.i(TAG, "STATE " + endpoint.instance + " client=" + (endpoint.client != null)
                                + " tx=" + endpoint.txCount + " rx=" + endpoint.rxCount
                                + " unowned_rx=" + endpoint.unownedRxCount);
                    }
                }
            }, 30, 30, TimeUnit.SECONDS);
            BinderInternal.joinThreadPool();
            fatal("BINDER_THREADPOOL_RETURNED", null);
        } catch (Throwable error) { fatal("STARTUP_FAILED", error); }
    }
}
