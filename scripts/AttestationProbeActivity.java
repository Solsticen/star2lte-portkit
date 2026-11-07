package com.portkit.attestationprobe;

import android.app.Activity;
import android.os.Build;
import android.os.Bundle;
import android.os.Process;
import android.os.SystemClock;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyInfo;
import android.security.keystore.KeyProperties;
import android.util.Base64;
import android.util.Log;
import android.widget.TextView;
import java.io.File;
import java.io.FileOutputStream;
import java.nio.charset.StandardCharsets;
import java.security.KeyFactory;
import java.security.KeyPair;
import java.security.KeyPairGenerator;
import java.security.KeyStore;
import java.security.SecureRandom;
import java.security.Signature;
import java.security.cert.Certificate;
import java.security.spec.ECGenParameterSpec;
import java.util.UUID;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;
import org.json.JSONArray;
import org.json.JSONObject;

/** Genuine AndroidKeyStore app probe. No network, IDs, imported keys or shared UID. */
public final class AttestationProbeActivity extends Activity {
    private static final String TAG = "PortKitAttestProbe";
    private static final AtomicBoolean ACTIVE = new AtomicBoolean(false);
    private final Object reportLock = new Object();
    private final JSONObject report = new JSONObject();
    private final ScheduledExecutorService watchdog = Executors.newSingleThreadScheduledExecutor();
    private final AtomicBoolean deadlineExpired = new AtomicBoolean(false);
    private final AtomicBoolean complete = new AtomicBoolean(false);
    private long started;

    @Override public void onCreate(Bundle saved) {
        super.onCreate(saved);
        TextView view = new TextView(this);
        view.setPadding(24, 24, 24, 24);
        view.setText("Testing genuine EC and RSA attestation with two disposable app keys. No network or device identifiers. Read the private report with run-as after completion.");
        setContentView(view);
        if (!ACTIVE.compareAndSet(false, true)) {
            view.setText("A diagnostic is already running in this app process; no second test started.");
            watchdog.shutdownNow();
            return;
        }
        started = SystemClock.elapsedRealtime();
        watchdog.schedule(() -> {
            if (!complete.get()) {
                deadlineExpired.set(true);
                try {
                    synchronized (reportLock) {
                        if (complete.get()) return;
                        report.put("status", "TIMEOUT_PENDING_CLEANUP");
                        report.put("deadline_ms", 90000);
                        report.put("cleanup_complete", false);
                        report.put("duration_ms", SystemClock.elapsedRealtime() - started);
                        saveLocked();
                    }
                    Log.w(TAG, "TIMEOUT_PENDING_CLEANUP; Binder work may still finish; no retry started");
                } catch (Exception failure) {
                    Log.e(TAG, "TIMEOUT_REPORT_WRITE_FAILED " + failure.getClass().getName());
                }
            }
        }, 90, TimeUnit.SECONDS);
        new Thread(this::collect, "portkit-genuine-attestation").start();
    }

    private void saveLocked() throws Exception {
        File temporary = new File(getFilesDir(), "report.json.tmp");
        try (FileOutputStream stream = new FileOutputStream(temporary)) {
            stream.write((report.toString(2) + "\n").getBytes(StandardCharsets.UTF_8));
            stream.getFD().sync();
        }
        if (!temporary.renameTo(new File(getFilesDir(), "report.json"))) {
            throw new java.io.IOException("Owned report rename failed");
        }
    }

    private void stage(JSONObject result, String value) throws Exception {
        synchronized (reportLock) {
            result.put("stage", value);
            report.put("duration_ms", SystemClock.elapsedRealtime() - started);
            saveLocked();
        }
    }

    private JSONArray failures(Throwable problem) {
        JSONArray list = new JSONArray();
        for (int depth = 0; problem != null && depth < 6; depth++, problem = problem.getCause()) {
            JSONObject item = new JSONObject();
            try {
                item.put("class", problem.getClass().getName());
                if (Build.VERSION.SDK_INT >= 33 && problem instanceof android.security.KeyStoreException) {
                    item.put("keystore_numeric_error_code", ((android.security.KeyStoreException)problem).getNumericErrorCode());
                }
            } catch (Exception ignored) { }
            list.put(item);
        }
        return list;
    }

    private JSONObject runAlgorithm(String algorithm) throws Exception {
        final String alias = "portkit_app_attest_" + algorithm.toLowerCase() + "_" + UUID.randomUUID();
        JSONObject result = new JSONObject().put("algorithm", algorithm)
            .put("owned_alias", alias).put("status", "RUNNING")
            .put("cleanup", "PENDING");
        synchronized (reportLock) {
            report.getJSONArray("tests").put(result);
            saveLocked();
        }
        KeyStore store = null;
        boolean ownsAlias = false;
        long algorithmStarted = SystemClock.elapsedRealtime();
        try {
            stage(result, "OPEN_KEYSTORE");
            store = KeyStore.getInstance("AndroidKeyStore");
            store.load(null);
            stage(result, "CHECK_OWN_ALIAS_COLLISION");
            if (store.containsAlias(alias)) throw new IllegalStateException("Diagnostic alias collision");
            // Reserve responsibility for this random, collision-checked name before generation.
            ownsAlias = true;
            byte[] challenge = new byte[32];
            new SecureRandom().nextBytes(challenge);
            synchronized (reportLock) {
                result.put("challenge_base64", Base64.encodeToString(challenge, Base64.NO_WRAP));
                result.put("challenge_bytes", challenge.length);
            }
            KeyGenParameterSpec.Builder builder = new KeyGenParameterSpec.Builder(alias,
                KeyProperties.PURPOSE_SIGN | KeyProperties.PURPOSE_VERIFY)
                .setDigests(KeyProperties.DIGEST_SHA256)
                .setAttestationChallenge(challenge)
                .setUserAuthenticationRequired(false);
            String signatureAlgorithm;
            if ("EC".equals(algorithm)) {
                builder.setAlgorithmParameterSpec(new ECGenParameterSpec("secp256r1"));
                signatureAlgorithm = "SHA256withECDSA";
            } else {
                builder.setKeySize(2048).setSignaturePaddings(KeyProperties.SIGNATURE_PADDING_RSA_PKCS1);
                signatureAlgorithm = "SHA256withRSA";
            }
            KeyPairGenerator generator = KeyPairGenerator.getInstance(algorithm, "AndroidKeyStore");
            generator.initialize(builder.build());
            stage(result, "GENERATE_ATTESTED_KEY");
            KeyPair pair = generator.generateKeyPair();
            stage(result, "READ_ACTUAL_KEYINFO");
            KeyInfo info = KeyFactory.getInstance(algorithm, "AndroidKeyStore")
                .getKeySpec(pair.getPrivate(), KeyInfo.class);
            synchronized (reportLock) {
                result.put("key_security_level", info.getSecurityLevel());
                result.put("inside_secure_hardware", info.isInsideSecureHardware());
                result.put("key_size", info.getKeySize());
                result.put("key_origin", info.getOrigin());
                result.put("signature_algorithm", signatureAlgorithm);
            }
            stage(result, "SIGN_VERIFY");
            byte[] message = new byte[48];
            new SecureRandom().nextBytes(message);
            Signature signer = Signature.getInstance(signatureAlgorithm);
            signer.initSign(pair.getPrivate());
            signer.update(message);
            byte[] signature = signer.sign();
            Signature verifier = Signature.getInstance(signatureAlgorithm);
            verifier.initVerify(pair.getPublic());
            verifier.update(message);
            boolean verifies = verifier.verify(signature);
            synchronized (reportLock) { result.put("sign_verify", verifies); }
            if (!verifies) throw new IllegalStateException("Owned signature verification failed");
            stage(result, "READ_PUBLIC_CHAIN");
            Certificate[] chain = store.getCertificateChain(alias);
            JSONArray certificates = new JSONArray();
            if (chain != null) for (Certificate certificate : chain) {
                certificates.put(Base64.encodeToString(certificate.getEncoded(), Base64.NO_WRAP));
            }
            synchronized (reportLock) {
                result.put("certificate_count", certificates.length());
                result.put("certificates_der_base64", certificates);
            }
            if (certificates.length() < 2) throw new IllegalStateException("Attestation chain absent");
            synchronized (reportLock) { result.put("status", "CRYPTO_PASS_CHAIN_AUDIT_PENDING"); }
        } catch (Throwable problem) {
            synchronized (reportLock) {
                result.put("status", "FAILED");
                result.put("failure_classes", failures(problem));
            }
            Log.e(TAG, algorithm + " FAILED " + problem.getClass().getName());
        } finally {
            if (ownsAlias && store != null) {
                try {
                    stage(result, "DELETE_ONLY_OWN_ALIAS");
                    if (store.containsAlias(alias)) store.deleteEntry(alias);
                    boolean removed = !store.containsAlias(alias);
                    synchronized (reportLock) {
                        result.put("cleanup", removed ? "OWN_ALIAS_REMOVED" : "OWN_ALIAS_STILL_PRESENT");
                    }
                } catch (Throwable problem) {
                    synchronized (reportLock) {
                        result.put("cleanup", "FAILED");
                        result.put("cleanup_failure_classes", failures(problem));
                    }
                }
            } else {
                synchronized (reportLock) { result.put("cleanup", "NO_OWN_ALIAS_RESERVED"); }
            }
            synchronized (reportLock) {
                result.put("stage", "FINISHED");
                result.put("duration_ms", SystemClock.elapsedRealtime() - algorithmStarted);
                saveLocked();
            }
        }
        return result;
    }

    private void collect() {
        try {
            synchronized (reportLock) {
                report.put("schema", 1).put("status", "RUNNING")
                    .put("package", getPackageName()).put("uid", Process.myUid())
                    .put("sdk", Build.VERSION.SDK_INT).put("started_wallclock_ms", System.currentTimeMillis())
                    .put("network_permissions", false).put("device_id_attestation", false)
                    .put("imports_or_private_key_export", false).put("tests", new JSONArray());
                saveLocked();
            }
            runAlgorithm("EC");
            if (!deadlineExpired.get()) runAlgorithm("RSA");
            synchronized (reportLock) {
                boolean cleanupComplete = true;
                JSONArray tests = report.getJSONArray("tests");
                for (int i = 0; i < tests.length(); i++) {
                    String outcome = tests.getJSONObject(i).getString("cleanup");
                    cleanupComplete &= "OWN_ALIAS_REMOVED".equals(outcome) || "NO_OWN_ALIAS_RESERVED".equals(outcome);
                }
                report.put("cleanup_complete", cleanupComplete)
                    .put("status", deadlineExpired.get() ? "COMPLETE_AFTER_DEADLINE" : "COMPLETE")
                    .put("duration_ms", SystemClock.elapsedRealtime() - started);
                saveLocked();
                complete.set(true);
            }
            Log.i(TAG, "REPORT_COMPLETE; public chain audit required; no Play Integrity verdict generated");
        } catch (Throwable problem) {
            try {
                synchronized (reportLock) {
                    report.put("status", "COLLECTOR_FAILED").put("failure_classes", failures(problem));
                    saveLocked();
                }
            } catch (Exception ignored) { }
            Log.e(TAG, "COLLECTOR_FAILED " + problem.getClass().getName());
        } finally {
            watchdog.shutdownNow();
            ACTIVE.set(false);
            runOnUiThread(this::finish);
        }
    }
}
