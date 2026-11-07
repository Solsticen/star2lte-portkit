package com.portkit.capabilityprobe;

import android.app.Instrumentation;
import android.content.Context;
import android.os.Bundle;
import android.telephony.TelephonyManager;

/** Disposable normal-app process. No permissions or persistent configuration writes. */
public final class PhonefarmAppProbe extends Instrumentation {
    @Override public void onCreate(Bundle arguments) { super.onCreate(arguments); start(); }
    @Override public void onStart() {
        Bundle result = new Bundle();
        String alias = "portkit_normal_app_" + System.nanoTime();
        java.security.KeyStore store = null;
        boolean ownedAlias = false;
        try {
            Context c = getTargetContext();
            TelephonyManager tm = c.getSystemService(TelephonyManager.class);
            result.putString("voice", String.valueOf(tm.isVoiceCapable()));
            result.putString("sms", String.valueOf(tm.isSmsCapable()));
            result.putString("data", String.valueOf(tm.isDataCapable()));
            result.putString("hardware_keystore_v40", String.valueOf(
                c.getPackageManager().hasSystemFeature("android.hardware.hardware_keystore", 40)));
            for (String name : new String[]{"android.hardware.telephony", "android.hardware.bluetooth",
                    "android.hardware.biometrics.face", "android.hardware.wifi", "android.hardware.camera",
                    "android.hardware.fingerprint", "android.hardware.telephony.ims.singlereg", "android.hardware.nfc"}) {
                result.putString(name, String.valueOf(c.getPackageManager().hasSystemFeature(name)));
            }
            result.putString("nfc_adapter_absent", String.valueOf(android.nfc.NfcAdapter.getDefaultAdapter(c) == null));
            store = java.security.KeyStore.getInstance("AndroidKeyStore");
            store.load(null);
            if (store.containsAlias(alias)) throw new IllegalStateException("Probe alias collision");
            javax.crypto.KeyGenerator generator = javax.crypto.KeyGenerator.getInstance("AES", "AndroidKeyStore");
            generator.init(new android.security.keystore.KeyGenParameterSpec.Builder(alias, 3)
                .setBlockModes("GCM").setEncryptionPaddings("NoPadding").setKeySize(256).build());
            javax.crypto.SecretKey key = generator.generateKey();
            ownedAlias = true;
            android.security.keystore.KeyInfo info = (android.security.keystore.KeyInfo)
                javax.crypto.SecretKeyFactory.getInstance("AES", "AndroidKeyStore")
                    .getKeySpec(key, android.security.keystore.KeyInfo.class);
            result.putString("tee_security_level", String.valueOf(info.getSecurityLevel()));
            result.putString("tee_hardware", String.valueOf(info.isInsideSecureHardware()));
            byte[] plain = "normal-app-tee-test".getBytes(java.nio.charset.StandardCharsets.UTF_8);
            javax.crypto.Cipher encrypt = javax.crypto.Cipher.getInstance("AES/GCM/NoPadding");
            encrypt.init(javax.crypto.Cipher.ENCRYPT_MODE, key);
            byte[] cipher = encrypt.doFinal(plain);
            javax.crypto.Cipher decrypt = javax.crypto.Cipher.getInstance("AES/GCM/NoPadding");
            decrypt.init(javax.crypto.Cipher.DECRYPT_MODE, key,
                new javax.crypto.spec.GCMParameterSpec(128, encrypt.getIV()));
            result.putString("tee_aes_roundtrip", String.valueOf(java.util.Arrays.equals(plain, decrypt.doFinal(cipher))));
            store.deleteEntry(alias);
            ownedAlias = false;
            result.putString("probe_key_removed", "true");
            result.putString("status", "COMPLETE");
            finish(-1, result);
        } catch (Throwable error) {
            result.putString("error", android.util.Log.getStackTraceString(error));
            finish(0, result);
        } finally {
            if (ownedAlias && store != null) {
                try { store.deleteEntry(alias); } catch (Exception error) { android.util.Log.e("PortkitProbe", "Own alias cleanup failed", error); }
            }
        }
    }
}
