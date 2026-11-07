import com.android.apksig.ApkVerifier;

import java.io.File;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.cert.X509Certificate;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/** Fail-closed APK signature verifier used by the S26 feature allowlist gate. */
public final class ApkSignerDigest {
    private static String hex(byte[] bytes) {
        StringBuilder output = new StringBuilder(bytes.length * 2);
        for (byte value : bytes) {
            output.append(String.format("%02x", value & 0xff));
        }
        return output.toString();
    }

    public static void main(String[] args) throws Exception {
        if (args.length == 0) {
            System.err.println("usage: ApkSignerDigest <apk> [apk ...]");
            System.exit(2);
        }
        boolean failed = false;
        MessageDigest sha256 = MessageDigest.getInstance("SHA-256");
        for (String raw : args) {
            File apk = new File(raw);
            List<String> digests = new ArrayList<>();
            ApkVerifier.Result result = null;
            boolean verified = false;
            Exception failure = null;
            try {
                result = new ApkVerifier.Builder(apk).build().verify();
                verified = result.isVerified();
                if (verified) {
                    for (X509Certificate certificate : result.getSignerCertificates()) {
                        digests.add(hex(sha256.digest(certificate.getEncoded())));
                    }
                    Collections.sort(digests);
                }
            } catch (Exception exception) {
                failure = exception;
            }
            if (!verified) {
                failed = true;
            }
            String safePath = apk.getAbsolutePath().replace('\t', '_').replace('\n', '_').replace('\r', '_');
            System.out.println(safePath + "\t" + verified + "\t" + String.join(",", digests));
            if (!verified) {
                System.err.println("APK signature verification failed: " + safePath);
                if (failure != null) {
                    System.err.println("  " + failure.getClass().getSimpleName() + ": " + failure.getMessage());
                } else if (result != null) {
                    for (ApkVerifier.IssueWithParams error : result.getErrors()) {
                        System.err.println("  " + error);
                    }
                }
            }
        }
        if (failed) {
            System.exit(3);
        }
    }
}
