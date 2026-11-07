package com.samsung.android.knoxguard.service.legacy;

import java.lang.reflect.InvocationTargetException;

/** Preserve Android 10's implicit exported receiver contract on Android 16. */
public final class LegacyKgReceiverBridge {
    private LegacyKgReceiverBridge() {}

    public static void register(Object context, Object receiver, Object filter) {
        try {
            Class<?> contract = Class.forName("android.content.Context");
            int exported = contract.getField("RECEIVER_EXPORTED").getInt(null);
            contract.getMethod("registerReceiver",
                    Class.forName("android.content.BroadcastReceiver"),
                    Class.forName("android.content.IntentFilter"), int.class)
                    .invoke(context, receiver, filter, exported);
        } catch (InvocationTargetException failure) {
            Throwable cause = failure.getCause();
            if (cause instanceof RuntimeException) throw (RuntimeException) cause;
            if (cause instanceof Error) throw (Error) cause;
            throw new IllegalStateException("KG receiver registration failed", cause);
        } catch (ReflectiveOperationException failure) {
            throw new IllegalStateException("KG receiver API is absent", failure);
        }
    }
}
