import java.lang.reflect.Method;
import java.lang.reflect.Modifier;

/** Resolves real Android APIs only; no KG state or network mutation calls. */
public final class PortkitKgApiReadProbe {
    private static void api(String owner, String name, Class<?>... parameters)
            throws Exception {
        Method method = Class.forName(owner).getMethod(name, parameters);
        if (!Modifier.isPublic(method.getModifiers())) throw new IllegalStateException(owner);
        System.out.println("API_OK " + method.toGenericString());
    }
    public static void main(String[] args) throws Exception {
        Class<?> binder = Class.forName("android.os.IBinder");
        api("android.content.Context", "enforceCallingOrSelfPermission", String.class, String.class);
        api("android.os.ServiceManager", "getService", String.class);
        api("android.net.INetd$Stub", "asInterface", binder);
        api("android.net.INetd", "getOemNetd");
        api("com.android.internal.net.IOemNetd$Stub", "asInterface", binder);
        api("com.android.internal.net.IOemNetd", "runKnoxRulesCommand", int.class, String[].class);
        api("android.content.Context", "registerReceiver",
                Class.forName("android.content.BroadcastReceiver"),
                Class.forName("android.content.IntentFilter"), int.class);
        Class<?> changes = Class.forName("android.app.compat.CompatChanges");
        try {
            Object value = changes.getMethod("isChangeEnabled", long.class, int.class)
                    .invoke(null, 161145287L, 1000);
            System.out.println("SYSTEM_UID_EXPLICIT_RECEIVER_FLAGS=" + value);
        } catch (ReflectiveOperationException failure) {
            System.out.println("COMPAT_QUERY_UNAVAILABLE " + failure);
        }
        System.out.println("PORTKIT_KG_API_READ_COMPLETE_NO_STATE_OR_NETWORK_MUTATION");
    }
}
