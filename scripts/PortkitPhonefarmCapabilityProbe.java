import java.lang.reflect.Method;

/** Read-only framework/API capability inspection in normal Android. */
public final class PortkitPhonefarmCapabilityProbe {
    public static void main(String[] args) throws Exception {
        Class.forName("android.os.Looper").getMethod("prepareMainLooper").invoke(null);
        Class<?> at = Class.forName("android.app.ActivityThread");
        Object thread = at.getMethod("systemMain").invoke(null);
        Method contextMethod = at.getDeclaredMethod("getSystemContext");
        contextMethod.setAccessible(true);
        Object context = contextMethod.invoke(thread);
        Class<?> ctx = Class.forName("android.content.Context");
        Object pm = ctx.getMethod("getPackageManager").invoke(context);
        Method has = Class.forName("android.content.pm.PackageManager")
            .getMethod("hasSystemFeature", String.class);
        for (String f : new String[]{"android.hardware.telephony", "android.hardware.telephony.data",
                "android.hardware.telephony.ims.singlereg", "android.hardware.bluetooth",
                "android.hardware.biometrics.face", "android.hardware.se.omapi.ese",
                "com.google.android.feature.AICORE_SLSI_S5E9945", "android.hardware.wifi",
                "android.hardware.camera", "android.hardware.fingerprint"}) {
            System.out.println("FEATURE " + f + "=" + has.invoke(pm, f));
        }
        Object tm = ctx.getMethod("getSystemService", String.class).invoke(context, "phone");
        for (String name : new String[]{"isVoiceCapable", "isSmsCapable", "isDataCapable"}) {
            System.out.println("TELEPHONY " + name + "=" +
                Class.forName("android.telephony.TelephonyManager").getMethod(name).invoke(tm));
        }
        for (String name : new String[]{"android.telephony.TelephonyManager",
                "android.telecom.TelecomManager", "android.provider.Telephony",
                "android.bluetooth.BluetoothAdapter"}) {
            System.out.println("FRAMEWORK_CLASS " + name + "=" + (Class.forName(name) != null));
        }
        System.out.println("PORTKIT_CAPABILITY_PROBE_COMPLETE");
    }
}
