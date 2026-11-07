#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
mountpoint -q /system_root
mountpoint -q /vendor
SRC=/data/local/tmp/portkit-phonefarm-cleanup
SAVE=/cache/portkit-phonefarm-before
sha() { sha256sum "$1" | cut -d ' ' -f 1; }
put() {
 mkdir -p "$(dirname "$2")"
 cp "$1" "$2.portkit-pf-next"
 chown "${4:-0:0}" "$2.portkit-pf-next"
 chmod 0644 "$2.portkit-pf-next"
 chcon "$3" "$2.portkit-pf-next" || true
 ls -lZ "$2.portkit-pf-next" | grep -q "$3"
 [ "$(sha "$1")" = "$(sha "$2.portkit-pf-next")" ]
 mv "$2.portkit-pf-next" "$2"
}
restore() {
put "$SAVE/vendor__etc__init__android.hardware.bluetooth@1.0-service.rc" "/vendor/etc/init/android.hardware.bluetooth@1.0-service.rc" u:object_r:vendor_configs_file:s0 0:0
put "$SAVE/vendor__etc__init__face-default-sec.rc" "/vendor/etc/init/face-default-sec.rc" u:object_r:vendor_configs_file:s0 0:0
put "$SAVE/vendor__etc__init__init.baseband.rc" "/vendor/etc/init/init.baseband.rc" u:object_r:vendor_configs_file:s0 0:0
put "$SAVE/vendor__etc__init__vendor.samsung.hardware.biometrics.face@2.0-service.rc" "/vendor/etc/init/vendor.samsung.hardware.biometrics.face@2.0-service.rc" u:object_r:vendor_configs_file:s0 0:0
put "$SAVE/vendor__etc__init__vendor.samsung.rilchip.slsi.rc" "/vendor/etc/init/vendor.samsung.rilchip.slsi.rc" u:object_r:vendor_configs_file:s0 0:0
put "$SAVE/vendor__etc__init__vendor.sem.rilchip.rc" "/vendor/etc/init/vendor.sem.rilchip.rc" u:object_r:vendor_configs_file:s0 0:0
put "$SAVE/system__etc__init__imsd.rc" "/system_root/system/etc/init/imsd.rc" u:object_r:system_file:s0 0:0
put "$SAVE/system__etc__init__init.rilchip.slsi.rc" "/system_root/system/etc/init/init.rilchip.slsi.rc" u:object_r:system_file:s0 0:0
put "$SAVE/system__etc__init__init.rilcommon.rc" "/system_root/system/etc/init/init.rilcommon.rc" u:object_r:system_file:s0 0:0
put "$SAVE/vendor__etc__vintf__manifest.xml" "/vendor/etc/vintf/manifest.xml" u:object_r:vendor_configs_file:s0 0:0
put "$SAVE/vendor__etc__vintf__manifest__bluetooth_audio.xml" "/vendor/etc/vintf/manifest/bluetooth_audio.xml" u:object_r:vendor_configs_file:s0 0:0
put "$SAVE/vendor__etc__vintf__manifest__face-default-sec.xml" "/vendor/etc/vintf/manifest/face-default-sec.xml" u:object_r:vendor_configs_file:s0 0:0
put "$SAVE/vendor__etc__vintf__manifest__vendor.samsung.hardware.radio.exclude.slsi.xml" "/vendor/etc/vintf/manifest/vendor.samsung.hardware.radio.exclude.slsi.xml" u:object_r:vendor_configs_file:s0 0:0
put "$SAVE/vendor__etc__vintf__manifest__vendor.samsung.hardware.radio_manifest_2_31.xml" "/vendor/etc/vintf/manifest/vendor.samsung.hardware.radio_manifest_2_31.xml" u:object_r:vendor_configs_file:s0 0:0
put "$SAVE/vendor__etc__vintf__manifest__vendor.samsung.hardware.sehradio_manifest_2_31.xml" "/vendor/etc/vintf/manifest/vendor.samsung.hardware.sehradio_manifest_2_31.xml" u:object_r:vendor_configs_file:s0 0:0
put "$SAVE/system__etc__vintf__compatibility_matrix.202404.xml" "/system_root/system/etc/vintf/compatibility_matrix.202404.xml" u:object_r:system_file:s0 0:0
put "$SAVE/system__etc__vintf__compatibility_matrix.202504.xml" "/system_root/system/etc/vintf/compatibility_matrix.202504.xml" u:object_r:system_file:s0 0:0
put "$SAVE/system__etc__vintf__compatibility_matrix.6.xml" "/system_root/system/etc/vintf/compatibility_matrix.6.xml" u:object_r:system_file:s0 0:0
put "$SAVE/system__etc__vintf__compatibility_matrix.7.xml" "/system_root/system/etc/vintf/compatibility_matrix.7.xml" u:object_r:system_file:s0 0:0
put "$SAVE/system__etc__vintf__compatibility_matrix.8.xml" "/system_root/system/etc/vintf/compatibility_matrix.8.xml" u:object_r:system_file:s0 0:0
put "$SAVE/system__etc__vintf__compatibility_matrix.device.xml" "/system_root/system/etc/vintf/compatibility_matrix.device.xml" u:object_r:system_file:s0 0:0
put "$SAVE/system__build.prop" "/system_root/system/build.prop" u:object_r:system_file:s0 0:0
put "$SAVE/system__etc__init__portkit-boot-logcat.rc" "/system_root/system/etc/init/portkit-boot-logcat.rc" u:object_r:system_file:s0 0:0
put "$SAVE/system__etc__init__portkit-early-logcat.rc" "/system_root/system/etc/init/portkit-early-logcat.rc" u:object_r:system_file:s0 0:0
put "$SAVE/system__etc__init__portkit-keystore-probe.rc" "/system_root/system/etc/init/portkit-keystore-probe.rc" u:object_r:system_file:s0 0:0
put "$SAVE/system__etc__init__portkit-usb-snapshot.rc" "/system_root/system/etc/init/portkit-usb-snapshot.rc" u:object_r:system_file:s0 0:0
if [ -e "/system_root/system/etc/permissions/portkit-phonefarm-unsupported.xml" ]; then [ "$(sha "/system_root/system/etc/permissions/portkit-phonefarm-unsupported.xml")" = aca3acc6d95c6a9661c8924b72a2112039b89a17078bafdf8832504723f1ea2e ] && rm "/system_root/system/etc/permissions/portkit-phonefarm-unsupported.xml"; fi
if [ -e "/system_root/system/etc/portkit/phonefarm-consumers.sh" ]; then [ "$(sha "/system_root/system/etc/portkit/phonefarm-consumers.sh")" = 51b37454d47a4dc2a991d281bd5f5eede649f2e8bfb38991cf41914e3d84c947 ] && rm "/system_root/system/etc/portkit/phonefarm-consumers.sh"; fi
if [ -e "/system_root/system/etc/init/portkit-phonefarm-consumers.rc" ]; then [ "$(sha "/system_root/system/etc/init/portkit-phonefarm-consumers.rc")" = 3a0de6e3863174f88058ee673cfe1a9e7cfb13f1b053ac365b866f9e94ffa235 ] && rm "/system_root/system/etc/init/portkit-phonefarm-consumers.rc"; fi
if [ -e "/system_root/product/overlay/PhonefarmFrameworkOverlay.apk" ]; then [ "$(sha "/system_root/product/overlay/PhonefarmFrameworkOverlay.apk")" = af99c087ed40d91cd4518d40c6a8583f3f022b933aa9533b17a17deaebd3bead ] && rm "/system_root/product/overlay/PhonefarmFrameworkOverlay.apk"; fi
put "$SAVE/vendor__etc__init__emservice.rc" "/vendor/etc/init/emservice.rc" u:object_r:vendor_configs_file:s0 0:0
put "$SAVE/vendor__etc__init__init.vendor.rilcommon.rc" "/vendor/etc/init/init.vendor.rilcommon.rc" u:object_r:vendor_configs_file:s0 0:0
put "/data/local/tmp/portkit-systemui-face/SystemUI-before.apk" "/system_root/system/system_ext/priv-app/SystemUI/SystemUI.apk" u:object_r:system_file:s0 0:0
put "$SAVE/product__etc__build.prop" "/system_root/product/etc/build.prop" u:object_r:system_file:s0 0:0
put "$SAVE/system__system_ext__etc__build.prop" "/system_root/system/system_ext/etc/build.prop" u:object_r:system_file:s0 0:0
put "$SAVE/system__etc__floating_feature.xml" "/system_root/system/etc/floating_feature.xml" u:object_r:system_file:s0 0:0
put "/data/local/tmp/portkit-phonefarm-code-before/services-before.jar" "/system_root/system/framework/services.jar" u:object_r:system_file:s0 0:0
put "/cache/portkit-km3-before/keymaster4.rc" "/vendor/etc/init/android.hardware.keymaster@4.0-service.rc" u:object_r:vendor_configs_file:s0 0:0
put "$SAVE/vendor__etc__hyper__config_vendor.json" "/vendor/etc/hyper/config_vendor.json" u:object_r:vendor_configs_file:s0 0:0
put "/cache/portkit-panel-label-before/vendor-before.cil" "/vendor/etc/selinux/vendor_sepolicy.cil" u:object_r:vendor_configs_file:s0 0:0
put "/cache/portkit-panel-label-before/policy-before.bin" "/vendor/etc/selinux/precompiled_sepolicy" u:object_r:vendor_file:s0 0:2000
put "$SAVE/TasManager.apk" "/system_root/system/priv-app/TasManager/TasManager.apk" u:object_r:system_file:s0
}
[ "$(sha "$SAVE/vendor__etc__init__android.hardware.bluetooth@1.0-service.rc")" = d34d53b9ac36d0116a1c0d28df6d87e26056bb448a0e80a497b49b1f3f1afe2b ]
case "$(sha "/vendor/etc/init/android.hardware.bluetooth@1.0-service.rc")" in d34d53b9ac36d0116a1c0d28df6d87e26056bb448a0e80a497b49b1f3f1afe2b|53e7dbcaabe8d5a4455a4dfc67755b3ba99a092f2486392999cfbc259c708f06) ;; *) exit 1 ;; esac
[ "$(sha "$SAVE/vendor__etc__init__face-default-sec.rc")" = f63255ac851be96a02d843bc68ba7e228c658870dac322731e45f9541ecd091a ]
case "$(sha "/vendor/etc/init/face-default-sec.rc")" in f63255ac851be96a02d843bc68ba7e228c658870dac322731e45f9541ecd091a|53e7dbcaabe8d5a4455a4dfc67755b3ba99a092f2486392999cfbc259c708f06) ;; *) exit 1 ;; esac
[ "$(sha "$SAVE/vendor__etc__init__init.baseband.rc")" = 81e96843fca545909bd867f304fc98a4edabfc9c6f4c58126adcb7ce24a34622 ]
case "$(sha "/vendor/etc/init/init.baseband.rc")" in 81e96843fca545909bd867f304fc98a4edabfc9c6f4c58126adcb7ce24a34622|e5cb4cf81874e5cdf8cd99c62acb3a5ac62f6e0ae8619745794c5475c4f0b8e8) ;; *) exit 1 ;; esac
[ "$(sha "$SAVE/vendor__etc__init__vendor.samsung.hardware.biometrics.face@2.0-service.rc")" = 6bb4bfe7682434019367951301a851e2ec331037484d5313a09c81289b26b247 ]
case "$(sha "/vendor/etc/init/vendor.samsung.hardware.biometrics.face@2.0-service.rc")" in 6bb4bfe7682434019367951301a851e2ec331037484d5313a09c81289b26b247|53e7dbcaabe8d5a4455a4dfc67755b3ba99a092f2486392999cfbc259c708f06) ;; *) exit 1 ;; esac
[ "$(sha "$SAVE/vendor__etc__init__vendor.samsung.rilchip.slsi.rc")" = f3e6eb2e5330a3ba5e1a650ca6fc39b0b9ba25b9843743b7da8f15632a83380f ]
case "$(sha "/vendor/etc/init/vendor.samsung.rilchip.slsi.rc")" in f3e6eb2e5330a3ba5e1a650ca6fc39b0b9ba25b9843743b7da8f15632a83380f|0dc6d1dac2407bf32b190052aa75ad605b9fecfc565d6a9b06953dcccb2ef9f9) ;; *) exit 1 ;; esac
[ "$(sha "$SAVE/vendor__etc__init__vendor.sem.rilchip.rc")" = f3e6eb2e5330a3ba5e1a650ca6fc39b0b9ba25b9843743b7da8f15632a83380f ]
case "$(sha "/vendor/etc/init/vendor.sem.rilchip.rc")" in f3e6eb2e5330a3ba5e1a650ca6fc39b0b9ba25b9843743b7da8f15632a83380f|0dc6d1dac2407bf32b190052aa75ad605b9fecfc565d6a9b06953dcccb2ef9f9) ;; *) exit 1 ;; esac
[ "$(sha "$SAVE/system__etc__init__imsd.rc")" = 08ff51470ca1edc4c3643bea1de5f4c536041d8454f193a2910670eb545ed96c ]
case "$(sha "/system_root/system/etc/init/imsd.rc")" in 08ff51470ca1edc4c3643bea1de5f4c536041d8454f193a2910670eb545ed96c|53e7dbcaabe8d5a4455a4dfc67755b3ba99a092f2486392999cfbc259c708f06) ;; *) exit 1 ;; esac
[ "$(sha "$SAVE/system__etc__init__init.rilchip.slsi.rc")" = e6d37d87b540b992def3426b3820875899dfd45a2b9da01c302502dc3ebcd5c4 ]
case "$(sha "/system_root/system/etc/init/init.rilchip.slsi.rc")" in e6d37d87b540b992def3426b3820875899dfd45a2b9da01c302502dc3ebcd5c4|d8b5dbdbe0924cfbb365d519da62d451999a71658bbf84f824ed5e9ab4470514) ;; *) exit 1 ;; esac
[ "$(sha "$SAVE/system__etc__init__init.rilcommon.rc")" = b6e0aa7effd1102050fe641c13890c75332450d32542b146de018383a0098426 ]
case "$(sha "/system_root/system/etc/init/init.rilcommon.rc")" in b6e0aa7effd1102050fe641c13890c75332450d32542b146de018383a0098426|c5173ac114b213082d024b31ed338e0873c3056d5ae7e5b18e75665ca4a1499d) ;; *) exit 1 ;; esac
[ "$(sha "$SAVE/vendor__etc__vintf__manifest.xml")" = 401a693508e7acffbf2138a4bea72ae41fc77b0dc4c3685a91dc49d64f90881a ]
case "$(sha "/vendor/etc/vintf/manifest.xml")" in 401a693508e7acffbf2138a4bea72ae41fc77b0dc4c3685a91dc49d64f90881a|55a27df0aec07e4948dea22226b9f02dbd7f3defbec1911d1907c8cbde65ffb5) ;; *) exit 1 ;; esac
[ "$(sha "$SAVE/vendor__etc__vintf__manifest__bluetooth_audio.xml")" = 2be555f9e8ad4a18202765185ed9d93b3aae14940bc6493bd36713a811a48256 ]
case "$(sha "/vendor/etc/vintf/manifest/bluetooth_audio.xml")" in 2be555f9e8ad4a18202765185ed9d93b3aae14940bc6493bd36713a811a48256|feba38d5133b9108416fa4f2d3258b340fc4c58c5533f6da3177fe7077ecefd0) ;; *) exit 1 ;; esac
[ "$(sha "$SAVE/vendor__etc__vintf__manifest__face-default-sec.xml")" = ad3330f3a98692b57bc6c1a97b848d11474bbeffa1b9f08191144828c2f43749 ]
case "$(sha "/vendor/etc/vintf/manifest/face-default-sec.xml")" in ad3330f3a98692b57bc6c1a97b848d11474bbeffa1b9f08191144828c2f43749|feba38d5133b9108416fa4f2d3258b340fc4c58c5533f6da3177fe7077ecefd0) ;; *) exit 1 ;; esac
[ "$(sha "$SAVE/vendor__etc__vintf__manifest__vendor.samsung.hardware.radio.exclude.slsi.xml")" = 9170f74f18a2f2fba6718711c521718681cfaf826c6b3d4fcb7b46c008f02731 ]
case "$(sha "/vendor/etc/vintf/manifest/vendor.samsung.hardware.radio.exclude.slsi.xml")" in 9170f74f18a2f2fba6718711c521718681cfaf826c6b3d4fcb7b46c008f02731|feba38d5133b9108416fa4f2d3258b340fc4c58c5533f6da3177fe7077ecefd0) ;; *) exit 1 ;; esac
[ "$(sha "$SAVE/vendor__etc__vintf__manifest__vendor.samsung.hardware.radio_manifest_2_31.xml")" = f7d0dfced1b52feb24202d9d8ce1e179dfd67f4c57d42081f57171da03922f2f ]
case "$(sha "/vendor/etc/vintf/manifest/vendor.samsung.hardware.radio_manifest_2_31.xml")" in f7d0dfced1b52feb24202d9d8ce1e179dfd67f4c57d42081f57171da03922f2f|feba38d5133b9108416fa4f2d3258b340fc4c58c5533f6da3177fe7077ecefd0) ;; *) exit 1 ;; esac
[ "$(sha "$SAVE/vendor__etc__vintf__manifest__vendor.samsung.hardware.sehradio_manifest_2_31.xml")" = ad87982c72367cea3f368a023db52ef9a0b7da512d2b9689db8e3ccd89987afe ]
case "$(sha "/vendor/etc/vintf/manifest/vendor.samsung.hardware.sehradio_manifest_2_31.xml")" in ad87982c72367cea3f368a023db52ef9a0b7da512d2b9689db8e3ccd89987afe|feba38d5133b9108416fa4f2d3258b340fc4c58c5533f6da3177fe7077ecefd0) ;; *) exit 1 ;; esac
[ "$(sha "$SAVE/system__etc__vintf__compatibility_matrix.202404.xml")" = 5001dbc32df6a9f82e094445d25d1b026d075dec00bf7dfe4172265233e79de4 ]
case "$(sha "/system_root/system/etc/vintf/compatibility_matrix.202404.xml")" in 5001dbc32df6a9f82e094445d25d1b026d075dec00bf7dfe4172265233e79de4|2f94f6e2a84eee556afd4aa00207902568df74abed9408199c356431228f880c) ;; *) exit 1 ;; esac
[ "$(sha "$SAVE/system__etc__vintf__compatibility_matrix.202504.xml")" = 53ee125f81c3bb4eca9e054a5706351960adc194b82d94896164a4ab85c24cf5 ]
case "$(sha "/system_root/system/etc/vintf/compatibility_matrix.202504.xml")" in 53ee125f81c3bb4eca9e054a5706351960adc194b82d94896164a4ab85c24cf5|dfee589a6bbfe720e58dc4ece62fb48bdc2410b532b74628009ea1baa587cdff) ;; *) exit 1 ;; esac
[ "$(sha "$SAVE/system__etc__vintf__compatibility_matrix.6.xml")" = b016b01cee0048a1a8a0c75f1e648bb18d71d7b57fc5539f7253add9ddedf81b ]
case "$(sha "/system_root/system/etc/vintf/compatibility_matrix.6.xml")" in b016b01cee0048a1a8a0c75f1e648bb18d71d7b57fc5539f7253add9ddedf81b|81ea319ecbdb5866e03573f27534a119245cf5319aba6d474b1e482251541520) ;; *) exit 1 ;; esac
[ "$(sha "$SAVE/system__etc__vintf__compatibility_matrix.7.xml")" = 557a83c90b9f17e43be230ae4e47b06de1db289b2c8106d8902b60f2ad856fc9 ]
case "$(sha "/system_root/system/etc/vintf/compatibility_matrix.7.xml")" in 557a83c90b9f17e43be230ae4e47b06de1db289b2c8106d8902b60f2ad856fc9|01b49d765a1430582c0a74eacb3eb26ff3ed34656d4e543aae7680a9617d0265) ;; *) exit 1 ;; esac
[ "$(sha "$SAVE/system__etc__vintf__compatibility_matrix.8.xml")" = 4b2ce2cdf78d906707c75572a9350dfa35d0da87b4bc9abd03b4bf24f7df99a2 ]
case "$(sha "/system_root/system/etc/vintf/compatibility_matrix.8.xml")" in 4b2ce2cdf78d906707c75572a9350dfa35d0da87b4bc9abd03b4bf24f7df99a2|def7f3ebbbccb457e746aab1fb6364f5ba4cdbe193375a5b8dff746082c66fe3) ;; *) exit 1 ;; esac
[ "$(sha "$SAVE/system__etc__vintf__compatibility_matrix.device.xml")" = 5680643c2400caa4ff8fdd9a52cd593eb29c1ff277c3a926bdf6e84761e413e6 ]
case "$(sha "/system_root/system/etc/vintf/compatibility_matrix.device.xml")" in 5680643c2400caa4ff8fdd9a52cd593eb29c1ff277c3a926bdf6e84761e413e6|6614fa641b6a16cc84228f99ed1ffb2884af38615cf234ea24d25dc98d5aed3b) ;; *) exit 1 ;; esac
[ "$(sha "$SAVE/system__build.prop")" = e95569e59f509c0f1a3c1069e8ba773007a206f9506aebaf2a2f9faecb887018 ]
case "$(sha "/system_root/system/build.prop")" in e95569e59f509c0f1a3c1069e8ba773007a206f9506aebaf2a2f9faecb887018|37c79f294600b89720c807eb4a49f26267dc2fecaa51c6605155763aa8d8f556) ;; *) exit 1 ;; esac
[ "$(sha "$SAVE/system__etc__init__portkit-boot-logcat.rc")" = efd50ccbf54c5a14ddd4c95808a9ef4d9d72df35ad0e6c3494cfa540851ce855 ]
case "$(sha "/system_root/system/etc/init/portkit-boot-logcat.rc")" in efd50ccbf54c5a14ddd4c95808a9ef4d9d72df35ad0e6c3494cfa540851ce855|45383c330bc43232b35f8a18658e40595fd1bd6082968ebbab8db7fbf1b50d5d) ;; *) exit 1 ;; esac
[ "$(sha "$SAVE/system__etc__init__portkit-early-logcat.rc")" = f62472e2988b62e713300b3360de57dc87793b67cdcfc098562cb48b22ef11c8 ]
case "$(sha "/system_root/system/etc/init/portkit-early-logcat.rc")" in f62472e2988b62e713300b3360de57dc87793b67cdcfc098562cb48b22ef11c8|51f54c1f54385e390bd3622a8b6090eed000df78fdf7ad0876a387d0a8c5bd44) ;; *) exit 1 ;; esac
[ "$(sha "$SAVE/system__etc__init__portkit-keystore-probe.rc")" = 84c11b7f2dffe787e0b4bccacef025b53c1f03012c35da850577fe9de1b53749 ]
case "$(sha "/system_root/system/etc/init/portkit-keystore-probe.rc")" in 84c11b7f2dffe787e0b4bccacef025b53c1f03012c35da850577fe9de1b53749|580cadab7f6433c8bb602b1e71bac90477660b710098067f17c9aa7243ff2825) ;; *) exit 1 ;; esac
[ "$(sha "$SAVE/system__etc__init__portkit-usb-snapshot.rc")" = f4990cc900521aecef935784162b14d5bf33d9f44adb2e747b36ebec1d54babf ]
case "$(sha "/system_root/system/etc/init/portkit-usb-snapshot.rc")" in f4990cc900521aecef935784162b14d5bf33d9f44adb2e747b36ebec1d54babf|fd107f7c7eb046e9d5f234a692d66c913ab10a282700a46027060e614ee34a7a) ;; *) exit 1 ;; esac
if [ -e "/system_root/system/etc/permissions/portkit-phonefarm-unsupported.xml" ]; then [ "$(sha "/system_root/system/etc/permissions/portkit-phonefarm-unsupported.xml")" = aca3acc6d95c6a9661c8924b72a2112039b89a17078bafdf8832504723f1ea2e ]; fi
if [ -e "/system_root/system/etc/portkit/phonefarm-consumers.sh" ]; then [ "$(sha "/system_root/system/etc/portkit/phonefarm-consumers.sh")" = 51b37454d47a4dc2a991d281bd5f5eede649f2e8bfb38991cf41914e3d84c947 ]; fi
if [ -e "/system_root/system/etc/init/portkit-phonefarm-consumers.rc" ]; then [ "$(sha "/system_root/system/etc/init/portkit-phonefarm-consumers.rc")" = 3a0de6e3863174f88058ee673cfe1a9e7cfb13f1b053ac365b866f9e94ffa235 ]; fi
if [ -e "/system_root/product/overlay/PhonefarmFrameworkOverlay.apk" ]; then [ "$(sha "/system_root/product/overlay/PhonefarmFrameworkOverlay.apk")" = af99c087ed40d91cd4518d40c6a8583f3f022b933aa9533b17a17deaebd3bead ]; fi
[ "$(sha "$SAVE/vendor__etc__init__emservice.rc")" = 82f3f984bb5db1ed1d33ffd294e41dd906bb1909f1647d9434197917b7f55224 ]
case "$(sha "/vendor/etc/init/emservice.rc")" in 82f3f984bb5db1ed1d33ffd294e41dd906bb1909f1647d9434197917b7f55224|d15a6e6cbf88ab782f641586311aafc890851da6dcc43892fe5b4d1d4f67cfa7) ;; *) exit 1 ;; esac
[ "$(sha "$SAVE/vendor__etc__init__init.vendor.rilcommon.rc")" = 43c614b37526e95b69e1a584c6aabb526aa123151cdd3edadda4196fd0eab1f2 ]
case "$(sha "/vendor/etc/init/init.vendor.rilcommon.rc")" in 43c614b37526e95b69e1a584c6aabb526aa123151cdd3edadda4196fd0eab1f2|d15a6e6cbf88ab782f641586311aafc890851da6dcc43892fe5b4d1d4f67cfa7) ;; *) exit 1 ;; esac
[ "$(sha "/data/local/tmp/portkit-systemui-face/SystemUI-before.apk")" = 8f0edf82dde2a8c607617d477ee392c14bc51e00cd77ed0128774f5b0b0e7fe0 ]
case "$(sha "/system_root/system/system_ext/priv-app/SystemUI/SystemUI.apk")" in 8f0edf82dde2a8c607617d477ee392c14bc51e00cd77ed0128774f5b0b0e7fe0|bf3a703a80136bdf3726089c3e65043f503e5f7cd68fe15d9b93b5df75e78743) ;; *) exit 1 ;; esac
[ "$(sha "$SAVE/product__etc__build.prop")" = 7601f16cd0a8fd1989efb1d1969a804cdd688570869ae418acfac1768a3c4984 ]
case "$(sha "/system_root/product/etc/build.prop")" in 7601f16cd0a8fd1989efb1d1969a804cdd688570869ae418acfac1768a3c4984|ec1fd14fef22ca33ea3d899e09b0bffcd882d8e3366e778a0581d7349bb4da1e) ;; *) exit 1 ;; esac
[ "$(sha "$SAVE/system__system_ext__etc__build.prop")" = d69bdb77858c94e1f279dc3d0af8b1ee42ef9a19f40230ab302ab90c304aa16f ]
case "$(sha "/system_root/system/system_ext/etc/build.prop")" in d69bdb77858c94e1f279dc3d0af8b1ee42ef9a19f40230ab302ab90c304aa16f|8878d8d5a8f8182fd5b9a0d5e0c7d84f5dc03ebb4553c00255f9cdf04ff9d06b) ;; *) exit 1 ;; esac
[ "$(sha "$SAVE/system__etc__floating_feature.xml")" = e86a89afc6dad130f45705b1a70c83d5e03194f56ad4196700b08041985985f1 ]
case "$(sha "/system_root/system/etc/floating_feature.xml")" in e86a89afc6dad130f45705b1a70c83d5e03194f56ad4196700b08041985985f1|0ed9a71cfdd50bd527fc4cac2d7fc70d78c2b943fd17e6a906b865ec6ef3057c) ;; *) exit 1 ;; esac
[ "$(sha "/data/local/tmp/portkit-phonefarm-code-before/services-before.jar")" = 76ab39d967a4952314a37dcea8339efb1d1c9fda06977e8eb3f7156f04caac68 ]
case "$(sha "/system_root/system/framework/services.jar")" in 76ab39d967a4952314a37dcea8339efb1d1c9fda06977e8eb3f7156f04caac68|dc4ae1a9fad2952502d864a4b34b162e62b8404c87bf9b04de91a97c8f6c3d4f) ;; *) exit 1 ;; esac
[ "$(sha "/cache/portkit-km3-before/keymaster4.rc")" = 19e08c038d8fe2ad46f55429c6ee8022c8fc0d5c6f27ec5b672e18b797289e4a ]
case "$(sha "/vendor/etc/init/android.hardware.keymaster@4.0-service.rc")" in 19e08c038d8fe2ad46f55429c6ee8022c8fc0d5c6f27ec5b672e18b797289e4a|bcc2819ff403709d6319ddbb9f65f54849a855a6871b4dc9c5de7f02e6d8b963) ;; *) exit 1 ;; esac
[ "$(sha "$SAVE/vendor__etc__hyper__config_vendor.json")" = 4109ea529102dab0969b0949bbe45fd19ffe9ca4f113da1736cbdda14dae5799 ]
case "$(sha "/vendor/etc/hyper/config_vendor.json")" in 4109ea529102dab0969b0949bbe45fd19ffe9ca4f113da1736cbdda14dae5799|18e2f404cc0de9e11a1c5ac0862dc199a56ee434d241ef9d3193f56432f65a6b) ;; *) exit 1 ;; esac
[ "$(sha "/cache/portkit-panel-label-before/vendor-before.cil")" = e88193da6b16dc55a4a2e4e10d2cfb61ba42a27686a53018891b3ac7bddec94a ]
case "$(sha "/vendor/etc/selinux/vendor_sepolicy.cil")" in e88193da6b16dc55a4a2e4e10d2cfb61ba42a27686a53018891b3ac7bddec94a|df212c39802599382cc5e611aa3b76fc0c700e68b59a7b8be2b060b50f6aec9f) ;; *) exit 1 ;; esac
[ "$(sha "/cache/portkit-panel-label-before/policy-before.bin")" = 4062a455dc27d49aba1b86010ee9c625a95a777bdb4f5ea50bf04d654e0f1829 ]
case "$(sha "/vendor/etc/selinux/precompiled_sepolicy")" in 4062a455dc27d49aba1b86010ee9c625a95a777bdb4f5ea50bf04d654e0f1829|ce3e744985f5b89d00e1ae3e98c82600c5515a1704ccc83f7f95d91fe47c1472) ;; *) exit 1 ;; esac
[ "$(sha "$SAVE/TasManager.apk")" = 2174bf39e7b5385ad3c46d424a41e356208a582303ac8d18aaa6a38452cc4bf6 ]
if [ -e "/system_root/system/priv-app/TasManager/TasManager.apk" ]; then [ "$(sha "/system_root/system/priv-app/TasManager/TasManager.apk")" = 2174bf39e7b5385ad3c46d424a41e356208a582303ac8d18aaa6a38452cc4bf6 ]; fi
mount -o remount,rw /system_root
mount -o remount,rw /vendor
trap 'sync; mount -o remount,ro /system_root; mount -o remount,ro /vendor' EXIT
restore
echo PHONEFARM_CLEANUP_CODE_ROLLBACK_COMPLETE
