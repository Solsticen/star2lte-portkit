import java.security.KeyPair;
import java.security.KeyPairGenerator;
import java.security.KeyStore;
import java.security.MessageDigest;
import java.security.Security;
import java.security.Signature;
import java.security.cert.Certificate;
import java.security.spec.AlgorithmParameterSpec;
import java.util.Base64;

/** Uses genuine AndroidKeyStore. Deletes only the newly created diagnostic alias. */
public final class PortkitAttestationProbe {
    public static void main(String[] args) {
        boolean attest = args.length > 0 && args[0].equals("attest");
        String alias = "portkit_attest_diag_20261005_" + System.nanoTime();
        KeyStore store = null;
        boolean ownedAlias = false;
        try {
            System.out.println("PORTKIT_ATTEST_MODE=" + (attest ? "attest" : "plain"));
            if (Security.getProvider("AndroidKeyStore") == null) {
                Class.forName("android.security.keystore2.AndroidKeyStoreProvider")
                    .getMethod("install").invoke(null);
            }
            store = KeyStore.getInstance("AndroidKeyStore");
            store.load(null);
            if (store.containsAlias(alias)) throw new IllegalStateException("Alias collision");
            ownedAlias = true;
            Class<?> cls = Class.forName("android.security.keystore.KeyGenParameterSpec$Builder");
            Object b = cls.getConstructor(String.class, int.class).newInstance(alias, 12);
            cls.getMethod("setKeySize", int.class).invoke(b, 256);
            cls.getMethod("setDigests", String[].class).invoke(b, (Object)new String[]{"SHA-256"});
            if (attest) {
                byte[] challenge = MessageDigest.getInstance("SHA-256")
                    .digest(("portkit-genuine-attestation-" + alias).getBytes("UTF-8"));
                cls.getMethod("setAttestationChallenge", byte[].class).invoke(b, (Object)challenge);
                System.out.println("PORTKIT_CHALLENGE=" + Base64.getEncoder().encodeToString(challenge));
            }
            KeyPairGenerator gen = KeyPairGenerator.getInstance("EC", "AndroidKeyStore");
            gen.initialize((AlgorithmParameterSpec)cls.getMethod("build").invoke(b));
            KeyPair pair = gen.generateKeyPair();
            byte[] message = "portkit-genuine-ec-sign-roundtrip".getBytes("UTF-8");
            Signature sig = Signature.getInstance("SHA256withECDSA");
            sig.initSign(pair.getPrivate());
            sig.update(message);
            byte[] signed = sig.sign();
            sig.initVerify(pair.getPublic());
            sig.update(message);
            if (!sig.verify(signed)) throw new IllegalStateException("Signature mismatch");
            System.out.println("PORTKIT_EC_SIGN_VERIFY_PASS");
            Certificate[] chain = store.getCertificateChain(alias);
            System.out.println("PORTKIT_CERT_COUNT=" + (chain == null ? 0 : chain.length));
            if (attest && (chain == null || chain.length < 2)) {
                throw new IllegalStateException("No attestation certificate chain");
            }
            if (attest) for (int i = 0; i < chain.length; i++) {
                System.out.println("PORTKIT_CERT_DER_" + i + "=" +
                    Base64.getEncoder().encodeToString(chain[i].getEncoded()));
            }
            System.out.println("PORTKIT_ATTESTATION_PROBE_PASS");
        } catch (Throwable failure) {
            System.out.println("PORTKIT_ATTESTATION_PROBE_FAILED");
            failure.printStackTrace(System.out);
        } finally {
            if (ownedAlias && store != null) try {
                if (store.containsAlias(alias)) {
                    store.deleteEntry(alias);
                    System.out.println("PORTKIT_OWN_DIAGNOSTIC_ALIAS_REMOVED");
                } else System.out.println("PORTKIT_NO_DIAGNOSTIC_ALIAS_REMAINS");
            } catch (Throwable failure) {
                System.out.println("PORTKIT_DIAGNOSTIC_CLEANUP_FAILED");
                failure.printStackTrace(System.out);
            }
            System.out.println("PORTKIT_ATTESTATION_PROBE_END");
        }
    }
}
