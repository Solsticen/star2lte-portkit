import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;

/** Read only Binder policy checks. Does not construct a KG service or client. */
public final class PortkitKgPolicyReadProbe {
    public static void main(String[] args) throws Exception {
        Class<?> properties = Class.forName("android.os.SystemProperties");
        Method get = properties.getMethod("get", String.class, String.class);
        for (String key : new String[] {"ro.product.first_api_level", "ro.boot.kg.bit", "knox.kg.state"}) {
            System.out.println(key + "=" + get.invoke(null, key, "<absent>"));
        }
        Class<?> binder = Class.forName("android.os.IBinder");
        Object service = Class.forName("android.os.ServiceManager")
                .getMethod("getService", String.class).invoke(null, "knoxguard_service");
        if (service == null) throw new IllegalStateException("KG Binder is absent");
        Object proxy = Class.forName("com.samsung.android.knoxguard.IKnoxGuardManager$Stub")
                .getMethod("asInterface", binder).invoke(null, service);
        Class<?> contract = Class.forName("com.samsung.android.knoxguard.IKnoxGuardManager");
        for (String name : new String[] {"getKGServiceVersion", "isKGAllowADB", "isKGAllowDO", "isVpnExceptionRequired"}) {
            try {
                System.out.println(name + "=" + contract.getMethod(name).invoke(proxy));
            } catch (InvocationTargetException failure) {
                Throwable cause = failure.getCause();
                System.out.println(name + "=ERROR " + cause.getClass().getName() + ": " + cause.getMessage());
            }
        }
        System.out.println("PORTKIT_KG_POLICY_READ_COMPLETE_NOT_UNLOCK_TEST");
    }
}
