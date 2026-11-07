import java.nio.file.*;
import java.security.*;
import java.security.spec.AlgorithmParameterSpec;
import java.security.spec.X509EncodedKeySpec;
import java.util.*;
import javax.crypto.*;
import javax.crypto.spec.GCMParameterSpec;

/** Uses only two owned test aliases; checks old blobs before/after a backend transition. */
public final class PortkitKeyPersistenceProbe {
    private static final String AES = "portkit_km3_switch_20261006_aes";
    private static final String EC = "portkit_km3_switch_20261006_ec";
    private static final Path FILE = Paths.get("/data/local/tmp/portkit-km3-owned-test.properties");
    private static final byte[] DATA = "owned-key-backend-compatibility".getBytes(java.nio.charset.StandardCharsets.UTF_8);
    public static void main(String[] args) throws Exception {
        if (Security.getProvider("AndroidKeyStore") == null)
            Class.forName("android.security.keystore2.AndroidKeyStoreProvider").getMethod("install").invoke(null);
        KeyStore store = KeyStore.getInstance("AndroidKeyStore"); store.load(null);
        String mode = args[0];
        if (mode.equals("prepare")) {
            if (Files.exists(FILE) || store.containsAlias(AES) || store.containsAlias(EC))
                throw new IllegalStateException("Own test state already exists; do not overwrite");
            Class<?> cls = Class.forName("android.security.keystore.KeyGenParameterSpec$Builder");
            Object aes = cls.getConstructor(String.class,int.class).newInstance(AES,3);
            cls.getMethod("setBlockModes",String[].class).invoke(aes,(Object)new String[]{"GCM"});
            cls.getMethod("setEncryptionPaddings",String[].class).invoke(aes,(Object)new String[]{"NoPadding"});
            cls.getMethod("setKeySize",int.class).invoke(aes,256);
            KeyGenerator gen = KeyGenerator.getInstance("AES","AndroidKeyStore");
            gen.init((AlgorithmParameterSpec)cls.getMethod("build").invoke(aes));
            SecretKey key = gen.generateKey();
            Object ec = cls.getConstructor(String.class,int.class).newInstance(EC,12);
            cls.getMethod("setKeySize",int.class).invoke(ec,256);
            cls.getMethod("setDigests",String[].class).invoke(ec,(Object)new String[]{"SHA-256"});
            KeyPairGenerator kp = KeyPairGenerator.getInstance("EC","AndroidKeyStore");
            kp.initialize((AlgorithmParameterSpec)cls.getMethod("build").invoke(ec));
            KeyPair pair = kp.generateKeyPair();
            Cipher enc=Cipher.getInstance("AES/GCM/NoPadding"); enc.init(Cipher.ENCRYPT_MODE,key);
            Properties p=new Properties(); p.setProperty("owner","portkit-km3-switch-20261006");
            p.setProperty("iv",Base64.getEncoder().encodeToString(enc.getIV()));
            p.setProperty("cipher",Base64.getEncoder().encodeToString(enc.doFinal(DATA)));
            p.setProperty("public",Base64.getEncoder().encodeToString(pair.getPublic().getEncoded()));
            try(java.io.OutputStream out=Files.newOutputStream(FILE,StandardOpenOption.CREATE_NEW)){p.store(out,"Owned test only; no private key export");}
            System.out.println("OWN_KEYS_PREPARED");
        }
        Properties p=new Properties();try(java.io.InputStream in=Files.newInputStream(FILE)){p.load(in);}
        if (!"portkit-km3-switch-20261006".equals(p.getProperty("owner"))) throw new IllegalStateException("Unexpected owner marker");
        if (mode.equals("cleanup")) {
            store.deleteEntry(AES);store.deleteEntry(EC);Files.delete(FILE);
            System.out.println("OWN_KEYS_REMOVED");return;
        }
        SecretKey key=(SecretKey)store.getKey(AES,null);
        Object info=SecretKeyFactory.getInstance("AES","AndroidKeyStore").getKeySpec(key,
            Class.forName("android.security.keystore.KeyInfo").asSubclass(java.security.spec.KeySpec.class));
        int level=(Integer)info.getClass().getMethod("getSecurityLevel").invoke(info);
        if(level!=1)throw new IllegalStateException("Owned AES key is not TEE-backed: "+level);
        Cipher dec=Cipher.getInstance("AES/GCM/NoPadding");dec.init(Cipher.DECRYPT_MODE,key,
            new GCMParameterSpec(128,Base64.getDecoder().decode(p.getProperty("iv"))));
        if(!Arrays.equals(DATA,dec.doFinal(Base64.getDecoder().decode(p.getProperty("cipher"))))) throw new IllegalStateException("Old AES blob failed");
        Signature sign=Signature.getInstance("SHA256withECDSA");sign.initSign((PrivateKey)store.getKey(EC,null));sign.update(DATA);byte[] sig=sign.sign();
        PublicKey pub=KeyFactory.getInstance("EC").generatePublic(new X509EncodedKeySpec(Base64.getDecoder().decode(p.getProperty("public"))));
        Signature verify=Signature.getInstance("SHA256withECDSA");verify.initVerify(pub);verify.update(DATA);
        if(!verify.verify(sig))throw new IllegalStateException("Old EC blob failed");
        System.out.println("OWN_OLD_AES_TEE_DECRYPT_PASS");
        System.out.println("OWN_OLD_EC_SIGN_VERIFY_PASS");
    }
}
