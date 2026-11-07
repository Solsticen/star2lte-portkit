#!/system/bin/sh
# Temporary read-only normal-boot diagnostics. No identifiers or account data.
for DELAY in 0 10 20 30; do
    sleep "$DELAY"
    echo PORTKIT_USB_SNAPSHOT
    date
    id
    getenforce
    for PROP in ro.secure ro.debuggable ro.adb.secure service.adb.root service.adb.tcp.port persist.adb.tcp.port sys.usb.config sys.usb.state sys.usb.ffs.ready sys.usb.controller sys.usb.adb.disabled vendor.sys.usb.adb.disabled init.svc.adbd knox.kg.state; do
        echo "$PROP=$(getprop "$PROP")"
    done
    ps -A -Z | grep -E 'adbd|kgtaserv'
    for PID in $(pidof adbd); do
        echo "ADBD_PID=$PID"
        cat /proc/"$PID"/attr/current
        grep -E '^(Name|Uid|Gid|CapEff|Seccomp):' /proc/"$PID"/status
    done
    ls -ldZ /dev/usb-ffs /dev/usb-ffs/adb /dev/usb-ffs/adb/ep0 /dev/socket/adbd
    ls -ldZ /dev/__properties__
    ls -lZ /sys/class/udc
    for FILE in /config/usb_gadget/g1/UDC /config/usb_gadget/g1/configs/b.1/configuration /sys/class/udc/10c00000.dwc3/state; do
        echo "USB_PATH=$FILE"
        cat "$FILE"
    done
done
echo PORTKIT_USB_SNAPSHOT_END
