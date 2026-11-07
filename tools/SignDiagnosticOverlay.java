import com.android.apksig.ApkSigner;
import com.android.apksig.ApkVerifier;
import java.io.File;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.security.KeyFactory;
import java.security.PrivateKey;
import java.security.spec.PKCS8EncodedKeySpec;
import java.security.cert.CertificateFactory;
import java.security.cert.X509Certificate;
import java.util.Collections;

/** Signs a unique permission-free overlay with the build test key, never OEM identity. */
public final class SignDiagnosticOverlay {
    public static void main(String[] args) throws Exception {
        PrivateKey key = KeyFactory.getInstance("RSA").generatePrivate(
            new PKCS8EncodedKeySpec(Files.readAllBytes(Paths.get(args[2]))));
        X509Certificate cert;
        try (java.io.InputStream in = Files.newInputStream(Paths.get(args[3]))) {
            cert = (X509Certificate)CertificateFactory.getInstance("X.509").generateCertificate(in);
        }
        ApkSigner.SignerConfig config = new ApkSigner.SignerConfig.Builder(
            "portkit-test", key, Collections.singletonList(cert)).build();
        new ApkSigner.Builder(Collections.singletonList(config))
            .setInputApk(new File(args[0])).setOutputApk(new File(args[1]))
            .setMinSdkVersion(28).setV1SigningEnabled(true).setV2SigningEnabled(true)
            .setV3SigningEnabled(false).build().sign();
        ApkVerifier.Result result = new ApkVerifier.Builder(new File(args[1])).build().verify();
        if (!result.isVerified() || !result.isVerifiedUsingV2Scheme()) {
            throw new IllegalStateException("Overlay V2 signature verification failed");
        }
        System.out.println("OVERLAY_V2_SIGNATURE_VERIFIED");
    }
}
