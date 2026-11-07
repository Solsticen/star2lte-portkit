import java.lang.reflect.Method;

/** Only reads service declaration, CSC capability and existing KMX state. */
public final class PortkitFabricCapabilityProbe {
    public static void main(String[] args) throws Exception {
        String name = "com.samsung.security.fabric.cryptod.IFabricCryptoService/default";
        Class<?> sm = Class.forName("android.os.ServiceManager");
        System.out.println("FABRIC_BINDER_PRESENT=" + (sm.getMethod("checkService", String.class).invoke(null, name) != null));
        System.out.println("FABRIC_VINTF_DECLARED=" + sm.getMethod("isDeclared", String.class).invoke(null, name));
        Class<?> csc = Class.forName("com.samsung.android.feature.SemCscFeature");
        Object config = csc.getMethod("getInstance").invoke(null);
        System.out.println("CSC_KNOX_MATRIX=" + csc.getMethod("getBoolean", String.class).invoke(config, "SEC_PRODUCT_FEATURE_SECURITY_SUPPORT_KNOX_MATRIX"));
        Class<?> properties = Class.forName("android.os.SystemProperties");
        for (String key : new String[]{"ro.security.knoxmatrix", "knox.knoxmatrix.status", "ro.product.first_api_level"}) {
            System.out.println(key + "=" + properties.getMethod("get", String.class).invoke(null, key));
        }
        Class<?> kmx = Class.forName("com.samsung.android.kmxservice.e2ee.util.KmxSystemProperty");
        Object state = kmx.getConstructor().newInstance();
        for (String method : new String[]{"getKmxSecProdFeature", "getKmxSystemProperty", "getFirstAPILevel"}) {
            System.out.println("KMX_" + method + "=" + kmx.getMethod(method).invoke(state));
        }
        System.out.println("PORTKIT_CAPABILITY_READ_ONLY_END");
    }
}
