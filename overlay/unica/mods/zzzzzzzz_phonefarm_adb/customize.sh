SKIPUNZIP=1

[ "$TARGET_CODENAME" = "star2lte" ] || return 0

_PORTKIT_ADD_ADB_FUNCTION()
{
    local PARTITION="$1"
    local VALUE
    VALUE="$(GET_PROP "$PARTITION" "persist.sys.usb.config")"
    case ",$VALUE," in
        *,adb,*) ;;
        ,,) SET_PROP "$PARTITION" "persist.sys.usb.config" "adb" ;;
        *) SET_PROP "$PARTITION" "persist.sys.usb.config" "$VALUE,adb" ;;
    esac
}

for PARTITION in system product vendor odm; do
    _PORTKIT_ADD_ADB_FUNCTION "$PARTITION"
done

SET_PROP "system" "ro.adb.secure" "0"
SET_PROP "vendor" "ro.adb.secure" "0"
SET_PROP "system" "ro.debuggable" "1"
SET_PROP "system" "ro.secure" "1"
SET_PROP "system" "service.adb.root" "1"
SET_PROP "system" "persist.adb.tcp.port" "-1"
SET_PROP "system" "service.adb.tcp.port" "-1"
SET_PROP "system" "persist.adb.tls_server.enable" "0"
SET_PROP "system" "service.adb.tls.port" "-1"
SET_PROP "vendor" "persist.adb.tcp.port" "-1"

USB_RC="$WORK_DIR/system/system/etc/init/hw/init.usb.rc"
if [ -f "$USB_RC" ] && ! grep -q "portkit-usb-adb" "$USB_RC"; then
    cat >> "$USB_RC" <<'EOF'

# portkit-usb-adb: fixed USB-only phone-farm profile
on property:sys.boot_completed=1
    setprop persist.adb.tcp.port -1
    setprop service.adb.tcp.port -1
    setprop persist.adb.tls_server.enable 0
    setprop service.adb.tls.port -1
    start adbd
EOF
fi

unset -f _PORTKIT_ADD_ADB_FUNCTION
LOG "- USB ADB enabled; RSA authentication off; adb root allowed; TCP ADB disabled"
