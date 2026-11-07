package com.portkit.identitytimeprobe;

import android.app.Instrumentation;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import java.io.BufferedReader;
import java.io.FileReader;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

/** Normal app UID, no permissions, no settings/keys/state mutations. */
public final class IdentityTimeAppProbe extends Instrumentation {
    private boolean custom;
    private String mode = "read";
    private long offsetSeconds = 604800;
    @Override public void onCreate(Bundle args) {
        custom = args != null && "true".equals(args.getString("expect_custom"));
        if (args != null && args.getString("mode") != null) mode = args.getString("mode");
        if (args != null && args.getString("offset_seconds") != null)
            offsetSeconds = Long.parseLong(args.getString("offset_seconds"));
        super.onCreate(args); start();
    }
    @Override public void onStart() {
        Bundle out = new Bundle();
        try {
            android.content.SharedPreferences prefs = getTargetContext().getSharedPreferences("owned_crypto_test", 0);
            java.security.KeyStore store = java.security.KeyStore.getInstance("AndroidKeyStore");
            store.load(null);
            String alias = "portkit_identity_time_owned_aes";
            if ("cleanup_keys".equals(mode)) {
                if (store.containsAlias(alias)) store.deleteEntry(alias);
                if (!prefs.edit().clear().commit()) throw new Exception("Test preference cleanup failed");
                out.putString("result", "OWN_KEY_REMOVED"); finish(-1, out); return;
            }
            if ("prepare_keys".equals(mode)) {
                if (store.containsAlias(alias)) throw new Exception("Owned test alias already exists; no replacement");
                javax.crypto.KeyGenerator gen = javax.crypto.KeyGenerator.getInstance("AES", "AndroidKeyStore");
                gen.init(new android.security.keystore.KeyGenParameterSpec.Builder(alias,
                        android.security.keystore.KeyProperties.PURPOSE_ENCRYPT | android.security.keystore.KeyProperties.PURPOSE_DECRYPT)
                        .setBlockModes("GCM").setEncryptionPaddings("NoPadding").build());
                javax.crypto.SecretKey key = gen.generateKey();
                javax.crypto.Cipher cipher = javax.crypto.Cipher.getInstance("AES/GCM/NoPadding");
                cipher.init(javax.crypto.Cipher.ENCRYPT_MODE, key);
                byte[] encrypted = cipher.doFinal("owned-uptime-key-check".getBytes("UTF-8"));
                if (!prefs.edit().putString("iv", android.util.Base64.encodeToString(cipher.getIV(), 0))
                        .putString("cipher", android.util.Base64.encodeToString(encrypted, 0)).commit())
                    throw new Exception("Test ciphertext persistence failed");
            }
            if ("prepare_keys".equals(mode) || "verify_keys".equals(mode)) {
                javax.crypto.SecretKey key = (javax.crypto.SecretKey) store.getKey(alias, null);
                if (key == null) throw new Exception("Owned key missing");
                javax.crypto.SecretKeyFactory fac = javax.crypto.SecretKeyFactory.getInstance("AES", "AndroidKeyStore");
                android.security.keystore.KeyInfo info = (android.security.keystore.KeyInfo) fac.getKeySpec(key, android.security.keystore.KeyInfo.class);
                out.putString("key_security_level", String.valueOf(info.getSecurityLevel()));
                byte[] iv = android.util.Base64.decode(prefs.getString("iv", ""), 0);
                byte[] encrypted = android.util.Base64.decode(prefs.getString("cipher", ""), 0);
                javax.crypto.Cipher cipher = javax.crypto.Cipher.getInstance("AES/GCM/NoPadding");
                cipher.init(javax.crypto.Cipher.DECRYPT_MODE, key, new javax.crypto.spec.GCMParameterSpec(128, iv));
                boolean decrypt = "owned-uptime-key-check".equals(new String(cipher.doFinal(encrypted), "UTF-8"));
                out.putString("old_ciphertext_decrypt", String.valueOf(decrypt));
                if (!decrypt || info.getSecurityLevel() != 1) throw new Exception("Owned TEE crypto check failed");
            }
            out.putString("uid", String.valueOf(android.os.Process.myUid()));
            out.putString("model", Build.MODEL);
            out.putString("device", Build.DEVICE);
            out.putString("product", Build.PRODUCT);
            out.putString("fingerprint", Build.FINGERPRINT);
            long uptime = SystemClock.uptimeMillis();
            long elapsed = SystemClock.elapsedRealtime();
            long nano = System.nanoTime();
            out.putString("uptime_ms", String.valueOf(uptime));
            out.putString("requested_offset_seconds", String.valueOf(offsetSeconds));
            out.putString("legacy_int32_margin_ms", String.valueOf((long) Integer.MAX_VALUE - uptime));
            out.putString("elapsed_ms", String.valueOf(elapsed));
            out.putString("nano_time", String.valueOf(nano));
            double proc = -1;
            try (BufferedReader r = new BufferedReader(new FileReader("/proc/uptime"))) {
                proc = Double.parseDouble(r.readLine().split(" ")[0]);
            } catch (java.io.IOException denied) {
                // Android blocks this file for ordinary app UIDs on the baseline.
                // Report that restriction; do not weaken SELinux for this probe.
                out.putString("proc_access", "UNAVAILABLE: " + denied.toString());
            }
            out.putString("proc_uptime_seconds", String.valueOf(proc));
            boolean sources = (proc < 0 || Math.abs(proc * 1000 - elapsed) < 1000)
                    && Math.abs(nano / 1000000 - uptime) < 1000;
            out.putString("clock_sources_agree", String.valueOf(sources));
            CountDownLatch fired = new CountDownLatch(1);
            long wall = System.currentTimeMillis();
            long start = SystemClock.elapsedRealtime();
            new Handler(Looper.getMainLooper()).postDelayed(() -> fired.countDown(), 1200);
            boolean callback = fired.await(6, TimeUnit.SECONDS);
            long delta = SystemClock.elapsedRealtime() - start;
            long wallDelta = System.currentTimeMillis() - wall;
            out.putString("handler_fired", String.valueOf(callback));
            out.putString("elapsed_delta_ms", String.valueOf(delta));
            out.putString("wall_delta_ms", String.valueOf(wallDelta));
            boolean timing = callback && delta >= 1100 && delta < 5000 && Math.abs(delta-wallDelta) < 1000;
            boolean identity = "SM-S947B".equals(Build.MODEL) && "m2s".equals(Build.DEVICE) && "m2sxxx".equals(Build.PRODUCT);
            boolean offset = uptime >= offsetSeconds * 1000L && elapsed >= offsetSeconds * 1000L
                    && (proc < 0 || proc >= offsetSeconds);
            boolean ok = sources && timing && (!custom || identity && offset);
            out.putString("expected_custom", String.valueOf(custom));
            out.putString("profile_identity_ok", String.valueOf(identity));
            out.putString("offset_present", String.valueOf(offset));
            out.putString("result", ok ? "PASS" : "FAIL");
            finish(ok ? -1 : 1, out);
        } catch (Throwable e) {
            out.putString("error", android.util.Log.getStackTraceString(e));
            finish(1, out);
        }
    }
}
