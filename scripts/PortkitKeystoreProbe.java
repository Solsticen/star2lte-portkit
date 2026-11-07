import java.security.KeyStore;
import java.security.Security;
import java.security.spec.AlgorithmParameterSpec;
import java.util.Arrays;
import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.GCMParameterSpec;

/** Temporary normal-Android probe; never run under recovery. */
public final class PortkitKeystoreProbe {
    public static void main(String[] args) {
        String alias = "portkit_diag_20261004_" + System.nanoTime();
        KeyStore store = null;
        boolean created = false;
        try {
            System.out.println("PORTKIT_KEYSTORE_PROBE_START");
            if (Security.getProvider("AndroidKeyStore") == null) {
                Class.forName("android.security.keystore2.AndroidKeyStoreProvider")
                    .getMethod("install").invoke(null);
            }
            store = KeyStore.getInstance("AndroidKeyStore");
            store.load(null);
            if (store.containsAlias(alias)) throw new IllegalStateException("Diagnostic alias collision");
            Class<?> builderClass = Class.forName("android.security.keystore.KeyGenParameterSpec$Builder");
            Object builder = builderClass.getConstructor(String.class, int.class).newInstance(alias, 3);
            builderClass.getMethod("setBlockModes", String[].class).invoke(builder, (Object) new String[]{"GCM"});
            builderClass.getMethod("setEncryptionPaddings", String[].class).invoke(builder, (Object) new String[]{"NoPadding"});
            builderClass.getMethod("setKeySize", int.class).invoke(builder, 256);
            AlgorithmParameterSpec spec = (AlgorithmParameterSpec) builderClass.getMethod("build").invoke(builder);
            KeyGenerator generator = KeyGenerator.getInstance("AES", "AndroidKeyStore");
            generator.init(spec);
            SecretKey key = generator.generateKey();
            created = true;
            System.out.println("PORTKIT_KEY_GENERATED");
            try {
                java.lang.reflect.Method getAuthorizations = Class.forName("android.security.keystore2.AndroidKeyStoreKey").getDeclaredMethod("getAuthorizations");
                getAuthorizations.setAccessible(true);
                Object authorizations = getAuthorizations.invoke(key);
                for (Object authorization : (Object[]) authorizations) {
                Object parameter = authorization.getClass().getField("keyParameter").get(authorization);
                int tag = parameter.getClass().getField("tag").getInt(parameter);
                if (tag == 805307073 || tag == 805307074 || tag == 805307086 || tag == 805307087) {
                    Object value = parameter.getClass().getField("value").get(parameter);
                    Object integer = value.getClass().getMethod("getInteger").invoke(value);
                    int level = authorization.getClass().getField("securityLevel").getInt(authorization);
                    System.out.println("PORTKIT_KEY_VERSION_TAG=" + tag + " VALUE=" + integer + " LEVEL=" + level);
                }
                }
            } catch (Throwable error) {
                System.out.println("PORTKIT_VERSION_INTROSPECTION_FAILED");
                error.printStackTrace(System.out);
            }
            Class<?> infoClass = Class.forName("android.security.keystore.KeyInfo");
            Object info = SecretKeyFactory.getInstance("AES", "AndroidKeyStore").getKeySpec(key, infoClass.asSubclass(java.security.spec.KeySpec.class));
            System.out.println("PORTKIT_SECURITY_LEVEL=" + infoClass.getMethod("getSecurityLevel").invoke(info));
            System.out.println("PORTKIT_INSIDE_SECURE_HARDWARE=" + infoClass.getMethod("isInsideSecureHardware").invoke(info));
            byte[] plain = "portkit-tee-aes-roundtrip".getBytes("UTF-8");
            Cipher enc = Cipher.getInstance("AES/GCM/NoPadding");
            enc.init(Cipher.ENCRYPT_MODE, key);
            byte[] encrypted = enc.doFinal(plain);
            Cipher dec = Cipher.getInstance("AES/GCM/NoPadding");
            dec.init(Cipher.DECRYPT_MODE, key, new GCMParameterSpec(128, enc.getIV()));
            if (!Arrays.equals(plain, dec.doFinal(encrypted))) throw new IllegalStateException("Roundtrip mismatch");
            System.out.println("PORTKIT_TEE_AES_ROUNDTRIP_PASS");
        } catch (Throwable error) {
            System.out.println("PORTKIT_KEYSTORE_PROBE_FAILED");
            error.printStackTrace(System.out);
        } finally {
            if (created && store != null) {
                try {
                    store.deleteEntry(alias);
                    System.out.println("PORTKIT_DIAGNOSTIC_KEY_REMOVED");
                } catch (Throwable error) {
                    System.out.println("PORTKIT_DIAGNOSTIC_KEY_CLEANUP_FAILED");
                    error.printStackTrace(System.out);
                }
            }
            System.out.println("PORTKIT_KEYSTORE_PROBE_END");
        }
    }
}
