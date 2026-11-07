package com.samsung.android.knoxguard.service.legacy;

import java.lang.reflect.InvocationTargetException;
import java.net.NetworkInterface;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Hardware compatibility candidate; not installed or executed on the phone. */
public final class LegacyKgNetworkBridge {
    private LegacyKgNetworkBridge() {}

    public static void setKnoxGuardExemptRule(Object context, boolean add,
            String interfaceName, int uid) {
        try {
            // Same permission as the original S9 NetworkManagementService.
            Class.forName("android.content.Context")
                    .getMethod("enforceCallingOrSelfPermission", String.class, String.class)
                    .invoke(context, "android.permission.CONNECTIVITY_INTERNAL", "NetworkManagement");
            if (uid < 0) throw new IllegalArgumentException("Negative KG client UID");
            NetworkInterface network = NetworkInterface.getByName(interfaceName);
            // Original if_nametoindex failure performs no operation.
            if (network == null || network.getIndex() <= 0) return;
            int table = Math.addExact(network.getIndex(), 1000);
            Class<?> binder = Class.forName("android.os.IBinder");
            Object netdBinder = Class.forName("android.os.ServiceManager")
                    .getMethod("getService", String.class).invoke(null, "netd");
            if (netdBinder == null) throw new IllegalStateException("netd Binder is absent");
            Object netd = Class.forName("android.net.INetd$Stub")
                    .getMethod("asInterface", binder).invoke(null, netdBinder);
            Object oemBinder = Class.forName("android.net.INetd")
                    .getMethod("getOemNetd").invoke(netd);
            if (oemBinder == null) throw new IllegalStateException("OEM netd Binder is absent");
            Object oem = Class.forName("com.android.internal.net.IOemNetd$Stub")
                    .getMethod("asInterface", binder).invoke(null, oemBinder);
            String[] params = {add ? "add" : "del", "uidrange", uid + "-" + uid,
                    "lookup", Integer.toString(table), "prio", "1000"};
            // Native donor command 0=IPv4 ip rule; 1=IPv6 ip rule.
            // Match the original order and stop after a failed IPv4 operation.
            for (int family = 0; family < 2; family++) {
                int before = readRuleCount(oem, family, uid, table);
                Object response = Class.forName("com.android.internal.net.IOemNetd")
                        .getMethod("runKnoxRulesCommand", int.class, String[].class)
                        .invoke(oem, family, params);
                if (!(response instanceof String) || !((String) response).isEmpty()) {
                    throw new IllegalStateException("OEM netd rejected KG rule: " + response);
                }
                // This donor returns output without a reliable child exit code.
                // Verify the exact rule delta; empty command output is insufficient.
                int after = readRuleCount(oem, family, uid, table);
                if (after != before + (add ? 1 : -1)) {
                    throw new IllegalStateException("KG rule readback mismatch for family "
                            + family + ": " + before + " -> " + after);
                }
            }
        } catch (InvocationTargetException failure) {
            Throwable cause = failure.getCause();
            if (cause instanceof SecurityException) throw (SecurityException) cause;
            throw new IllegalStateException("KG network operation failed", cause);
        } catch (SecurityException failure) {
            throw failure;
        } catch (Exception failure) {
            throw new IllegalStateException("KG network compatibility failure", failure);
        }
    }

    private static int readRuleCount(Object oem, int family, int uid, int table)
            throws Exception {
        Object response = Class.forName("com.android.internal.net.IOemNetd")
                .getMethod("runKnoxRulesCommand", int.class, String[].class)
                .invoke(oem, family, new String[] {"show"});
        if (!(response instanceof String)) {
            throw new IllegalStateException("Invalid KG rule listing response");
        }
        String listing = (String) response;
        boolean sawRule = false;
        int matching = 0;
        Pattern line = Pattern.compile("^\\s*(\\d+):\\s+(.+)$");
        Pattern uidRange = Pattern.compile("(?:^|\\s)uidrange " + uid + "-" + uid
                + "(?:\\s|$)");
        Pattern lookup = Pattern.compile("(?:^|\\s)lookup " + table + "(?:\\s|$)");
        for (String raw : listing.split("\\r?\\n")) {
            if (raw.trim().isEmpty()) continue;
            Matcher rule = line.matcher(raw);
            if (!rule.matches()) {
                throw new IllegalStateException("Invalid KG rule listing line");
            }
            sawRule = true;
            if ("1000".equals(rule.group(1))
                    && uidRange.matcher(rule.group(2)).find()
                    && lookup.matcher(rule.group(2)).find()) matching++;
        }
        if (!sawRule) throw new IllegalStateException("KG rule listing is empty");
        return matching;
    }
}
