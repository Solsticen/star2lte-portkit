#!/usr/bin/env python3
"""Build a disposable, ordinary-app SIM/Connectivity API probe on the VPS.

No phone access, private subscriber identifiers, outbound traffic, or state writes.
The only runtime permission is READ_PHONE_STATE. Android app storage is used only
for its own JSON report. No platform shared UID / privileged installation.
"""
from pathlib import Path
import hashlib
import json
import subprocess
import zipfile

K = Path('/home/mkla1111/s9-port-build/port-kit')
U = K / 'workspace/un1ca'
R = K / 'inspect/phonefarm-consistency'
A = K / 'inspect/sim-restore-20261009/app-probe'
A.mkdir(parents=True, exist_ok=True)
for directory in ('classes', 'dex'):
    (A / directory).mkdir(exist_ok=True)

manifest = '''<manifest xmlns:android="http://schemas.android.com/apk/res/android"
 package="com.portkit.simprobe" android:versionCode="1" android:versionName="1">
 <uses-sdk android:minSdkVersion="31" android:targetSdkVersion="35"/>
 <uses-permission android:name="android.permission.READ_PHONE_STATE"/>
 <uses-permission android:name="android.permission.ACCESS_NETWORK_STATE"/>
 <uses-feature android:name="android.hardware.telephony" android:required="false"/>
 <application android:hasCode="true" android:debuggable="true"
  android:allowBackup="false" android:label="PortKit disposable SIM probe">
  <activity android:name=".SimProbeActivity" android:exported="true"
   android:excludeFromRecents="true" android:theme="@android:style/Theme.Material.Light.NoActionBar"/>
 </application>
</manifest>
'''

source = r'''package com.portkit.simprobe;

import android.Manifest;
import android.app.Activity;
import android.content.pm.PackageManager;
import android.net.ConnectivityManager;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.os.Bundle;
import android.os.SystemClock;
import android.telephony.NetworkRegistrationInfo;
import android.telephony.ServiceState;
import android.telephony.SubscriptionInfo;
import android.telephony.SubscriptionManager;
import android.telephony.TelephonyManager;
import android.util.Log;
import android.widget.TextView;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.File;
import java.io.FileOutputStream;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.concurrent.Callable;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;

public final class SimProbeActivity extends Activity {
    private static final String TAG = "PortKitSimProbe";
    private final ExecutorService apiPool = Executors.newFixedThreadPool(4);

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        TextView view = new TextView(this);
        view.setText("Collecting ordinary-app SIM/network API state. No numbers, identifiers, location or traffic.");
        view.setPadding(24, 24, 24, 24);
        setContentView(view);
        new Thread(() -> collect(), "portkit-sim-collector").start();
    }

    // Every API is bounded; errors contain only the exception class, never its message.
    private Object query(Callable<Object> operation) {
        Future<Object> task = apiPool.submit(operation);
        try {
            Object value = task.get(1500, TimeUnit.MILLISECONDS);
            return value == null ? JSONObject.NULL : value;
        } catch (Throwable problem) {
            task.cancel(true);
            Throwable cause = problem.getCause() == null ? problem : problem.getCause();
            JSONObject error = new JSONObject();
            try { error.put("error", cause.getClass().getSimpleName()); } catch (Exception ignored) { }
            return error;
        }
    }

    private static String simStateName(int state) {
        switch (state) {
            case TelephonyManager.SIM_STATE_ABSENT: return "ABSENT";
            case TelephonyManager.SIM_STATE_PIN_REQUIRED: return "PIN_REQUIRED";
            case TelephonyManager.SIM_STATE_PUK_REQUIRED: return "PUK_REQUIRED";
            case TelephonyManager.SIM_STATE_NETWORK_LOCKED: return "NETWORK_LOCKED";
            case TelephonyManager.SIM_STATE_READY: return "READY";
            case TelephonyManager.SIM_STATE_NOT_READY: return "NOT_READY";
            case TelephonyManager.SIM_STATE_PERM_DISABLED: return "PERM_DISABLED";
            case TelephonyManager.SIM_STATE_CARD_IO_ERROR: return "CARD_IO_ERROR";
            case TelephonyManager.SIM_STATE_CARD_RESTRICTED: return "CARD_RESTRICTED";
            default: return "UNKNOWN";
        }
    }

    private static String serviceStateName(int state) {
        switch (state) {
            case ServiceState.STATE_IN_SERVICE: return "IN_SERVICE";
            case ServiceState.STATE_OUT_OF_SERVICE: return "OUT_OF_SERVICE";
            case ServiceState.STATE_EMERGENCY_ONLY: return "EMERGENCY_ONLY";
            case ServiceState.STATE_POWER_OFF: return "POWER_OFF";
            default: return "UNKNOWN";
        }
    }

    private JSONObject serviceState(TelephonyManager manager) throws Exception {
        // The location-redacted public API is explicit; never call toString or cell identity APIs.
        ServiceState state = manager.getServiceState(TelephonyManager.INCLUDE_LOCATION_DATA_NONE);
        if (state == null) return new JSONObject().put("available", false);
        JSONObject report = new JSONObject().put("available", true)
            .put("state", state.getState()).put("state_name", serviceStateName(state.getState()));
        JSONArray registration = new JSONArray();
        for (NetworkRegistrationInfo info : state.getNetworkRegistrationInfoList()) {
            registration.put(new JSONObject().put("domain", info.getDomain())
                .put("transport", info.getTransportType())
                .put("rat", info.getAccessNetworkTechnology())
                .put("registered", info.isRegistered())
                .put("searching", info.isSearching())
                .put("roaming", info.isRoaming())
                .put("reject_cause", info.getRejectCause()));
        }
        return report.put("registration", registration);
    }

    private JSONObject phoneState(TelephonyManager manager) throws Exception {
        JSONObject phone = new JSONObject();
        phone.put("operator_name", query(() -> manager.getNetworkOperatorName()));
        phone.put("data_network_type", query(() -> manager.getDataNetworkType()));
        phone.put("voice_network_type", query(() -> manager.getVoiceNetworkType()));
        phone.put("data_state", query(() -> manager.getDataState()));
        phone.put("data_enabled", query(() -> manager.isDataEnabled()));
        phone.put("service_state", query(() -> serviceState(manager)));
        return phone;
    }

    private JSONObject networkState(ConnectivityManager manager) throws Exception {
        Network active = manager.getActiveNetwork();
        JSONObject report = new JSONObject().put("active", active != null);
        if (active == null) return report;
        NetworkCapabilities caps = manager.getNetworkCapabilities(active);
        report.put("capabilities_available", caps != null);
        if (caps == null) return report;
        JSONArray transports = new JSONArray();
        if (caps.hasTransport(NetworkCapabilities.TRANSPORT_CELLULAR)) transports.put("CELLULAR");
        if (caps.hasTransport(NetworkCapabilities.TRANSPORT_WIFI)) transports.put("WIFI");
        if (caps.hasTransport(NetworkCapabilities.TRANSPORT_ETHERNET)) transports.put("ETHERNET");
        if (caps.hasTransport(NetworkCapabilities.TRANSPORT_VPN)) transports.put("VPN");
        if (caps.hasTransport(NetworkCapabilities.TRANSPORT_BLUETOOTH)) transports.put("BLUETOOTH");
        // Do not serialize capabilities: that can expose SSID/subscription/network identifiers.
        return report.put("transports", transports)
            .put("internet", caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET))
            .put("validated", caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_VALIDATED));
    }

    private void save(JSONObject report) throws Exception {
        byte[] encoded = (report.toString(2) + "\n").getBytes(StandardCharsets.UTF_8);
        File temporary = new File(getFilesDir(), "report.json.tmp");
        try (FileOutputStream output = new FileOutputStream(temporary)) {
            output.write(encoded);
            output.getFD().sync();
        }
        File destination = new File(getFilesDir(), "report.json");
        if (!temporary.renameTo(destination)) throw new java.io.IOException("Report rename failed");
    }

    private void collect() {
        long started = SystemClock.elapsedRealtime();
        JSONObject report = new JSONObject();
        try {
            report.put("schema", 1).put("status", "RUNNING")
                .put("read_phone_state_granted", checkSelfPermission(Manifest.permission.READ_PHONE_STATE) == PackageManager.PERMISSION_GRANTED);
            save(report);
            final TelephonyManager phone = getSystemService(TelephonyManager.class);
            final SubscriptionManager subscriptions = getSystemService(SubscriptionManager.class);
            final ConnectivityManager network = getSystemService(ConnectivityManager.class);
            JSONObject features = new JSONObject();
            String[] names = {"android.hardware.telephony", "android.hardware.telephony.gsm",
                "android.hardware.telephony.calling", "android.hardware.telephony.data",
                "android.hardware.telephony.messaging", "android.hardware.telephony.radio.access",
                "android.hardware.telephony.subscription", "android.software.telecom",
                "android.hardware.telephony.ims", "android.hardware.telephony.euicc"};
            for (String name : names) features.put(name, getPackageManager().hasSystemFeature(name));
            report.put("features", features);
            if (phone == null) {
                report.put("telephony_available", false);
            } else {
                report.put("telephony_available", true);
                Object count = query(() -> phone.getActiveModemCount());
                report.put("active_modem_count", count);
                int slots = count instanceof Integer ? Math.max(1, Math.min(4, (Integer)count)) : 2;
                JSONArray sims = new JSONArray();
                for (int slot = 0; slot < slots; slot++) {
                    final int index = slot;
                    Object state = query(() -> phone.getSimState(index));
                    JSONObject sim = new JSONObject().put("slot", index).put("state", state);
                    if (state instanceof Integer) sim.put("state_name", simStateName((Integer)state));
                    sims.put(sim);
                }
                report.put("sims", sims);
                report.put("voice_capable", query(() -> phone.isVoiceCapable()));
                report.put("sms_capable", query(() -> phone.isSmsCapable()));
                report.put("data_capable", query(() -> phone.isDataCapable()));
                report.put("default_phone", phoneState(phone));
            }
            save(report);
            if (subscriptions == null) {
                report.put("subscriptions_available", false);
            } else {
                report.put("subscriptions_available", true);
                report.put("active_subscription_count", query(() -> subscriptions.getActiveSubscriptionInfoCount()));
                // Use the IDs only internally to construct a per-subscription API client.
                // No SubscriptionInfo object/ID/number/card or subscriber identity is serialized.
                Object result = query(() -> subscriptions.getActiveSubscriptionInfoList());
                if (result instanceof List) {
                    JSONArray active = new JSONArray();
                    for (Object object : ((List<?>) result)) {
                        SubscriptionInfo info = (SubscriptionInfo)object;
                        JSONObject sub = new JSONObject().put("slot", info.getSimSlotIndex());
                        if (phone != null) sub.put("phone", phoneState(phone.createForSubscriptionId(info.getSubscriptionId())));
                        active.put(sub);
                    }
                    report.put("active_subscriptions", active);
                } else {
                    report.put("active_subscriptions", result);
                }
            }
            report.put("network", network == null ? JSONObject.NULL : query(() -> networkState(network)));
            report.put("status", "COMPLETE").put("duration_ms", SystemClock.elapsedRealtime() - started);
            save(report);
            Log.i(TAG, "REPORT_COMPLETE duration_ms=" + (SystemClock.elapsedRealtime() - started));
        } catch (Throwable problem) {
            try {
                report.put("status", "FAILED").put("error", problem.getClass().getSimpleName());
                save(report);
            } catch (Exception ignored) { }
            Log.e(TAG, "REPORT_FAILED " + problem.getClass().getSimpleName());
        } finally {
            apiPool.shutdownNow();
            runOnUiThread(() -> finish());
        }
    }
}
'''

(A / 'AndroidManifest.xml').write_text(manifest)
(A / 'SimProbeActivity.java').write_text(source)
subprocess.run(['javac', '-source', '8', '-target', '8', '-cp', str(R / 'android-36.jar'),
                '-d', str(A / 'classes'), str(A / 'SimProbeActivity.java')], check=True)
classes = [str(path) for path in (A / 'classes').rglob('*.class')]
subprocess.run(['java', '-cp', str(K / 'inspect/keystore-probe/r8-8.3.37.jar'),
                'com.android.tools.r8.D8', '--min-api', '31', '--lib', str(R / 'android-36.jar'),
                '--output', str(A / 'dex')] + classes, check=True)
aapt = U / 'external/apktool/brut.apktool/apktool-lib/build/resources/main/prebuilt/linux/aapt2'
subprocess.run([str(aapt), 'link', '-o', str(A / 'unsigned.apk'), '--manifest',
                str(A / 'AndroidManifest.xml'), '-I', str(R / 'android-36.jar')], check=True)
with zipfile.ZipFile(A / 'unsigned.apk', 'a', compression=zipfile.ZIP_DEFLATED) as archive:
    archive.write(A / 'dex/classes.dex', 'classes.dex')
classpath = (K / 'workspace/apksig-helper/apksig-classpath.txt').read_text().strip()
apk = A / 'sim-app-probe.apk'
subprocess.run(['java', '-cp', classpath + ':' + str(K / 'workspace/apksig-helper'),
                'SignDiagnosticOverlay', str(A / 'unsigned.apk'), str(apk),
                str(U / 'security/aosp_testkey.pk8'), str(U / 'security/aosp_testkey.x509.pem')], check=True)
digest = hashlib.sha256(apk.read_bytes()).hexdigest()
receipt = {
    'apk': str(apk), 'bytes': apk.stat().st_size, 'sha256': digest,
    'package': 'com.portkit.simprobe', 'activity': 'com.portkit.simprobe/.SimProbeActivity',
    'permissions': ['android.permission.READ_PHONE_STATE', 'android.permission.ACCESS_NETWORK_STATE'],
    'private_identifiers': False, 'outbound_network_requests': False,
    'installed_on_device': False,
    'source_sha256': hashlib.sha256(source.encode()).hexdigest(),
}
(A / 'build-lock.json').write_text(json.dumps(receipt, indent=2) + '\n')
print(json.dumps(receipt, indent=2))
