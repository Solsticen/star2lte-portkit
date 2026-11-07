/** Loads a staged ELF only. Calls no SEM/HIDL/TA operations. */
public final class PortkitSemLoaderProbe {
    public static void main(String[] args) {
        String path = "/data/local/tmp/portkit-sem-hidl/libsec_semAidl.so";
        try {
            // Framework SemService is loaded by the boot class loader; reproduce
            // its native namespace in this diagnostic process, without SEM calls.
            java.lang.reflect.Method load = Runtime.class.getDeclaredMethod("load0", Class.class, String.class);
            load.setAccessible(true);
            Class<?> caller = Class.forName("com.android.server.SemService", false, null);
            System.out.println("PORTKIT_SEM_CALLER_CLASSLOADER=" + caller.getClassLoader());
            load.invoke(Runtime.getRuntime(), caller, path);
            System.out.println("PORTKIT_SEM_BOOT_NAMESPACE_ELF_LOAD_PASS_NO_HAL_OPERATIONS");
        } catch (Throwable error) {
            System.out.println("PORTKIT_SEM_ELF_LOAD_FAILED");
            error.printStackTrace(System.out);
            System.exit(1);
        }
    }
}
