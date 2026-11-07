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
[ "$(sha "$SRC/vendor__etc__init__android.hardware.bluetooth@1.0-service.rc")" = 53e7dbcaabe8d5a4455a4dfc67755b3ba99a092f2486392999cfbc259c708f06 ]
[ "$(sha "/vendor/etc/init/android.hardware.bluetooth@1.0-service.rc")" = d34d53b9ac36d0116a1c0d28df6d87e26056bb448a0e80a497b49b1f3f1afe2b ]
[ "$(sha "$SRC/vendor__etc__init__face-default-sec.rc")" = 53e7dbcaabe8d5a4455a4dfc67755b3ba99a092f2486392999cfbc259c708f06 ]
[ "$(sha "/vendor/etc/init/face-default-sec.rc")" = f63255ac851be96a02d843bc68ba7e228c658870dac322731e45f9541ecd091a ]
[ "$(sha "$SRC/vendor__etc__init__init.baseband.rc")" = e5cb4cf81874e5cdf8cd99c62acb3a5ac62f6e0ae8619745794c5475c4f0b8e8 ]
[ "$(sha "/vendor/etc/init/init.baseband.rc")" = 81e96843fca545909bd867f304fc98a4edabfc9c6f4c58126adcb7ce24a34622 ]
[ "$(sha "$SRC/vendor__etc__init__vendor.samsung.hardware.biometrics.face@2.0-service.rc")" = 53e7dbcaabe8d5a4455a4dfc67755b3ba99a092f2486392999cfbc259c708f06 ]
[ "$(sha "/vendor/etc/init/vendor.samsung.hardware.biometrics.face@2.0-service.rc")" = 6bb4bfe7682434019367951301a851e2ec331037484d5313a09c81289b26b247 ]
[ "$(sha "$SRC/vendor__etc__init__vendor.samsung.rilchip.slsi.rc")" = 0dc6d1dac2407bf32b190052aa75ad605b9fecfc565d6a9b06953dcccb2ef9f9 ]
[ "$(sha "/vendor/etc/init/vendor.samsung.rilchip.slsi.rc")" = f3e6eb2e5330a3ba5e1a650ca6fc39b0b9ba25b9843743b7da8f15632a83380f ]
[ "$(sha "$SRC/vendor__etc__init__vendor.sem.rilchip.rc")" = 0dc6d1dac2407bf32b190052aa75ad605b9fecfc565d6a9b06953dcccb2ef9f9 ]
[ "$(sha "/vendor/etc/init/vendor.sem.rilchip.rc")" = f3e6eb2e5330a3ba5e1a650ca6fc39b0b9ba25b9843743b7da8f15632a83380f ]
[ "$(sha "$SRC/system__etc__init__imsd.rc")" = 53e7dbcaabe8d5a4455a4dfc67755b3ba99a092f2486392999cfbc259c708f06 ]
[ "$(sha "/system_root/system/etc/init/imsd.rc")" = 08ff51470ca1edc4c3643bea1de5f4c536041d8454f193a2910670eb545ed96c ]
[ "$(sha "$SRC/system__etc__init__init.rilchip.slsi.rc")" = d8b5dbdbe0924cfbb365d519da62d451999a71658bbf84f824ed5e9ab4470514 ]
[ "$(sha "/system_root/system/etc/init/init.rilchip.slsi.rc")" = e6d37d87b540b992def3426b3820875899dfd45a2b9da01c302502dc3ebcd5c4 ]
[ "$(sha "$SRC/system__etc__init__init.rilcommon.rc")" = c5173ac114b213082d024b31ed338e0873c3056d5ae7e5b18e75665ca4a1499d ]
[ "$(sha "/system_root/system/etc/init/init.rilcommon.rc")" = b6e0aa7effd1102050fe641c13890c75332450d32542b146de018383a0098426 ]
[ "$(sha "$SRC/vendor__etc__vintf__manifest.xml")" = 55a27df0aec07e4948dea22226b9f02dbd7f3defbec1911d1907c8cbde65ffb5 ]
[ "$(sha "/vendor/etc/vintf/manifest.xml")" = 401a693508e7acffbf2138a4bea72ae41fc77b0dc4c3685a91dc49d64f90881a ]
[ "$(sha "$SRC/vendor__etc__vintf__manifest__bluetooth_audio.xml")" = feba38d5133b9108416fa4f2d3258b340fc4c58c5533f6da3177fe7077ecefd0 ]
[ "$(sha "/vendor/etc/vintf/manifest/bluetooth_audio.xml")" = 2be555f9e8ad4a18202765185ed9d93b3aae14940bc6493bd36713a811a48256 ]
[ "$(sha "$SRC/vendor__etc__vintf__manifest__face-default-sec.xml")" = feba38d5133b9108416fa4f2d3258b340fc4c58c5533f6da3177fe7077ecefd0 ]
[ "$(sha "/vendor/etc/vintf/manifest/face-default-sec.xml")" = ad3330f3a98692b57bc6c1a97b848d11474bbeffa1b9f08191144828c2f43749 ]
[ "$(sha "$SRC/vendor__etc__vintf__manifest__vendor.samsung.hardware.radio.exclude.slsi.xml")" = feba38d5133b9108416fa4f2d3258b340fc4c58c5533f6da3177fe7077ecefd0 ]
[ "$(sha "/vendor/etc/vintf/manifest/vendor.samsung.hardware.radio.exclude.slsi.xml")" = 9170f74f18a2f2fba6718711c521718681cfaf826c6b3d4fcb7b46c008f02731 ]
[ "$(sha "$SRC/vendor__etc__vintf__manifest__vendor.samsung.hardware.radio_manifest_2_31.xml")" = feba38d5133b9108416fa4f2d3258b340fc4c58c5533f6da3177fe7077ecefd0 ]
[ "$(sha "/vendor/etc/vintf/manifest/vendor.samsung.hardware.radio_manifest_2_31.xml")" = f7d0dfced1b52feb24202d9d8ce1e179dfd67f4c57d42081f57171da03922f2f ]
[ "$(sha "$SRC/vendor__etc__vintf__manifest__vendor.samsung.hardware.sehradio_manifest_2_31.xml")" = feba38d5133b9108416fa4f2d3258b340fc4c58c5533f6da3177fe7077ecefd0 ]
[ "$(sha "/vendor/etc/vintf/manifest/vendor.samsung.hardware.sehradio_manifest_2_31.xml")" = ad87982c72367cea3f368a023db52ef9a0b7da512d2b9689db8e3ccd89987afe ]
[ "$(sha "$SRC/system__etc__vintf__compatibility_matrix.202404.xml")" = 2f94f6e2a84eee556afd4aa00207902568df74abed9408199c356431228f880c ]
[ "$(sha "/system_root/system/etc/vintf/compatibility_matrix.202404.xml")" = 5001dbc32df6a9f82e094445d25d1b026d075dec00bf7dfe4172265233e79de4 ]
[ "$(sha "$SRC/system__etc__vintf__compatibility_matrix.202504.xml")" = dfee589a6bbfe720e58dc4ece62fb48bdc2410b532b74628009ea1baa587cdff ]
[ "$(sha "/system_root/system/etc/vintf/compatibility_matrix.202504.xml")" = 53ee125f81c3bb4eca9e054a5706351960adc194b82d94896164a4ab85c24cf5 ]
[ "$(sha "$SRC/system__etc__vintf__compatibility_matrix.6.xml")" = 81ea319ecbdb5866e03573f27534a119245cf5319aba6d474b1e482251541520 ]
[ "$(sha "/system_root/system/etc/vintf/compatibility_matrix.6.xml")" = b016b01cee0048a1a8a0c75f1e648bb18d71d7b57fc5539f7253add9ddedf81b ]
[ "$(sha "$SRC/system__etc__vintf__compatibility_matrix.7.xml")" = 01b49d765a1430582c0a74eacb3eb26ff3ed34656d4e543aae7680a9617d0265 ]
[ "$(sha "/system_root/system/etc/vintf/compatibility_matrix.7.xml")" = 557a83c90b9f17e43be230ae4e47b06de1db289b2c8106d8902b60f2ad856fc9 ]
[ "$(sha "$SRC/system__etc__vintf__compatibility_matrix.8.xml")" = def7f3ebbbccb457e746aab1fb6364f5ba4cdbe193375a5b8dff746082c66fe3 ]
[ "$(sha "/system_root/system/etc/vintf/compatibility_matrix.8.xml")" = 4b2ce2cdf78d906707c75572a9350dfa35d0da87b4bc9abd03b4bf24f7df99a2 ]
[ "$(sha "$SRC/system__etc__vintf__compatibility_matrix.device.xml")" = 6614fa641b6a16cc84228f99ed1ffb2884af38615cf234ea24d25dc98d5aed3b ]
[ "$(sha "/system_root/system/etc/vintf/compatibility_matrix.device.xml")" = 5680643c2400caa4ff8fdd9a52cd593eb29c1ff277c3a926bdf6e84761e413e6 ]
[ "$(sha "$SRC/system__build.prop")" = 37c79f294600b89720c807eb4a49f26267dc2fecaa51c6605155763aa8d8f556 ]
[ "$(sha "/system_root/system/build.prop")" = e95569e59f509c0f1a3c1069e8ba773007a206f9506aebaf2a2f9faecb887018 ]
[ "$(sha "$SRC/system__etc__init__portkit-boot-logcat.rc")" = 45383c330bc43232b35f8a18658e40595fd1bd6082968ebbab8db7fbf1b50d5d ]
[ "$(sha "/system_root/system/etc/init/portkit-boot-logcat.rc")" = efd50ccbf54c5a14ddd4c95808a9ef4d9d72df35ad0e6c3494cfa540851ce855 ]
[ "$(sha "$SRC/system__etc__init__portkit-early-logcat.rc")" = 51f54c1f54385e390bd3622a8b6090eed000df78fdf7ad0876a387d0a8c5bd44 ]
[ "$(sha "/system_root/system/etc/init/portkit-early-logcat.rc")" = f62472e2988b62e713300b3360de57dc87793b67cdcfc098562cb48b22ef11c8 ]
[ "$(sha "$SRC/system__etc__init__portkit-keystore-probe.rc")" = 580cadab7f6433c8bb602b1e71bac90477660b710098067f17c9aa7243ff2825 ]
[ "$(sha "/system_root/system/etc/init/portkit-keystore-probe.rc")" = 84c11b7f2dffe787e0b4bccacef025b53c1f03012c35da850577fe9de1b53749 ]
[ "$(sha "$SRC/system__etc__init__portkit-usb-snapshot.rc")" = fd107f7c7eb046e9d5f234a692d66c913ab10a282700a46027060e614ee34a7a ]
[ "$(sha "/system_root/system/etc/init/portkit-usb-snapshot.rc")" = f4990cc900521aecef935784162b14d5bf33d9f44adb2e747b36ebec1d54babf ]
[ "$(sha "$SRC/system__etc__permissions__portkit-phonefarm-unsupported.xml")" = aca3acc6d95c6a9661c8924b72a2112039b89a17078bafdf8832504723f1ea2e ]
[ ! -e "/system_root/system/etc/permissions/portkit-phonefarm-unsupported.xml" ] && [ ! -L "/system_root/system/etc/permissions/portkit-phonefarm-unsupported.xml" ]
[ "$(sha "$SRC/system__etc__portkit__phonefarm-consumers.sh")" = 51b37454d47a4dc2a991d281bd5f5eede649f2e8bfb38991cf41914e3d84c947 ]
[ ! -e "/system_root/system/etc/portkit/phonefarm-consumers.sh" ] && [ ! -L "/system_root/system/etc/portkit/phonefarm-consumers.sh" ]
[ "$(sha "$SRC/system__etc__init__portkit-phonefarm-consumers.rc")" = 3a0de6e3863174f88058ee673cfe1a9e7cfb13f1b053ac365b866f9e94ffa235 ]
[ ! -e "/system_root/system/etc/init/portkit-phonefarm-consumers.rc" ] && [ ! -L "/system_root/system/etc/init/portkit-phonefarm-consumers.rc" ]
[ "$(sha "$SRC/product__overlay__PhonefarmFrameworkOverlay.apk")" = af99c087ed40d91cd4518d40c6a8583f3f022b933aa9533b17a17deaebd3bead ]
[ ! -e "/system_root/product/overlay/PhonefarmFrameworkOverlay.apk" ] && [ ! -L "/system_root/product/overlay/PhonefarmFrameworkOverlay.apk" ]
[ "$(sha "$SRC/vendor__etc__init__emservice.rc")" = d15a6e6cbf88ab782f641586311aafc890851da6dcc43892fe5b4d1d4f67cfa7 ]
[ "$(sha "/vendor/etc/init/emservice.rc")" = 82f3f984bb5db1ed1d33ffd294e41dd906bb1909f1647d9434197917b7f55224 ]
[ "$(sha "$SRC/vendor__etc__init__init.vendor.rilcommon.rc")" = d15a6e6cbf88ab782f641586311aafc890851da6dcc43892fe5b4d1d4f67cfa7 ]
[ "$(sha "/vendor/etc/init/init.vendor.rilcommon.rc")" = 43c614b37526e95b69e1a584c6aabb526aa123151cdd3edadda4196fd0eab1f2 ]
[ "$(sha "$SRC/system__system_ext__priv-app__SystemUI__SystemUI.apk")" = bf3a703a80136bdf3726089c3e65043f503e5f7cd68fe15d9b93b5df75e78743 ]
[ "$(sha "/system_root/system/system_ext/priv-app/SystemUI/SystemUI.apk")" = 8f0edf82dde2a8c607617d477ee392c14bc51e00cd77ed0128774f5b0b0e7fe0 ]
[ "$(sha "$SRC/product__etc__build.prop")" = ec1fd14fef22ca33ea3d899e09b0bffcd882d8e3366e778a0581d7349bb4da1e ]
[ "$(sha "/system_root/product/etc/build.prop")" = 7601f16cd0a8fd1989efb1d1969a804cdd688570869ae418acfac1768a3c4984 ]
[ "$(sha "$SRC/system__system_ext__etc__build.prop")" = 8878d8d5a8f8182fd5b9a0d5e0c7d84f5dc03ebb4553c00255f9cdf04ff9d06b ]
[ "$(sha "/system_root/system/system_ext/etc/build.prop")" = d69bdb77858c94e1f279dc3d0af8b1ee42ef9a19f40230ab302ab90c304aa16f ]
[ "$(sha "$SRC/system__etc__floating_feature.xml")" = 0ed9a71cfdd50bd527fc4cac2d7fc70d78c2b943fd17e6a906b865ec6ef3057c ]
[ "$(sha "/system_root/system/etc/floating_feature.xml")" = e86a89afc6dad130f45705b1a70c83d5e03194f56ad4196700b08041985985f1 ]
[ "$(sha "$SRC/system__framework__services.jar")" = dc4ae1a9fad2952502d864a4b34b162e62b8404c87bf9b04de91a97c8f6c3d4f ]
[ "$(sha "/system_root/system/framework/services.jar")" = 76ab39d967a4952314a37dcea8339efb1d1c9fda06977e8eb3f7156f04caac68 ]
[ "$(sha "$SRC/vendor__etc__init__android.hardware.keymaster@4.0-service.rc")" = bcc2819ff403709d6319ddbb9f65f54849a855a6871b4dc9c5de7f02e6d8b963 ]
[ "$(sha "/vendor/etc/init/android.hardware.keymaster@4.0-service.rc")" = 19e08c038d8fe2ad46f55429c6ee8022c8fc0d5c6f27ec5b672e18b797289e4a ]
[ "$(sha "$SRC/vendor__etc__hyper__config_vendor.json")" = 18e2f404cc0de9e11a1c5ac0862dc199a56ee434d241ef9d3193f56432f65a6b ]
[ "$(sha "/vendor/etc/hyper/config_vendor.json")" = 4109ea529102dab0969b0949bbe45fd19ffe9ca4f113da1736cbdda14dae5799 ]
[ "$(sha "$SRC/vendor__etc__selinux__vendor_sepolicy.cil")" = df212c39802599382cc5e611aa3b76fc0c700e68b59a7b8be2b060b50f6aec9f ]
[ "$(sha "/vendor/etc/selinux/vendor_sepolicy.cil")" = e88193da6b16dc55a4a2e4e10d2cfb61ba42a27686a53018891b3ac7bddec94a ]
[ "$(sha "$SRC/vendor__etc__selinux__precompiled_sepolicy")" = ce3e744985f5b89d00e1ae3e98c82600c5515a1704ccc83f7f95d91fe47c1472 ]
[ "$(sha "/vendor/etc/selinux/precompiled_sepolicy")" = 4062a455dc27d49aba1b86010ee9c625a95a777bdb4f5ea50bf04d654e0f1829 ]
if [ "${1:-}" = --check ]; then echo PHONEFARM_CLEANUP_PRECHECK_PASS; exit 0; fi
mkdir -p "$SAVE"; chmod 0700 "$SAVE"
[ -e "$SAVE/vendor__etc__init__android.hardware.bluetooth@1.0-service.rc" ] || cp "/vendor/etc/init/android.hardware.bluetooth@1.0-service.rc" "$SAVE/vendor__etc__init__android.hardware.bluetooth@1.0-service.rc"
[ "$(sha "$SAVE/vendor__etc__init__android.hardware.bluetooth@1.0-service.rc")" = d34d53b9ac36d0116a1c0d28df6d87e26056bb448a0e80a497b49b1f3f1afe2b ]
[ -e "$SAVE/vendor__etc__init__face-default-sec.rc" ] || cp "/vendor/etc/init/face-default-sec.rc" "$SAVE/vendor__etc__init__face-default-sec.rc"
[ "$(sha "$SAVE/vendor__etc__init__face-default-sec.rc")" = f63255ac851be96a02d843bc68ba7e228c658870dac322731e45f9541ecd091a ]
[ -e "$SAVE/vendor__etc__init__init.baseband.rc" ] || cp "/vendor/etc/init/init.baseband.rc" "$SAVE/vendor__etc__init__init.baseband.rc"
[ "$(sha "$SAVE/vendor__etc__init__init.baseband.rc")" = 81e96843fca545909bd867f304fc98a4edabfc9c6f4c58126adcb7ce24a34622 ]
[ -e "$SAVE/vendor__etc__init__vendor.samsung.hardware.biometrics.face@2.0-service.rc" ] || cp "/vendor/etc/init/vendor.samsung.hardware.biometrics.face@2.0-service.rc" "$SAVE/vendor__etc__init__vendor.samsung.hardware.biometrics.face@2.0-service.rc"
[ "$(sha "$SAVE/vendor__etc__init__vendor.samsung.hardware.biometrics.face@2.0-service.rc")" = 6bb4bfe7682434019367951301a851e2ec331037484d5313a09c81289b26b247 ]
[ -e "$SAVE/vendor__etc__init__vendor.samsung.rilchip.slsi.rc" ] || cp "/vendor/etc/init/vendor.samsung.rilchip.slsi.rc" "$SAVE/vendor__etc__init__vendor.samsung.rilchip.slsi.rc"
[ "$(sha "$SAVE/vendor__etc__init__vendor.samsung.rilchip.slsi.rc")" = f3e6eb2e5330a3ba5e1a650ca6fc39b0b9ba25b9843743b7da8f15632a83380f ]
[ -e "$SAVE/vendor__etc__init__vendor.sem.rilchip.rc" ] || cp "/vendor/etc/init/vendor.sem.rilchip.rc" "$SAVE/vendor__etc__init__vendor.sem.rilchip.rc"
[ "$(sha "$SAVE/vendor__etc__init__vendor.sem.rilchip.rc")" = f3e6eb2e5330a3ba5e1a650ca6fc39b0b9ba25b9843743b7da8f15632a83380f ]
[ -e "$SAVE/system__etc__init__imsd.rc" ] || cp "/system_root/system/etc/init/imsd.rc" "$SAVE/system__etc__init__imsd.rc"
[ "$(sha "$SAVE/system__etc__init__imsd.rc")" = 08ff51470ca1edc4c3643bea1de5f4c536041d8454f193a2910670eb545ed96c ]
[ -e "$SAVE/system__etc__init__init.rilchip.slsi.rc" ] || cp "/system_root/system/etc/init/init.rilchip.slsi.rc" "$SAVE/system__etc__init__init.rilchip.slsi.rc"
[ "$(sha "$SAVE/system__etc__init__init.rilchip.slsi.rc")" = e6d37d87b540b992def3426b3820875899dfd45a2b9da01c302502dc3ebcd5c4 ]
[ -e "$SAVE/system__etc__init__init.rilcommon.rc" ] || cp "/system_root/system/etc/init/init.rilcommon.rc" "$SAVE/system__etc__init__init.rilcommon.rc"
[ "$(sha "$SAVE/system__etc__init__init.rilcommon.rc")" = b6e0aa7effd1102050fe641c13890c75332450d32542b146de018383a0098426 ]
[ -e "$SAVE/vendor__etc__vintf__manifest.xml" ] || cp "/vendor/etc/vintf/manifest.xml" "$SAVE/vendor__etc__vintf__manifest.xml"
[ "$(sha "$SAVE/vendor__etc__vintf__manifest.xml")" = 401a693508e7acffbf2138a4bea72ae41fc77b0dc4c3685a91dc49d64f90881a ]
[ -e "$SAVE/vendor__etc__vintf__manifest__bluetooth_audio.xml" ] || cp "/vendor/etc/vintf/manifest/bluetooth_audio.xml" "$SAVE/vendor__etc__vintf__manifest__bluetooth_audio.xml"
[ "$(sha "$SAVE/vendor__etc__vintf__manifest__bluetooth_audio.xml")" = 2be555f9e8ad4a18202765185ed9d93b3aae14940bc6493bd36713a811a48256 ]
[ -e "$SAVE/vendor__etc__vintf__manifest__face-default-sec.xml" ] || cp "/vendor/etc/vintf/manifest/face-default-sec.xml" "$SAVE/vendor__etc__vintf__manifest__face-default-sec.xml"
[ "$(sha "$SAVE/vendor__etc__vintf__manifest__face-default-sec.xml")" = ad3330f3a98692b57bc6c1a97b848d11474bbeffa1b9f08191144828c2f43749 ]
[ -e "$SAVE/vendor__etc__vintf__manifest__vendor.samsung.hardware.radio.exclude.slsi.xml" ] || cp "/vendor/etc/vintf/manifest/vendor.samsung.hardware.radio.exclude.slsi.xml" "$SAVE/vendor__etc__vintf__manifest__vendor.samsung.hardware.radio.exclude.slsi.xml"
[ "$(sha "$SAVE/vendor__etc__vintf__manifest__vendor.samsung.hardware.radio.exclude.slsi.xml")" = 9170f74f18a2f2fba6718711c521718681cfaf826c6b3d4fcb7b46c008f02731 ]
[ -e "$SAVE/vendor__etc__vintf__manifest__vendor.samsung.hardware.radio_manifest_2_31.xml" ] || cp "/vendor/etc/vintf/manifest/vendor.samsung.hardware.radio_manifest_2_31.xml" "$SAVE/vendor__etc__vintf__manifest__vendor.samsung.hardware.radio_manifest_2_31.xml"
[ "$(sha "$SAVE/vendor__etc__vintf__manifest__vendor.samsung.hardware.radio_manifest_2_31.xml")" = f7d0dfced1b52feb24202d9d8ce1e179dfd67f4c57d42081f57171da03922f2f ]
[ -e "$SAVE/vendor__etc__vintf__manifest__vendor.samsung.hardware.sehradio_manifest_2_31.xml" ] || cp "/vendor/etc/vintf/manifest/vendor.samsung.hardware.sehradio_manifest_2_31.xml" "$SAVE/vendor__etc__vintf__manifest__vendor.samsung.hardware.sehradio_manifest_2_31.xml"
[ "$(sha "$SAVE/vendor__etc__vintf__manifest__vendor.samsung.hardware.sehradio_manifest_2_31.xml")" = ad87982c72367cea3f368a023db52ef9a0b7da512d2b9689db8e3ccd89987afe ]
[ -e "$SAVE/system__etc__vintf__compatibility_matrix.202404.xml" ] || cp "/system_root/system/etc/vintf/compatibility_matrix.202404.xml" "$SAVE/system__etc__vintf__compatibility_matrix.202404.xml"
[ "$(sha "$SAVE/system__etc__vintf__compatibility_matrix.202404.xml")" = 5001dbc32df6a9f82e094445d25d1b026d075dec00bf7dfe4172265233e79de4 ]
[ -e "$SAVE/system__etc__vintf__compatibility_matrix.202504.xml" ] || cp "/system_root/system/etc/vintf/compatibility_matrix.202504.xml" "$SAVE/system__etc__vintf__compatibility_matrix.202504.xml"
[ "$(sha "$SAVE/system__etc__vintf__compatibility_matrix.202504.xml")" = 53ee125f81c3bb4eca9e054a5706351960adc194b82d94896164a4ab85c24cf5 ]
[ -e "$SAVE/system__etc__vintf__compatibility_matrix.6.xml" ] || cp "/system_root/system/etc/vintf/compatibility_matrix.6.xml" "$SAVE/system__etc__vintf__compatibility_matrix.6.xml"
[ "$(sha "$SAVE/system__etc__vintf__compatibility_matrix.6.xml")" = b016b01cee0048a1a8a0c75f1e648bb18d71d7b57fc5539f7253add9ddedf81b ]
[ -e "$SAVE/system__etc__vintf__compatibility_matrix.7.xml" ] || cp "/system_root/system/etc/vintf/compatibility_matrix.7.xml" "$SAVE/system__etc__vintf__compatibility_matrix.7.xml"
[ "$(sha "$SAVE/system__etc__vintf__compatibility_matrix.7.xml")" = 557a83c90b9f17e43be230ae4e47b06de1db289b2c8106d8902b60f2ad856fc9 ]
[ -e "$SAVE/system__etc__vintf__compatibility_matrix.8.xml" ] || cp "/system_root/system/etc/vintf/compatibility_matrix.8.xml" "$SAVE/system__etc__vintf__compatibility_matrix.8.xml"
[ "$(sha "$SAVE/system__etc__vintf__compatibility_matrix.8.xml")" = 4b2ce2cdf78d906707c75572a9350dfa35d0da87b4bc9abd03b4bf24f7df99a2 ]
[ -e "$SAVE/system__etc__vintf__compatibility_matrix.device.xml" ] || cp "/system_root/system/etc/vintf/compatibility_matrix.device.xml" "$SAVE/system__etc__vintf__compatibility_matrix.device.xml"
[ "$(sha "$SAVE/system__etc__vintf__compatibility_matrix.device.xml")" = 5680643c2400caa4ff8fdd9a52cd593eb29c1ff277c3a926bdf6e84761e413e6 ]
[ -e "$SAVE/system__build.prop" ] || cp "/system_root/system/build.prop" "$SAVE/system__build.prop"
[ "$(sha "$SAVE/system__build.prop")" = e95569e59f509c0f1a3c1069e8ba773007a206f9506aebaf2a2f9faecb887018 ]
[ -e "$SAVE/system__etc__init__portkit-boot-logcat.rc" ] || cp "/system_root/system/etc/init/portkit-boot-logcat.rc" "$SAVE/system__etc__init__portkit-boot-logcat.rc"
[ "$(sha "$SAVE/system__etc__init__portkit-boot-logcat.rc")" = efd50ccbf54c5a14ddd4c95808a9ef4d9d72df35ad0e6c3494cfa540851ce855 ]
[ -e "$SAVE/system__etc__init__portkit-early-logcat.rc" ] || cp "/system_root/system/etc/init/portkit-early-logcat.rc" "$SAVE/system__etc__init__portkit-early-logcat.rc"
[ "$(sha "$SAVE/system__etc__init__portkit-early-logcat.rc")" = f62472e2988b62e713300b3360de57dc87793b67cdcfc098562cb48b22ef11c8 ]
[ -e "$SAVE/system__etc__init__portkit-keystore-probe.rc" ] || cp "/system_root/system/etc/init/portkit-keystore-probe.rc" "$SAVE/system__etc__init__portkit-keystore-probe.rc"
[ "$(sha "$SAVE/system__etc__init__portkit-keystore-probe.rc")" = 84c11b7f2dffe787e0b4bccacef025b53c1f03012c35da850577fe9de1b53749 ]
[ -e "$SAVE/system__etc__init__portkit-usb-snapshot.rc" ] || cp "/system_root/system/etc/init/portkit-usb-snapshot.rc" "$SAVE/system__etc__init__portkit-usb-snapshot.rc"
[ "$(sha "$SAVE/system__etc__init__portkit-usb-snapshot.rc")" = f4990cc900521aecef935784162b14d5bf33d9f44adb2e747b36ebec1d54babf ]
[ -e "$SAVE/vendor__etc__init__emservice.rc" ] || cp "/vendor/etc/init/emservice.rc" "$SAVE/vendor__etc__init__emservice.rc"
[ "$(sha "$SAVE/vendor__etc__init__emservice.rc")" = 82f3f984bb5db1ed1d33ffd294e41dd906bb1909f1647d9434197917b7f55224 ]
[ -e "$SAVE/vendor__etc__init__init.vendor.rilcommon.rc" ] || cp "/vendor/etc/init/init.vendor.rilcommon.rc" "$SAVE/vendor__etc__init__init.vendor.rilcommon.rc"
[ "$(sha "$SAVE/vendor__etc__init__init.vendor.rilcommon.rc")" = 43c614b37526e95b69e1a584c6aabb526aa123151cdd3edadda4196fd0eab1f2 ]
[ -e "/data/local/tmp/portkit-systemui-face/SystemUI-before.apk" ] || cp "/system_root/system/system_ext/priv-app/SystemUI/SystemUI.apk" "/data/local/tmp/portkit-systemui-face/SystemUI-before.apk"
[ "$(sha "/data/local/tmp/portkit-systemui-face/SystemUI-before.apk")" = 8f0edf82dde2a8c607617d477ee392c14bc51e00cd77ed0128774f5b0b0e7fe0 ]
[ -e "$SAVE/product__etc__build.prop" ] || cp "/system_root/product/etc/build.prop" "$SAVE/product__etc__build.prop"
[ "$(sha "$SAVE/product__etc__build.prop")" = 7601f16cd0a8fd1989efb1d1969a804cdd688570869ae418acfac1768a3c4984 ]
[ -e "$SAVE/system__system_ext__etc__build.prop" ] || cp "/system_root/system/system_ext/etc/build.prop" "$SAVE/system__system_ext__etc__build.prop"
[ "$(sha "$SAVE/system__system_ext__etc__build.prop")" = d69bdb77858c94e1f279dc3d0af8b1ee42ef9a19f40230ab302ab90c304aa16f ]
[ -e "$SAVE/system__etc__floating_feature.xml" ] || cp "/system_root/system/etc/floating_feature.xml" "$SAVE/system__etc__floating_feature.xml"
[ "$(sha "$SAVE/system__etc__floating_feature.xml")" = e86a89afc6dad130f45705b1a70c83d5e03194f56ad4196700b08041985985f1 ]
[ -e "/data/local/tmp/portkit-phonefarm-code-before/services-before.jar" ] || cp "/system_root/system/framework/services.jar" "/data/local/tmp/portkit-phonefarm-code-before/services-before.jar"
[ "$(sha "/data/local/tmp/portkit-phonefarm-code-before/services-before.jar")" = 76ab39d967a4952314a37dcea8339efb1d1c9fda06977e8eb3f7156f04caac68 ]
[ -e "/cache/portkit-km3-before/keymaster4.rc" ] || cp "/vendor/etc/init/android.hardware.keymaster@4.0-service.rc" "/cache/portkit-km3-before/keymaster4.rc"
[ "$(sha "/cache/portkit-km3-before/keymaster4.rc")" = 19e08c038d8fe2ad46f55429c6ee8022c8fc0d5c6f27ec5b672e18b797289e4a ]
[ -e "$SAVE/vendor__etc__hyper__config_vendor.json" ] || cp "/vendor/etc/hyper/config_vendor.json" "$SAVE/vendor__etc__hyper__config_vendor.json"
[ "$(sha "$SAVE/vendor__etc__hyper__config_vendor.json")" = 4109ea529102dab0969b0949bbe45fd19ffe9ca4f113da1736cbdda14dae5799 ]
[ -e "/cache/portkit-panel-label-before/vendor-before.cil" ] || cp "/vendor/etc/selinux/vendor_sepolicy.cil" "/cache/portkit-panel-label-before/vendor-before.cil"
[ "$(sha "/cache/portkit-panel-label-before/vendor-before.cil")" = e88193da6b16dc55a4a2e4e10d2cfb61ba42a27686a53018891b3ac7bddec94a ]
[ -e "/cache/portkit-panel-label-before/policy-before.bin" ] || cp "/vendor/etc/selinux/precompiled_sepolicy" "/cache/portkit-panel-label-before/policy-before.bin"
[ "$(sha "/cache/portkit-panel-label-before/policy-before.bin")" = 4062a455dc27d49aba1b86010ee9c625a95a777bdb4f5ea50bf04d654e0f1829 ]
success=0
finish() {
 result=$?
 trap - EXIT
 set +e
 if [ "$success" != 1 ]; then restore || result=1; fi
 sync
 mount -o remount,ro /system_root || result=1
 mount -o remount,ro /vendor || result=1
 exit "$result"
}
mount -o remount,rw /system_root
mount -o remount,rw /vendor
trap finish EXIT
put "$SRC/vendor__etc__init__android.hardware.bluetooth@1.0-service.rc" "/vendor/etc/init/android.hardware.bluetooth@1.0-service.rc" u:object_r:vendor_configs_file:s0 0:0
[ "$(sha "/vendor/etc/init/android.hardware.bluetooth@1.0-service.rc")" = 53e7dbcaabe8d5a4455a4dfc67755b3ba99a092f2486392999cfbc259c708f06 ]
put "$SRC/vendor__etc__init__face-default-sec.rc" "/vendor/etc/init/face-default-sec.rc" u:object_r:vendor_configs_file:s0 0:0
[ "$(sha "/vendor/etc/init/face-default-sec.rc")" = 53e7dbcaabe8d5a4455a4dfc67755b3ba99a092f2486392999cfbc259c708f06 ]
put "$SRC/vendor__etc__init__init.baseband.rc" "/vendor/etc/init/init.baseband.rc" u:object_r:vendor_configs_file:s0 0:0
[ "$(sha "/vendor/etc/init/init.baseband.rc")" = e5cb4cf81874e5cdf8cd99c62acb3a5ac62f6e0ae8619745794c5475c4f0b8e8 ]
put "$SRC/vendor__etc__init__vendor.samsung.hardware.biometrics.face@2.0-service.rc" "/vendor/etc/init/vendor.samsung.hardware.biometrics.face@2.0-service.rc" u:object_r:vendor_configs_file:s0 0:0
[ "$(sha "/vendor/etc/init/vendor.samsung.hardware.biometrics.face@2.0-service.rc")" = 53e7dbcaabe8d5a4455a4dfc67755b3ba99a092f2486392999cfbc259c708f06 ]
put "$SRC/vendor__etc__init__vendor.samsung.rilchip.slsi.rc" "/vendor/etc/init/vendor.samsung.rilchip.slsi.rc" u:object_r:vendor_configs_file:s0 0:0
[ "$(sha "/vendor/etc/init/vendor.samsung.rilchip.slsi.rc")" = 0dc6d1dac2407bf32b190052aa75ad605b9fecfc565d6a9b06953dcccb2ef9f9 ]
put "$SRC/vendor__etc__init__vendor.sem.rilchip.rc" "/vendor/etc/init/vendor.sem.rilchip.rc" u:object_r:vendor_configs_file:s0 0:0
[ "$(sha "/vendor/etc/init/vendor.sem.rilchip.rc")" = 0dc6d1dac2407bf32b190052aa75ad605b9fecfc565d6a9b06953dcccb2ef9f9 ]
put "$SRC/system__etc__init__imsd.rc" "/system_root/system/etc/init/imsd.rc" u:object_r:system_file:s0 0:0
[ "$(sha "/system_root/system/etc/init/imsd.rc")" = 53e7dbcaabe8d5a4455a4dfc67755b3ba99a092f2486392999cfbc259c708f06 ]
put "$SRC/system__etc__init__init.rilchip.slsi.rc" "/system_root/system/etc/init/init.rilchip.slsi.rc" u:object_r:system_file:s0 0:0
[ "$(sha "/system_root/system/etc/init/init.rilchip.slsi.rc")" = d8b5dbdbe0924cfbb365d519da62d451999a71658bbf84f824ed5e9ab4470514 ]
put "$SRC/system__etc__init__init.rilcommon.rc" "/system_root/system/etc/init/init.rilcommon.rc" u:object_r:system_file:s0 0:0
[ "$(sha "/system_root/system/etc/init/init.rilcommon.rc")" = c5173ac114b213082d024b31ed338e0873c3056d5ae7e5b18e75665ca4a1499d ]
put "$SRC/vendor__etc__vintf__manifest.xml" "/vendor/etc/vintf/manifest.xml" u:object_r:vendor_configs_file:s0 0:0
[ "$(sha "/vendor/etc/vintf/manifest.xml")" = 55a27df0aec07e4948dea22226b9f02dbd7f3defbec1911d1907c8cbde65ffb5 ]
put "$SRC/vendor__etc__vintf__manifest__bluetooth_audio.xml" "/vendor/etc/vintf/manifest/bluetooth_audio.xml" u:object_r:vendor_configs_file:s0 0:0
[ "$(sha "/vendor/etc/vintf/manifest/bluetooth_audio.xml")" = feba38d5133b9108416fa4f2d3258b340fc4c58c5533f6da3177fe7077ecefd0 ]
put "$SRC/vendor__etc__vintf__manifest__face-default-sec.xml" "/vendor/etc/vintf/manifest/face-default-sec.xml" u:object_r:vendor_configs_file:s0 0:0
[ "$(sha "/vendor/etc/vintf/manifest/face-default-sec.xml")" = feba38d5133b9108416fa4f2d3258b340fc4c58c5533f6da3177fe7077ecefd0 ]
put "$SRC/vendor__etc__vintf__manifest__vendor.samsung.hardware.radio.exclude.slsi.xml" "/vendor/etc/vintf/manifest/vendor.samsung.hardware.radio.exclude.slsi.xml" u:object_r:vendor_configs_file:s0 0:0
[ "$(sha "/vendor/etc/vintf/manifest/vendor.samsung.hardware.radio.exclude.slsi.xml")" = feba38d5133b9108416fa4f2d3258b340fc4c58c5533f6da3177fe7077ecefd0 ]
put "$SRC/vendor__etc__vintf__manifest__vendor.samsung.hardware.radio_manifest_2_31.xml" "/vendor/etc/vintf/manifest/vendor.samsung.hardware.radio_manifest_2_31.xml" u:object_r:vendor_configs_file:s0 0:0
[ "$(sha "/vendor/etc/vintf/manifest/vendor.samsung.hardware.radio_manifest_2_31.xml")" = feba38d5133b9108416fa4f2d3258b340fc4c58c5533f6da3177fe7077ecefd0 ]
put "$SRC/vendor__etc__vintf__manifest__vendor.samsung.hardware.sehradio_manifest_2_31.xml" "/vendor/etc/vintf/manifest/vendor.samsung.hardware.sehradio_manifest_2_31.xml" u:object_r:vendor_configs_file:s0 0:0
[ "$(sha "/vendor/etc/vintf/manifest/vendor.samsung.hardware.sehradio_manifest_2_31.xml")" = feba38d5133b9108416fa4f2d3258b340fc4c58c5533f6da3177fe7077ecefd0 ]
put "$SRC/system__etc__vintf__compatibility_matrix.202404.xml" "/system_root/system/etc/vintf/compatibility_matrix.202404.xml" u:object_r:system_file:s0 0:0
[ "$(sha "/system_root/system/etc/vintf/compatibility_matrix.202404.xml")" = 2f94f6e2a84eee556afd4aa00207902568df74abed9408199c356431228f880c ]
put "$SRC/system__etc__vintf__compatibility_matrix.202504.xml" "/system_root/system/etc/vintf/compatibility_matrix.202504.xml" u:object_r:system_file:s0 0:0
[ "$(sha "/system_root/system/etc/vintf/compatibility_matrix.202504.xml")" = dfee589a6bbfe720e58dc4ece62fb48bdc2410b532b74628009ea1baa587cdff ]
put "$SRC/system__etc__vintf__compatibility_matrix.6.xml" "/system_root/system/etc/vintf/compatibility_matrix.6.xml" u:object_r:system_file:s0 0:0
[ "$(sha "/system_root/system/etc/vintf/compatibility_matrix.6.xml")" = 81ea319ecbdb5866e03573f27534a119245cf5319aba6d474b1e482251541520 ]
put "$SRC/system__etc__vintf__compatibility_matrix.7.xml" "/system_root/system/etc/vintf/compatibility_matrix.7.xml" u:object_r:system_file:s0 0:0
[ "$(sha "/system_root/system/etc/vintf/compatibility_matrix.7.xml")" = 01b49d765a1430582c0a74eacb3eb26ff3ed34656d4e543aae7680a9617d0265 ]
put "$SRC/system__etc__vintf__compatibility_matrix.8.xml" "/system_root/system/etc/vintf/compatibility_matrix.8.xml" u:object_r:system_file:s0 0:0
[ "$(sha "/system_root/system/etc/vintf/compatibility_matrix.8.xml")" = def7f3ebbbccb457e746aab1fb6364f5ba4cdbe193375a5b8dff746082c66fe3 ]
put "$SRC/system__etc__vintf__compatibility_matrix.device.xml" "/system_root/system/etc/vintf/compatibility_matrix.device.xml" u:object_r:system_file:s0 0:0
[ "$(sha "/system_root/system/etc/vintf/compatibility_matrix.device.xml")" = 6614fa641b6a16cc84228f99ed1ffb2884af38615cf234ea24d25dc98d5aed3b ]
put "$SRC/system__build.prop" "/system_root/system/build.prop" u:object_r:system_file:s0 0:0
[ "$(sha "/system_root/system/build.prop")" = 37c79f294600b89720c807eb4a49f26267dc2fecaa51c6605155763aa8d8f556 ]
put "$SRC/system__etc__init__portkit-boot-logcat.rc" "/system_root/system/etc/init/portkit-boot-logcat.rc" u:object_r:system_file:s0 0:0
[ "$(sha "/system_root/system/etc/init/portkit-boot-logcat.rc")" = 45383c330bc43232b35f8a18658e40595fd1bd6082968ebbab8db7fbf1b50d5d ]
put "$SRC/system__etc__init__portkit-early-logcat.rc" "/system_root/system/etc/init/portkit-early-logcat.rc" u:object_r:system_file:s0 0:0
[ "$(sha "/system_root/system/etc/init/portkit-early-logcat.rc")" = 51f54c1f54385e390bd3622a8b6090eed000df78fdf7ad0876a387d0a8c5bd44 ]
put "$SRC/system__etc__init__portkit-keystore-probe.rc" "/system_root/system/etc/init/portkit-keystore-probe.rc" u:object_r:system_file:s0 0:0
[ "$(sha "/system_root/system/etc/init/portkit-keystore-probe.rc")" = 580cadab7f6433c8bb602b1e71bac90477660b710098067f17c9aa7243ff2825 ]
put "$SRC/system__etc__init__portkit-usb-snapshot.rc" "/system_root/system/etc/init/portkit-usb-snapshot.rc" u:object_r:system_file:s0 0:0
[ "$(sha "/system_root/system/etc/init/portkit-usb-snapshot.rc")" = fd107f7c7eb046e9d5f234a692d66c913ab10a282700a46027060e614ee34a7a ]
put "$SRC/system__etc__permissions__portkit-phonefarm-unsupported.xml" "/system_root/system/etc/permissions/portkit-phonefarm-unsupported.xml" u:object_r:system_file:s0 0:0
[ "$(sha "/system_root/system/etc/permissions/portkit-phonefarm-unsupported.xml")" = aca3acc6d95c6a9661c8924b72a2112039b89a17078bafdf8832504723f1ea2e ]
put "$SRC/system__etc__portkit__phonefarm-consumers.sh" "/system_root/system/etc/portkit/phonefarm-consumers.sh" u:object_r:system_file:s0 0:0
[ "$(sha "/system_root/system/etc/portkit/phonefarm-consumers.sh")" = 51b37454d47a4dc2a991d281bd5f5eede649f2e8bfb38991cf41914e3d84c947 ]
put "$SRC/system__etc__init__portkit-phonefarm-consumers.rc" "/system_root/system/etc/init/portkit-phonefarm-consumers.rc" u:object_r:system_file:s0 0:0
[ "$(sha "/system_root/system/etc/init/portkit-phonefarm-consumers.rc")" = 3a0de6e3863174f88058ee673cfe1a9e7cfb13f1b053ac365b866f9e94ffa235 ]
put "$SRC/product__overlay__PhonefarmFrameworkOverlay.apk" "/system_root/product/overlay/PhonefarmFrameworkOverlay.apk" u:object_r:system_file:s0 0:0
[ "$(sha "/system_root/product/overlay/PhonefarmFrameworkOverlay.apk")" = af99c087ed40d91cd4518d40c6a8583f3f022b933aa9533b17a17deaebd3bead ]
put "$SRC/vendor__etc__init__emservice.rc" "/vendor/etc/init/emservice.rc" u:object_r:vendor_configs_file:s0 0:0
[ "$(sha "/vendor/etc/init/emservice.rc")" = d15a6e6cbf88ab782f641586311aafc890851da6dcc43892fe5b4d1d4f67cfa7 ]
put "$SRC/vendor__etc__init__init.vendor.rilcommon.rc" "/vendor/etc/init/init.vendor.rilcommon.rc" u:object_r:vendor_configs_file:s0 0:0
[ "$(sha "/vendor/etc/init/init.vendor.rilcommon.rc")" = d15a6e6cbf88ab782f641586311aafc890851da6dcc43892fe5b4d1d4f67cfa7 ]
put "$SRC/system__system_ext__priv-app__SystemUI__SystemUI.apk" "/system_root/system/system_ext/priv-app/SystemUI/SystemUI.apk" u:object_r:system_file:s0 0:0
[ "$(sha "/system_root/system/system_ext/priv-app/SystemUI/SystemUI.apk")" = bf3a703a80136bdf3726089c3e65043f503e5f7cd68fe15d9b93b5df75e78743 ]
put "$SRC/product__etc__build.prop" "/system_root/product/etc/build.prop" u:object_r:system_file:s0 0:0
[ "$(sha "/system_root/product/etc/build.prop")" = ec1fd14fef22ca33ea3d899e09b0bffcd882d8e3366e778a0581d7349bb4da1e ]
put "$SRC/system__system_ext__etc__build.prop" "/system_root/system/system_ext/etc/build.prop" u:object_r:system_file:s0 0:0
[ "$(sha "/system_root/system/system_ext/etc/build.prop")" = 8878d8d5a8f8182fd5b9a0d5e0c7d84f5dc03ebb4553c00255f9cdf04ff9d06b ]
put "$SRC/system__etc__floating_feature.xml" "/system_root/system/etc/floating_feature.xml" u:object_r:system_file:s0 0:0
[ "$(sha "/system_root/system/etc/floating_feature.xml")" = 0ed9a71cfdd50bd527fc4cac2d7fc70d78c2b943fd17e6a906b865ec6ef3057c ]
put "$SRC/system__framework__services.jar" "/system_root/system/framework/services.jar" u:object_r:system_file:s0 0:0
[ "$(sha "/system_root/system/framework/services.jar")" = dc4ae1a9fad2952502d864a4b34b162e62b8404c87bf9b04de91a97c8f6c3d4f ]
put "$SRC/vendor__etc__init__android.hardware.keymaster@4.0-service.rc" "/vendor/etc/init/android.hardware.keymaster@4.0-service.rc" u:object_r:vendor_configs_file:s0 0:0
[ "$(sha "/vendor/etc/init/android.hardware.keymaster@4.0-service.rc")" = bcc2819ff403709d6319ddbb9f65f54849a855a6871b4dc9c5de7f02e6d8b963 ]
put "$SRC/vendor__etc__hyper__config_vendor.json" "/vendor/etc/hyper/config_vendor.json" u:object_r:vendor_configs_file:s0 0:0
[ "$(sha "/vendor/etc/hyper/config_vendor.json")" = 18e2f404cc0de9e11a1c5ac0862dc199a56ee434d241ef9d3193f56432f65a6b ]
put "$SRC/vendor__etc__selinux__vendor_sepolicy.cil" "/vendor/etc/selinux/vendor_sepolicy.cil" u:object_r:vendor_configs_file:s0 0:0
[ "$(sha "/vendor/etc/selinux/vendor_sepolicy.cil")" = df212c39802599382cc5e611aa3b76fc0c700e68b59a7b8be2b060b50f6aec9f ]
put "$SRC/vendor__etc__selinux__precompiled_sepolicy" "/vendor/etc/selinux/precompiled_sepolicy" u:object_r:vendor_file:s0 0:2000
[ "$(sha "/vendor/etc/selinux/precompiled_sepolicy")" = ce3e744985f5b89d00e1ae3e98c82600c5515a1704ccc83f7f95d91fe47c1472 ]
success=1
echo PHONEFARM_CLEANUP_INSTALLED
