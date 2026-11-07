#!/system/bin/sh
# Default only: preserve any existing SetupWizard/user selection.
# Rampart itself applies the protected secure switch from this setup selection.
seed_attempt=0
while [ "$seed_attempt" -lt 90 ]; do
    current_value="$(timeout 2 /system/bin/settings --user 0 get system rampart_suw_main_on 2>/dev/null)"
    query_result=$?
    if [ "$query_result" = 0 ]; then
        case "$current_value" in
            0|1)
                /system/bin/log -t PortkitAutoBlocker "Existing setup selection preserved: $current_value"
                exit 0
                ;;
            null)
                timeout 2 /system/bin/settings --user 0 put system rampart_suw_main_on 0 || exit 1
                verified_value="$(timeout 2 /system/bin/settings --user 0 get system rampart_suw_main_on 2>/dev/null)"
                [ "$verified_value" = 0 ] || exit 1
                /system/bin/log -t PortkitAutoBlocker "Missing setup selection initialized OFF"
                exit 0
                ;;
        esac
    fi
    seed_attempt=$((seed_attempt + 1))
    sleep 1
done
/system/bin/log -p e -t PortkitAutoBlocker "Settings service not ready; no selection changed"
exit 1
