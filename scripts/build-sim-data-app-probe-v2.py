#!/usr/bin/env python3
"""Build V2 offline, preserving V1 script/artifacts and its exact traffic scope.

The guarded transformations extend only allowlisted LinkProperties and exception
diagnostics. The generated Java source is saved with V2's APK/build receipt.
"""
from pathlib import Path
import hashlib

base = Path(__file__).with_name('build-sim-data-app-probe.py')
original = base.read_text()
modified = original


def replace_once(before, after):
    global modified
    if modified.count(before) != 1:
        raise RuntimeError('V1 source guard mismatch')
    modified = modified.replace(before, after)


replace_once("A = K / 'inspect/sim-restore-20261009/data-app-probe'",
             "A = K / 'inspect/sim-restore-20261009/data-app-probe-v2'")
replace_once('android:versionCode="1" android:versionName="1"',
             'android:versionCode="2" android:versionName="2"')
replace_once('import android.net.NetworkCapabilities;', '''import android.net.NetworkCapabilities;
import android.net.LinkAddress;
import android.net.LinkProperties;
import android.net.RouteInfo;
import android.system.ErrnoException;
import java.net.Inet4Address;
import java.net.Inet6Address;
import java.net.SocketException;''')
replace_once('    private static boolean sameCellularDefault(', r'''    private static JSONObject linkSummary(LinkProperties properties) throws Exception {
        JSONObject result = new JSONObject().put("available", properties != null);
        if (properties == null) return result;
        int ipv4 = 0, ipv6 = 0, default4 = 0, default6 = 0;
        for (LinkAddress address : properties.getLinkAddresses()) {
            if (address.getAddress() instanceof Inet4Address) ipv4++;
            if (address.getAddress() instanceof Inet6Address) ipv6++;
        }
        for (RouteInfo route : properties.getRoutes()) {
            if (!route.isDefaultRoute()) continue;
            if (route.getDestination().getAddress() instanceof Inet4Address) default4++;
            if (route.getDestination().getAddress() instanceof Inet6Address) default6++;
        }
        String privateServer = properties.getPrivateDnsServerName();
        return result.put("interface_name", properties.getInterfaceName())
            .put("ipv4_address_present", ipv4 > 0).put("ipv4_address_count", ipv4)
            .put("ipv6_address_present", ipv6 > 0).put("ipv6_address_count", ipv6)
            .put("ipv4_default_route_present", default4 > 0).put("ipv4_default_route_count", default4)
            .put("ipv6_default_route_present", default6 > 0).put("ipv6_default_route_count", default6)
            .put("dns_count", properties.getDnsServers().size()).put("mtu", properties.getMtu())
            .put("private_dns_active", properties.isPrivateDnsActive())
            .put("private_dns_server_name_present", privateServer != null && !privateServer.isEmpty());
    }

    private static JSONArray errorChain(Throwable problem) throws Exception {
        JSONArray chain = new JSONArray();
        Throwable current = problem;
        for (int depth = 0; depth < 4 && current != null; depth++) {
            JSONObject error = new JSONObject().put("class", current.getClass().getSimpleName());
            if (current instanceof ErrnoException) error.put("errno", ((ErrnoException)current).errno);
            if (current instanceof SocketException) {
                String message = current.getMessage();
                String[] allowed = {"ENETUNREACH", "EHOSTUNREACH", "EACCES", "ECONNREFUSED",
                    "ETIMEDOUT", "ENETDOWN", "ECONNRESET", "EADDRNOTAVAIL", "EPERM",
                    "Network is unreachable", "Permission denied", "Software caused connection abort",
                    "Connection timed out"};
                JSONArray reasons = new JSONArray();
                if (message != null) {
                    for (String token : allowed) if (message.contains(token)) reasons.put(token);
                }
                error.put("reason_tokens", reasons);
            }
            chain.put(error);
            Throwable next = current.getCause();
            if (next == current) break;
            current = next;
        }
        return chain;
    }

    private static boolean sameCellularDefault(''')
replace_once('return result.put("transports", transports)',
             'return result.put("link_properties", linkSummary(manager.getLinkProperties(active)))\n            .put("transports", transports)')
replace_once('report.put("schema", 1).put("status", "RUNNING")',
             'report.put("schema", 2).put("status", "RUNNING")')
replace_once('.put("error", cause.getClass().getSimpleName()));',
             '.put("error", cause.getClass().getSimpleName()).put("cause_chain", errorChain(problem)));')
replace_once('report.put("status", "FAIL_EXCEPTION").put("error", problem.getClass().getSimpleName())',
             'report.put("status", "FAIL_EXCEPTION").put("error", problem.getClass().getSimpleName())\n                    .put("cause_chain", errorChain(problem))')
replace_once("'identifiers_collected': False, 'installed_on_device': False,",
             "'identifiers_collected': False, 'installed_on_device': False,\n    'version_code': 2, 'schema': 2, 'link_properties_allowlist': True, 'exception_chain_depth': 4,\n    'base_builder_sha256': '" + hashlib.sha256(original.encode()).hexdigest() + "',")

# Only the reviewed offline V1 builder is executed, with the checked V2 deltas.
# No phone operation exists in either builder.
exec(compile(modified, str(base.with_name('build-sim-data-app-probe-v2-generated.py')), 'exec'))
