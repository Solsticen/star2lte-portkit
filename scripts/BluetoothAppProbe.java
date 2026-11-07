package com.portkit.bluetoothprobe;

import android.app.Instrumentation;
import android.bluetooth.*;
import android.content.*;
import android.os.Bundle;
import android.os.SystemClock;
import java.nio.charset.StandardCharsets;
import java.util.UUID;
import java.io.*;

/** Disposable normal-app probe. Only a user-owned peer supplied as an argument is used. */
public final class BluetoothAppProbe extends Instrumentation {
    private Bundle args;
    @Override public void onCreate(Bundle arguments) { super.onCreate(arguments); args=arguments; start(); }
    @Override public void onStart() {
        Bundle result=new Bundle();
        result.putInt("probe_revision",3);
        Context c=getTargetContext();
        BluetoothAdapter adapter=null;
        BroadcastReceiver receiver=null;
        BluetoothSocket socket=null;
        BluetoothServerSocket server=null;
        try {
            result.putBoolean("feature_bluetooth",c.getPackageManager().hasSystemFeature("android.hardware.bluetooth"));
            result.putBoolean("feature_ble",c.getPackageManager().hasSystemFeature("android.hardware.bluetooth_le"));
            BluetoothManager manager=c.getSystemService(BluetoothManager.class);
            adapter=manager==null?null:manager.getAdapter();
            result.putBoolean("adapter_present",adapter!=null);
            if(adapter==null)throw new IllegalStateException("No real adapter");
            result.putInt("adapter_state",adapter.getState());
            result.putBoolean("adapter_enabled",adapter.isEnabled());
            if(adapter.isEnabled()) {
                result.putBoolean("le_2m_phy",adapter.isLe2MPhySupported());
                result.putBoolean("le_coded_phy",adapter.isLeCodedPhySupported());
                result.putBoolean("le_extended_advertising",adapter.isLeExtendedAdvertisingSupported());
                if(android.os.Build.VERSION.SDK_INT>=33) {
                    result.putInt("le_audio_status",adapter.isLeAudioSupported());
                    result.putInt("le_audio_broadcast_source_status",adapter.isLeAudioBroadcastSourceSupported());
                    result.putInt("le_audio_broadcast_assistant_status",adapter.isLeAudioBroadcastAssistantSupported());
                }
            }
            String action=args.getString("action","read");
            if(!action.equals("read")) {
                if(!adapter.isEnabled())throw new IllegalStateException("Adapter not ON");
                String peer=args.getString("peer");
                if(peer==null || !BluetoothAdapter.checkBluetoothAddress(peer))throw new IllegalArgumentException("Explicit owned peer required");
                BluetoothDevice target=adapter.getRemoteDevice(peer);
                if(action.equals("scan")) {
                    final boolean[] found={false};
                    receiver=new BroadcastReceiver(){public void onReceive(Context context,Intent intent){
                        BluetoothDevice d=intent.getParcelableExtra(BluetoothDevice.EXTRA_DEVICE);
                        if(d!=null && peer.equalsIgnoreCase(d.getAddress())){
                            found[0]=true;result.putString("owned_peer_name",d.getName());
                        }
                    }};
                    if(android.os.Build.VERSION.SDK_INT>=33)c.registerReceiver(receiver,new IntentFilter(BluetoothDevice.ACTION_FOUND),Context.RECEIVER_EXPORTED);
                    else c.registerReceiver(receiver,new IntentFilter(BluetoothDevice.ACTION_FOUND));
                    result.putBoolean("discovery_started",adapter.startDiscovery());
                    long deadline=SystemClock.elapsedRealtime()+35000;
                    while(!found[0] && SystemClock.elapsedRealtime()<deadline)SystemClock.sleep(250);
                    result.putBoolean("owned_peer_found",found[0]);
                } else if(action.equals("bond-state")) {
                    result.putInt("owned_peer_bond_state",target.getBondState());
                } else if(action.equals("bond")) {
                    adapter.cancelDiscovery();
                    result.putInt("bond_before",target.getBondState());
                    if(target.getBondState()!=BluetoothDevice.BOND_BONDED)result.putBoolean("bond_requested",target.createBond());
                    long deadline=SystemClock.elapsedRealtime()+45000;
                    while(target.getBondState()!=BluetoothDevice.BOND_BONDED && SystemClock.elapsedRealtime()<deadline)SystemClock.sleep(250);
                    result.putInt("bond_after",target.getBondState());
                } else if(action.equals("server") || action.equals("client")) {
                    adapter.cancelDiscovery();
                    UUID uuid=UUID.fromString("1a0a9721-101e-4713-839b-601cbad81f48");
                    String nonce=args.getString("nonce");
                    if(nonce==null || !nonce.matches("[A-Za-z0-9_-]{8,80}"))throw new IllegalArgumentException("Nonce required");
                    if(action.equals("server")) {
                        server=adapter.listenUsingRfcommWithServiceRecord("PortKit owned-peer test",uuid);
                        socket=server.accept(45000);
                        if(!peer.equalsIgnoreCase(socket.getRemoteDevice().getAddress()))throw new SecurityException("Unexpected peer");
                        byte[] buffer=new byte[nonce.length()];
                        new DataInputStream(socket.getInputStream()).readFully(buffer);
                        if(!nonce.equals(new String(buffer,StandardCharsets.UTF_8)))throw new SecurityException("Nonce mismatch");
                        socket.getOutputStream().write(buffer);socket.getOutputStream().flush();
                        result.putBoolean("secure_rfcomm_echo",true);
                    } else {
                        socket=target.createRfcommSocketToServiceRecord(uuid);
                        final BluetoothSocket closing=socket;
                        Thread watchdog=new Thread(()->{SystemClock.sleep(40000);try{closing.close();}catch(IOException ignored){}});
                        watchdog.setDaemon(true);watchdog.start();
                        socket.connect();socket.getOutputStream().write(nonce.getBytes(StandardCharsets.UTF_8));socket.getOutputStream().flush();
                        byte[] buffer=new byte[nonce.length()];new DataInputStream(socket.getInputStream()).readFully(buffer);
                        result.putBoolean("secure_rfcomm_echo",nonce.equals(new String(buffer,StandardCharsets.UTF_8)));
                    }
                } else throw new IllegalArgumentException("Unknown action");
            }
            result.putString("status","COMPLETE");finish(-1,result);
        } catch(Throwable error) {
            result.putString("error",android.util.Log.getStackTraceString(error));finish(0,result);
        } finally {
            if(receiver!=null){try{if(adapter!=null)adapter.cancelDiscovery();c.unregisterReceiver(receiver);}catch(Exception ignored){}}
            if(socket!=null)try{socket.close();}catch(IOException ignored){}
            if(server!=null)try{server.close();}catch(IOException ignored){}
        }
    }
}
