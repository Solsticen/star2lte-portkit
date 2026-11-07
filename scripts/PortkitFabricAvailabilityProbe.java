import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;

/** Read only SDK lookup. Does not call crypto, alter app data, or create a key. */
public final class PortkitFabricAvailabilityProbe {
    public static void main(String[] args) throws Exception {
        Class<?> cls = Class.forName("com.samsung.security.fabric.crypto.FabricCrypto");
        Object client = cls.getMethod("getInstance").invoke(null);
        Method lookup = cls.getDeclaredMethod("getService", boolean.class);
        lookup.setAccessible(true);
        try {
            Object service = lookup.invoke(client, false);
            System.out.println(service == null ? "PORTKIT_FABRIC_UNGUARDED_NULL" : "PORTKIT_FABRIC_BINDER_PRESENT");
        } catch (InvocationTargetException failure) {
            Throwable cause = failure.getCause();
            if (!cause.getClass().getName().equals("com.samsung.security.fabric.crypto.FabricCryptoException")) throw failure;
            int code = ((Number)cause.getClass().getMethod("getErrorCode").invoke(cause)).intValue();
            System.out.println("PORTKIT_FABRIC_UNAVAILABLE_CODE=" + code);
            System.out.println("PORTKIT_FABRIC_MESSAGE=" + cause.getMessage());
            if (code != -4) throw new IllegalStateException("Unexpected error code");
            System.out.println("PORTKIT_FABRIC_HONEST_UNAVAILABLE_PASS");
        }
        System.out.println("PORTKIT_FABRIC_READ_ONLY_PROBE_END");
    }
}
