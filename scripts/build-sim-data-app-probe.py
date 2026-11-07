#!/usr/bin/env python3
"""Offline build of a disposable cellular-default DNS/HTTPS probe.

No phone operations. At runtime, it performs the one explicit example.com test
only when the active default network is cellular (not Wi-Fi/VPN).
"""
from pathlib import Path
import hashlib
import json
import subprocess
import zipfile

K = Path('/home/mkla1111/s9-port-build/port-kit')
U = K / 'workspace/un1ca'
R = K / 'inspect/phonefarm-consistency'
A = K / 'inspect/sim-restore-20261009/data-app-probe'
A.mkdir(parents=True, exist_ok=True)
for directory in ('classes', 'dex'):
    (A / directory).mkdir(exist_ok=True)

manifest = '''<manifest xmlns:android="http://schemas.android.com/apk/res/android"
 package="com.portkit.simdataprobe" android:versionCode="1" android:versionName="1">
 <uses-sdk android:minSdkVersion="31" android:targetSdkVersion="35"/>
 <uses-permission android:name="android.permission.ACCESS_NETWORK_STATE"/>
 <uses-permission android:name="android.permission.INTERNET"/>
 <application android:hasCode="true" android:debuggable="true" android:allowBackup="false"
  android:usesCleartextTraffic="false" android:label="PortKit disposable cellular data probe">
  <activity android:name=".SimDataProbeActivity" android:exported="true"
   android:excludeFromRecents="true" android:theme="@android:style/Theme.Material.Light.NoActionBar"/>
 </application>
</manifest>
'''

source = r'''package com.portkit.simdataprobe;

import android.app.Activity;
import android.net.ConnectivityManager;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.os.Bundle;
import android.os.SystemClock;
import android.util.Log;
import android.widget.TextView;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.net.InetAddress;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.Optional;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import javax.net.ssl.HttpsURLConnection;
import javax.net.ssl.SSLSession;

public final class SimDataProbeActivity extends Activity {
    private static final String TAG = "PortKitSimDataProbe";

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        TextView view = new TextView(this);
        view.setText("Testing default cellular DNS and one HTTPS request to example.com. No identifiers collected.");
        view.setPadding(24, 24, 24, 24);
        setContentView(view);
        new Thread(() -> collect(), "portkit-cellular-test").start();
    }

    private static JSONObject networkSummary(ConnectivityManager manager) throws Exception {
        Network active = manager.getActiveNetwork();
        NetworkCapabilities caps = active == null ? null : manager.getNetworkCapabilities(active);
        JSONObject result = new JSONObject().put("active", active != null)
            .put("capabilities_available", caps != null);
        if (caps == null) return result.put("cellular_only", false);
        JSONArray transports = new JSONArray();
        if (caps.hasTransport(NetworkCapabilities.TRANSPORT_CELLULAR)) transports.put("CELLULAR");
        if (caps.hasTransport(NetworkCapabilities.TRANSPORT_WIFI)) transports.put("WIFI");
        if (caps.hasTransport(NetworkCapabilities.TRANSPORT_VPN)) transports.put("VPN");
        if (caps.hasTransport(NetworkCapabilities.TRANSPORT_ETHERNET)) transports.put("ETHERNET");
        if (caps.hasTransport(NetworkCapabilities.TRANSPORT_BLUETOOTH)) transports.put("BLUETOOTH");
        return result.put("transports", transports)
            .put("internet", caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET))
            .put("validated", caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_VALIDATED))
            .put("cellular_only", caps.hasTransport(NetworkCapabilities.TRANSPORT_CELLULAR)
                && !caps.hasTransport(NetworkCapabilities.TRANSPORT_WIFI)
                && !caps.hasTransport(NetworkCapabilities.TRANSPORT_VPN));
    }

    private static boolean sameCellularDefault(ConnectivityManager manager, Network original) {
        Network active = manager.getActiveNetwork();
        if (original == null || active == null || !active.equals(original)) return false;
        NetworkCapabilities caps = manager.getNetworkCapabilities(active);
        return caps != null && caps.hasTransport(NetworkCapabilities.TRANSPORT_CELLULAR)
            && !caps.hasTransport(NetworkCapabilities.TRANSPORT_WIFI)
            && !caps.hasTransport(NetworkCapabilities.TRANSPORT_VPN);
    }

    private void save(JSONObject report) throws Exception {
        byte[] encoded = (report.toString(2) + "\n").getBytes(StandardCharsets.UTF_8);
        File temporary = new File(getFilesDir(), "report.json.tmp");
        try (FileOutputStream output = new FileOutputStream(temporary)) {
            output.write(encoded);
            output.getFD().sync();
        }
        if (!temporary.renameTo(new File(getFilesDir(), "report.json")))
            throw new java.io.IOException("Report rename failed");
    }

    private void collect() {
        long start = SystemClock.elapsedRealtime();
        JSONObject report = new JSONObject();
        HttpsURLConnection connection = null;
        ExecutorService resolver = Executors.newSingleThreadExecutor();
        try {
            report.put("schema", 1).put("status", "RUNNING")
                .put("host", "example.com").put("https_url", "https://example.com/")
                .put("dns_started", false).put("https_started", false);
            save(report);
            ConnectivityManager manager = getSystemService(ConnectivityManager.class);
            if (manager == null) {
                report.put("status", "SKIP_NO_CONNECTIVITY_MANAGER");
                save(report);
                return;
            }
            Network initial = manager.getActiveNetwork();
            report.put("network_before", networkSummary(manager));
            if (!sameCellularDefault(manager, initial)) {
                report.put("status", "SKIP_NON_CELLULAR_DEFAULT");
                save(report);
                return;
            }

            // Normal platform default DNS. Output only count/success, never resolved addresses.
            report.put("dns_started", true);
            save(report);
            Future<InetAddress[]> query = resolver.submit(() -> InetAddress.getAllByName("example.com"));
            InetAddress[] addresses;
            try {
                addresses = query.get(5, TimeUnit.SECONDS);
            } catch (Throwable problem) {
                query.cancel(true);
                Throwable cause = problem.getCause() == null ? problem : problem.getCause();
                report.put("dns", new JSONObject().put("success", false)
                    .put("error", cause.getClass().getSimpleName()));
                report.put("status", "FAIL_DNS");
                save(report);
                return;
            }
            report.put("dns", new JSONObject().put("success", addresses.length > 0)
                .put("address_count", addresses.length));
            if (addresses.length == 0) {
                report.put("status", "FAIL_DNS_EMPTY");
                save(report);
                return;
            }
            if (!sameCellularDefault(manager, initial)) {
                report.put("status", "FAIL_DEFAULT_NETWORK_CHANGED_BEFORE_HTTPS");
                save(report);
                return;
            }

            // Platform defaults retain normal trust store and hostname verification.
            // Never set SSL socket factory, trust manager or hostname verifier.
            connection = (HttpsURLConnection)new URL("https://example.com/").openConnection();
            connection.setRequestMethod("GET");
            connection.setConnectTimeout(5000);
            connection.setReadTimeout(5000);
            connection.setInstanceFollowRedirects(false);
            connection.setUseCaches(false);
            report.put("https_started", true);
            save(report);
            int code = connection.getResponseCode();
            JSONObject https = new JSONObject().put("http_code", code)
                .put("cipher_suite", connection.getCipherSuite());
            try {
                Optional<SSLSession> session = connection.getSSLSession();
                if (session.isPresent()) https.put("tls_protocol", session.get().getProtocol());
                else https.put("tls_protocol_available", false);
            } catch (Throwable protocolUnavailable) {
                https.put("tls_protocol_available", false)
                    .put("tls_protocol_error", protocolUnavailable.getClass().getSimpleName());
            }
            int completedBytes = 0;
            InputStream input = code >= 400 ? connection.getErrorStream() : connection.getInputStream();
            if (input != null) {
                try (InputStream body = input) {
                    byte[] buffer = new byte[256];
                    while (completedBytes < 256) {
                        int count = body.read(buffer, 0, 256 - completedBytes);
                        if (count == -1) break;
                        completedBytes += count;
                    }
                }
            }
            https.put("completed_body_bytes", completedBytes).put("body_read_limit_bytes", 256);
            report.put("https", https).put("network_after", networkSummary(manager));
            boolean unchanged = sameCellularDefault(manager, initial);
            report.put("same_cellular_default_after", unchanged);
            report.put("status", !unchanged ? "FAIL_DEFAULT_NETWORK_CHANGED_AFTER_HTTPS"
                : code == 200 && completedBytes > 0 ? "PASS" : "FAIL_HTTP_RESPONSE");
            report.put("duration_ms", SystemClock.elapsedRealtime() - start);
            save(report);
            Log.i(TAG, "REPORT_COMPLETE status=" + report.getString("status"));
        } catch (Throwable problem) {
            try {
                report.put("status", "FAIL_EXCEPTION").put("error", problem.getClass().getSimpleName())
                    .put("duration_ms", SystemClock.elapsedRealtime() - start);
                save(report);
            } catch (Exception ignored) { }
            Log.e(TAG, "REPORT_FAILED " + problem.getClass().getSimpleName());
        } finally {
            if (connection != null) connection.disconnect();
            resolver.shutdownNow();
            runOnUiThread(() -> finish());
        }
    }
}
'''

(A / 'AndroidManifest.xml').write_text(manifest)
(A / 'SimDataProbeActivity.java').write_text(source)
subprocess.run(['javac', '-source', '8', '-target', '8', '-cp', str(R / 'android-36.jar'),
                '-d', str(A / 'classes'), str(A / 'SimDataProbeActivity.java')], check=True)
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
apk = A / 'sim-data-app-probe.apk'
subprocess.run(['java', '-cp', classpath + ':' + str(K / 'workspace/apksig-helper'),
                'SignDiagnosticOverlay', str(A / 'unsigned.apk'), str(apk),
                str(U / 'security/aosp_testkey.pk8'), str(U / 'security/aosp_testkey.x509.pem')], check=True)
receipt = {
    'apk': str(apk), 'bytes': apk.stat().st_size,
    'sha256': hashlib.sha256(apk.read_bytes()).hexdigest(),
    'package': 'com.portkit.simdataprobe', 'activity': 'com.portkit.simdataprobe/.SimDataProbeActivity',
    'permissions': ['android.permission.ACCESS_NETWORK_STATE', 'android.permission.INTERNET'],
    'default_transport_required': 'CELLULAR without WIFI/VPN',
    'dns_host': 'example.com', 'https_url': 'https://example.com/',
    'dns_timeout_seconds': 5, 'connect_timeout_seconds': 5, 'read_timeout_seconds': 5,
    'body_read_limit_bytes': 256, 'redirects': False, 'tls_override': False,
    'identifiers_collected': False, 'installed_on_device': False,
    'source_sha256': hashlib.sha256(source.encode()).hexdigest(),
}
(A / 'build-lock.json').write_text(json.dumps(receipt, indent=2) + '\n')
print(json.dumps(receipt, indent=2))
