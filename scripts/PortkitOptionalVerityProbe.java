import java.io.File;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Field;

public final class PortkitOptionalVerityProbe {
    public static void main(String[] args) throws Exception {
        Class<?> capability = Class.forName("com.android.internal.security.VerityUtils");
        boolean supported = (Boolean) capability.getMethod("isFsVeritySupported").invoke(null);
        System.out.println("FS_VERITY_SUPPORTED=" + supported);
        File test = new File("/data/local/tmp/portkit-optional-verity-probe-file");
        if (!test.createNewFile()) throw new IllegalStateException("Probe file already exists");
        try {
            for (String name : new String[] {
                    "com.android.permission.persistence.RuntimePermissionsPersistenceImpl",
                    "com.android.role.persistence.RolesPersistenceImpl"}) {
                Class<?> implementation = Class.forName(name);
                String apiName = name.substring(0, name.length() - 4);
                Object instance = Class.forName(apiName).getMethod("createInstance").invoke(null);
                if (instance.getClass() != implementation) throw new AssertionError("Wrong implementation");
                Field injector = implementation.getDeclaredField("mInjector");
                injector.setAccessible(true);
                Object adapter = injector.get(instance);
                if (!adapter.getClass().getName().equals(name + "$$ExternalSyntheticLambda0"))
                    throw new AssertionError("Unexpected optional consumer adapter");
                adapter.getClass().getMethod("enableFsVerity", File.class).invoke(adapter, test);
                System.out.println("OPTIONAL_CONSUMER_OK=" + name);
            }
            if (!supported) {
                try {
                    Class.forName("com.android.server.security.FileIntegrity")
                            .getMethod("setUpFsVerity", File.class).invoke(null, test);
                    throw new AssertionError("Low-level verity unexpectedly reported success");
                } catch (InvocationTargetException failure) {
                    if (!(failure.getCause() instanceof java.io.IOException)) throw failure;
                    System.out.println("LOW_LEVEL_ERROR_PRESERVED=" + failure.getCause());
                }
            }
        } finally {
            if (!test.delete()) throw new IllegalStateException("Failed to remove owned probe file");
        }
        System.out.println("OPTIONAL_VERITY_PREFLIGHT_PASS");
    }
}
