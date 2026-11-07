SKIPUNZIP=1
[ "$TARGET_CODENAME" = star2lte ] || return 0
[ "${PORTKIT_TRUST_PROFILE:-false}" = true ] || return 0
type _EXYNOS9810_FINAL_SET_METADATA >/dev/null 2>&1 || return 1
type _EXYNOS9810_SET_METADATA_SAFE >/dev/null 2>&1 || return 1
[ "$(sha256sum "$MODPATH/payload/vendor__etc__init__android.hardware.bluetooth@1.0-service.rc" | cut -d ' ' -f 1)" = 53e7dbcaabe8d5a4455a4dfc67755b3ba99a092f2486392999cfbc259c708f06 ] || return 1
if [ -e "$WORK_DIR/vendor/etc/init/android.hardware.bluetooth@1.0-service.rc" ]; then
 case "$(sha256sum "$WORK_DIR/vendor/etc/init/android.hardware.bluetooth@1.0-service.rc" | cut -d ' ' -f 1)" in d34d53b9ac36d0116a1c0d28df6d87e26056bb448a0e80a497b49b1f3f1afe2b|53e7dbcaabe8d5a4455a4dfc67755b3ba99a092f2486392999cfbc259c708f06) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/vendor__etc__init__face-default-sec.rc" | cut -d ' ' -f 1)" = 53e7dbcaabe8d5a4455a4dfc67755b3ba99a092f2486392999cfbc259c708f06 ] || return 1
if [ -e "$WORK_DIR/vendor/etc/init/face-default-sec.rc" ]; then
 case "$(sha256sum "$WORK_DIR/vendor/etc/init/face-default-sec.rc" | cut -d ' ' -f 1)" in f63255ac851be96a02d843bc68ba7e228c658870dac322731e45f9541ecd091a|53e7dbcaabe8d5a4455a4dfc67755b3ba99a092f2486392999cfbc259c708f06) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/vendor__etc__init__init.baseband.rc" | cut -d ' ' -f 1)" = e5cb4cf81874e5cdf8cd99c62acb3a5ac62f6e0ae8619745794c5475c4f0b8e8 ] || return 1
if [ -e "$WORK_DIR/vendor/etc/init/init.baseband.rc" ]; then
 case "$(sha256sum "$WORK_DIR/vendor/etc/init/init.baseband.rc" | cut -d ' ' -f 1)" in 81e96843fca545909bd867f304fc98a4edabfc9c6f4c58126adcb7ce24a34622|e5cb4cf81874e5cdf8cd99c62acb3a5ac62f6e0ae8619745794c5475c4f0b8e8) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/vendor__etc__init__vendor.samsung.hardware.biometrics.face@2.0-service.rc" | cut -d ' ' -f 1)" = 53e7dbcaabe8d5a4455a4dfc67755b3ba99a092f2486392999cfbc259c708f06 ] || return 1
if [ -e "$WORK_DIR/vendor/etc/init/vendor.samsung.hardware.biometrics.face@2.0-service.rc" ]; then
 case "$(sha256sum "$WORK_DIR/vendor/etc/init/vendor.samsung.hardware.biometrics.face@2.0-service.rc" | cut -d ' ' -f 1)" in 6bb4bfe7682434019367951301a851e2ec331037484d5313a09c81289b26b247|53e7dbcaabe8d5a4455a4dfc67755b3ba99a092f2486392999cfbc259c708f06) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/vendor__etc__init__vendor.samsung.rilchip.slsi.rc" | cut -d ' ' -f 1)" = 0dc6d1dac2407bf32b190052aa75ad605b9fecfc565d6a9b06953dcccb2ef9f9 ] || return 1
if [ -e "$WORK_DIR/vendor/etc/init/vendor.samsung.rilchip.slsi.rc" ]; then
 case "$(sha256sum "$WORK_DIR/vendor/etc/init/vendor.samsung.rilchip.slsi.rc" | cut -d ' ' -f 1)" in f3e6eb2e5330a3ba5e1a650ca6fc39b0b9ba25b9843743b7da8f15632a83380f|0dc6d1dac2407bf32b190052aa75ad605b9fecfc565d6a9b06953dcccb2ef9f9) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/vendor__etc__init__vendor.sem.rilchip.rc" | cut -d ' ' -f 1)" = 0dc6d1dac2407bf32b190052aa75ad605b9fecfc565d6a9b06953dcccb2ef9f9 ] || return 1
if [ -e "$WORK_DIR/vendor/etc/init/vendor.sem.rilchip.rc" ]; then
 case "$(sha256sum "$WORK_DIR/vendor/etc/init/vendor.sem.rilchip.rc" | cut -d ' ' -f 1)" in f3e6eb2e5330a3ba5e1a650ca6fc39b0b9ba25b9843743b7da8f15632a83380f|0dc6d1dac2407bf32b190052aa75ad605b9fecfc565d6a9b06953dcccb2ef9f9) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/system__etc__init__imsd.rc" | cut -d ' ' -f 1)" = 53e7dbcaabe8d5a4455a4dfc67755b3ba99a092f2486392999cfbc259c708f06 ] || return 1
if [ -e "$WORK_DIR/system/system/etc/init/imsd.rc" ]; then
 case "$(sha256sum "$WORK_DIR/system/system/etc/init/imsd.rc" | cut -d ' ' -f 1)" in 08ff51470ca1edc4c3643bea1de5f4c536041d8454f193a2910670eb545ed96c|53e7dbcaabe8d5a4455a4dfc67755b3ba99a092f2486392999cfbc259c708f06) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/system__etc__init__init.rilchip.slsi.rc" | cut -d ' ' -f 1)" = d8b5dbdbe0924cfbb365d519da62d451999a71658bbf84f824ed5e9ab4470514 ] || return 1
if [ -e "$WORK_DIR/system/system/etc/init/init.rilchip.slsi.rc" ]; then
 case "$(sha256sum "$WORK_DIR/system/system/etc/init/init.rilchip.slsi.rc" | cut -d ' ' -f 1)" in e6d37d87b540b992def3426b3820875899dfd45a2b9da01c302502dc3ebcd5c4|d8b5dbdbe0924cfbb365d519da62d451999a71658bbf84f824ed5e9ab4470514) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/system__etc__init__init.rilcommon.rc" | cut -d ' ' -f 1)" = c5173ac114b213082d024b31ed338e0873c3056d5ae7e5b18e75665ca4a1499d ] || return 1
if [ -e "$WORK_DIR/system/system/etc/init/init.rilcommon.rc" ]; then
 case "$(sha256sum "$WORK_DIR/system/system/etc/init/init.rilcommon.rc" | cut -d ' ' -f 1)" in b6e0aa7effd1102050fe641c13890c75332450d32542b146de018383a0098426|c5173ac114b213082d024b31ed338e0873c3056d5ae7e5b18e75665ca4a1499d) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/vendor__etc__vintf__manifest.xml" | cut -d ' ' -f 1)" = 55a27df0aec07e4948dea22226b9f02dbd7f3defbec1911d1907c8cbde65ffb5 ] || return 1
if [ -e "$WORK_DIR/vendor/etc/vintf/manifest.xml" ]; then
 case "$(sha256sum "$WORK_DIR/vendor/etc/vintf/manifest.xml" | cut -d ' ' -f 1)" in 401a693508e7acffbf2138a4bea72ae41fc77b0dc4c3685a91dc49d64f90881a|55a27df0aec07e4948dea22226b9f02dbd7f3defbec1911d1907c8cbde65ffb5|0b9eda4841e15fab4c52a19c23e50e443167ba1a4fa5c839239f71333d57a7a4) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/vendor__etc__vintf__manifest__bluetooth_audio.xml" | cut -d ' ' -f 1)" = feba38d5133b9108416fa4f2d3258b340fc4c58c5533f6da3177fe7077ecefd0 ] || return 1
if [ -e "$WORK_DIR/vendor/etc/vintf/manifest/bluetooth_audio.xml" ]; then
 case "$(sha256sum "$WORK_DIR/vendor/etc/vintf/manifest/bluetooth_audio.xml" | cut -d ' ' -f 1)" in 2be555f9e8ad4a18202765185ed9d93b3aae14940bc6493bd36713a811a48256|feba38d5133b9108416fa4f2d3258b340fc4c58c5533f6da3177fe7077ecefd0) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/vendor__etc__vintf__manifest__face-default-sec.xml" | cut -d ' ' -f 1)" = feba38d5133b9108416fa4f2d3258b340fc4c58c5533f6da3177fe7077ecefd0 ] || return 1
if [ -e "$WORK_DIR/vendor/etc/vintf/manifest/face-default-sec.xml" ]; then
 case "$(sha256sum "$WORK_DIR/vendor/etc/vintf/manifest/face-default-sec.xml" | cut -d ' ' -f 1)" in ad3330f3a98692b57bc6c1a97b848d11474bbeffa1b9f08191144828c2f43749|feba38d5133b9108416fa4f2d3258b340fc4c58c5533f6da3177fe7077ecefd0) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/vendor__etc__vintf__manifest__vendor.samsung.hardware.radio.exclude.slsi.xml" | cut -d ' ' -f 1)" = feba38d5133b9108416fa4f2d3258b340fc4c58c5533f6da3177fe7077ecefd0 ] || return 1
if [ -e "$WORK_DIR/vendor/etc/vintf/manifest/vendor.samsung.hardware.radio.exclude.slsi.xml" ]; then
 case "$(sha256sum "$WORK_DIR/vendor/etc/vintf/manifest/vendor.samsung.hardware.radio.exclude.slsi.xml" | cut -d ' ' -f 1)" in 9170f74f18a2f2fba6718711c521718681cfaf826c6b3d4fcb7b46c008f02731|feba38d5133b9108416fa4f2d3258b340fc4c58c5533f6da3177fe7077ecefd0) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/vendor__etc__vintf__manifest__vendor.samsung.hardware.radio_manifest_2_31.xml" | cut -d ' ' -f 1)" = feba38d5133b9108416fa4f2d3258b340fc4c58c5533f6da3177fe7077ecefd0 ] || return 1
if [ -e "$WORK_DIR/vendor/etc/vintf/manifest/vendor.samsung.hardware.radio_manifest_2_31.xml" ]; then
 case "$(sha256sum "$WORK_DIR/vendor/etc/vintf/manifest/vendor.samsung.hardware.radio_manifest_2_31.xml" | cut -d ' ' -f 1)" in f7d0dfced1b52feb24202d9d8ce1e179dfd67f4c57d42081f57171da03922f2f|feba38d5133b9108416fa4f2d3258b340fc4c58c5533f6da3177fe7077ecefd0) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/vendor__etc__vintf__manifest__vendor.samsung.hardware.sehradio_manifest_2_31.xml" | cut -d ' ' -f 1)" = feba38d5133b9108416fa4f2d3258b340fc4c58c5533f6da3177fe7077ecefd0 ] || return 1
if [ -e "$WORK_DIR/vendor/etc/vintf/manifest/vendor.samsung.hardware.sehradio_manifest_2_31.xml" ]; then
 case "$(sha256sum "$WORK_DIR/vendor/etc/vintf/manifest/vendor.samsung.hardware.sehradio_manifest_2_31.xml" | cut -d ' ' -f 1)" in ad87982c72367cea3f368a023db52ef9a0b7da512d2b9689db8e3ccd89987afe|feba38d5133b9108416fa4f2d3258b340fc4c58c5533f6da3177fe7077ecefd0) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/system__etc__vintf__compatibility_matrix.202404.xml" | cut -d ' ' -f 1)" = 2f94f6e2a84eee556afd4aa00207902568df74abed9408199c356431228f880c ] || return 1
if [ -e "$WORK_DIR/system/system/etc/vintf/compatibility_matrix.202404.xml" ]; then
 case "$(sha256sum "$WORK_DIR/system/system/etc/vintf/compatibility_matrix.202404.xml" | cut -d ' ' -f 1)" in 5001dbc32df6a9f82e094445d25d1b026d075dec00bf7dfe4172265233e79de4|2f94f6e2a84eee556afd4aa00207902568df74abed9408199c356431228f880c) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/system__etc__vintf__compatibility_matrix.202504.xml" | cut -d ' ' -f 1)" = dfee589a6bbfe720e58dc4ece62fb48bdc2410b532b74628009ea1baa587cdff ] || return 1
if [ -e "$WORK_DIR/system/system/etc/vintf/compatibility_matrix.202504.xml" ]; then
 case "$(sha256sum "$WORK_DIR/system/system/etc/vintf/compatibility_matrix.202504.xml" | cut -d ' ' -f 1)" in 53ee125f81c3bb4eca9e054a5706351960adc194b82d94896164a4ab85c24cf5|dfee589a6bbfe720e58dc4ece62fb48bdc2410b532b74628009ea1baa587cdff) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/system__etc__vintf__compatibility_matrix.6.xml" | cut -d ' ' -f 1)" = 81ea319ecbdb5866e03573f27534a119245cf5319aba6d474b1e482251541520 ] || return 1
if [ -e "$WORK_DIR/system/system/etc/vintf/compatibility_matrix.6.xml" ]; then
 case "$(sha256sum "$WORK_DIR/system/system/etc/vintf/compatibility_matrix.6.xml" | cut -d ' ' -f 1)" in b016b01cee0048a1a8a0c75f1e648bb18d71d7b57fc5539f7253add9ddedf81b|81ea319ecbdb5866e03573f27534a119245cf5319aba6d474b1e482251541520) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/system__etc__vintf__compatibility_matrix.7.xml" | cut -d ' ' -f 1)" = 01b49d765a1430582c0a74eacb3eb26ff3ed34656d4e543aae7680a9617d0265 ] || return 1
if [ -e "$WORK_DIR/system/system/etc/vintf/compatibility_matrix.7.xml" ]; then
 case "$(sha256sum "$WORK_DIR/system/system/etc/vintf/compatibility_matrix.7.xml" | cut -d ' ' -f 1)" in 557a83c90b9f17e43be230ae4e47b06de1db289b2c8106d8902b60f2ad856fc9|01b49d765a1430582c0a74eacb3eb26ff3ed34656d4e543aae7680a9617d0265) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/system__etc__vintf__compatibility_matrix.8.xml" | cut -d ' ' -f 1)" = def7f3ebbbccb457e746aab1fb6364f5ba4cdbe193375a5b8dff746082c66fe3 ] || return 1
if [ -e "$WORK_DIR/system/system/etc/vintf/compatibility_matrix.8.xml" ]; then
 case "$(sha256sum "$WORK_DIR/system/system/etc/vintf/compatibility_matrix.8.xml" | cut -d ' ' -f 1)" in 4b2ce2cdf78d906707c75572a9350dfa35d0da87b4bc9abd03b4bf24f7df99a2|def7f3ebbbccb457e746aab1fb6364f5ba4cdbe193375a5b8dff746082c66fe3) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/system__etc__vintf__compatibility_matrix.device.xml" | cut -d ' ' -f 1)" = 6614fa641b6a16cc84228f99ed1ffb2884af38615cf234ea24d25dc98d5aed3b ] || return 1
if [ -e "$WORK_DIR/system/system/etc/vintf/compatibility_matrix.device.xml" ]; then
 case "$(sha256sum "$WORK_DIR/system/system/etc/vintf/compatibility_matrix.device.xml" | cut -d ' ' -f 1)" in 5680643c2400caa4ff8fdd9a52cd593eb29c1ff277c3a926bdf6e84761e413e6|6614fa641b6a16cc84228f99ed1ffb2884af38615cf234ea24d25dc98d5aed3b) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/system__build.prop" | cut -d ' ' -f 1)" = 37c79f294600b89720c807eb4a49f26267dc2fecaa51c6605155763aa8d8f556 ] || return 1
if [ -e "$WORK_DIR/system/system/build.prop" ]; then
 case "$(sha256sum "$WORK_DIR/system/system/build.prop" | cut -d ' ' -f 1)" in e95569e59f509c0f1a3c1069e8ba773007a206f9506aebaf2a2f9faecb887018|37c79f294600b89720c807eb4a49f26267dc2fecaa51c6605155763aa8d8f556|1838dedd9449b1634fa550565dd3904ddcd8589370c1db9258d386dbeaee7f80|a01a655e3cffcbe18baac127d38458de69c88f4a2668d2da32d819e5cb35d497) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/system__etc__init__portkit-boot-logcat.rc" | cut -d ' ' -f 1)" = 45383c330bc43232b35f8a18658e40595fd1bd6082968ebbab8db7fbf1b50d5d ] || return 1
if [ -e "$WORK_DIR/system/system/etc/init/portkit-boot-logcat.rc" ]; then
 case "$(sha256sum "$WORK_DIR/system/system/etc/init/portkit-boot-logcat.rc" | cut -d ' ' -f 1)" in efd50ccbf54c5a14ddd4c95808a9ef4d9d72df35ad0e6c3494cfa540851ce855|45383c330bc43232b35f8a18658e40595fd1bd6082968ebbab8db7fbf1b50d5d) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/system__etc__init__portkit-early-logcat.rc" | cut -d ' ' -f 1)" = 51f54c1f54385e390bd3622a8b6090eed000df78fdf7ad0876a387d0a8c5bd44 ] || return 1
if [ -e "$WORK_DIR/system/system/etc/init/portkit-early-logcat.rc" ]; then
 case "$(sha256sum "$WORK_DIR/system/system/etc/init/portkit-early-logcat.rc" | cut -d ' ' -f 1)" in f62472e2988b62e713300b3360de57dc87793b67cdcfc098562cb48b22ef11c8|51f54c1f54385e390bd3622a8b6090eed000df78fdf7ad0876a387d0a8c5bd44) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/system__etc__init__portkit-keystore-probe.rc" | cut -d ' ' -f 1)" = 580cadab7f6433c8bb602b1e71bac90477660b710098067f17c9aa7243ff2825 ] || return 1
if [ -e "$WORK_DIR/system/system/etc/init/portkit-keystore-probe.rc" ]; then
 case "$(sha256sum "$WORK_DIR/system/system/etc/init/portkit-keystore-probe.rc" | cut -d ' ' -f 1)" in 84c11b7f2dffe787e0b4bccacef025b53c1f03012c35da850577fe9de1b53749|580cadab7f6433c8bb602b1e71bac90477660b710098067f17c9aa7243ff2825) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/system__etc__init__portkit-usb-snapshot.rc" | cut -d ' ' -f 1)" = fd107f7c7eb046e9d5f234a692d66c913ab10a282700a46027060e614ee34a7a ] || return 1
if [ -e "$WORK_DIR/system/system/etc/init/portkit-usb-snapshot.rc" ]; then
 case "$(sha256sum "$WORK_DIR/system/system/etc/init/portkit-usb-snapshot.rc" | cut -d ' ' -f 1)" in f4990cc900521aecef935784162b14d5bf33d9f44adb2e747b36ebec1d54babf|fd107f7c7eb046e9d5f234a692d66c913ab10a282700a46027060e614ee34a7a) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/system__etc__permissions__portkit-phonefarm-unsupported.xml" | cut -d ' ' -f 1)" = aca3acc6d95c6a9661c8924b72a2112039b89a17078bafdf8832504723f1ea2e ] || return 1
if [ -e "$WORK_DIR/system/system/etc/permissions/portkit-phonefarm-unsupported.xml" ]; then
 case "$(sha256sum "$WORK_DIR/system/system/etc/permissions/portkit-phonefarm-unsupported.xml" | cut -d ' ' -f 1)" in aca3acc6d95c6a9661c8924b72a2112039b89a17078bafdf8832504723f1ea2e) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/system__etc__portkit__phonefarm-consumers.sh" | cut -d ' ' -f 1)" = 51b37454d47a4dc2a991d281bd5f5eede649f2e8bfb38991cf41914e3d84c947 ] || return 1
if [ -e "$WORK_DIR/system/system/etc/portkit/phonefarm-consumers.sh" ]; then
 case "$(sha256sum "$WORK_DIR/system/system/etc/portkit/phonefarm-consumers.sh" | cut -d ' ' -f 1)" in 51b37454d47a4dc2a991d281bd5f5eede649f2e8bfb38991cf41914e3d84c947) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/system__etc__init__portkit-phonefarm-consumers.rc" | cut -d ' ' -f 1)" = 3a0de6e3863174f88058ee673cfe1a9e7cfb13f1b053ac365b866f9e94ffa235 ] || return 1
if [ -e "$WORK_DIR/system/system/etc/init/portkit-phonefarm-consumers.rc" ]; then
 case "$(sha256sum "$WORK_DIR/system/system/etc/init/portkit-phonefarm-consumers.rc" | cut -d ' ' -f 1)" in 3a0de6e3863174f88058ee673cfe1a9e7cfb13f1b053ac365b866f9e94ffa235) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/product__overlay__PhonefarmFrameworkOverlay.apk" | cut -d ' ' -f 1)" = af99c087ed40d91cd4518d40c6a8583f3f022b933aa9533b17a17deaebd3bead ] || return 1
if [ -e "$WORK_DIR/system/product/overlay/PhonefarmFrameworkOverlay.apk" ]; then
 case "$(sha256sum "$WORK_DIR/system/product/overlay/PhonefarmFrameworkOverlay.apk" | cut -d ' ' -f 1)" in af99c087ed40d91cd4518d40c6a8583f3f022b933aa9533b17a17deaebd3bead) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/vendor__etc__init__emservice.rc" | cut -d ' ' -f 1)" = d15a6e6cbf88ab782f641586311aafc890851da6dcc43892fe5b4d1d4f67cfa7 ] || return 1
if [ -e "$WORK_DIR/vendor/etc/init/emservice.rc" ]; then
 case "$(sha256sum "$WORK_DIR/vendor/etc/init/emservice.rc" | cut -d ' ' -f 1)" in 82f3f984bb5db1ed1d33ffd294e41dd906bb1909f1647d9434197917b7f55224|d15a6e6cbf88ab782f641586311aafc890851da6dcc43892fe5b4d1d4f67cfa7) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/vendor__etc__init__init.vendor.rilcommon.rc" | cut -d ' ' -f 1)" = d15a6e6cbf88ab782f641586311aafc890851da6dcc43892fe5b4d1d4f67cfa7 ] || return 1
if [ -e "$WORK_DIR/vendor/etc/init/init.vendor.rilcommon.rc" ]; then
 case "$(sha256sum "$WORK_DIR/vendor/etc/init/init.vendor.rilcommon.rc" | cut -d ' ' -f 1)" in 43c614b37526e95b69e1a584c6aabb526aa123151cdd3edadda4196fd0eab1f2|d15a6e6cbf88ab782f641586311aafc890851da6dcc43892fe5b4d1d4f67cfa7) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/system__system_ext__priv-app__SystemUI__SystemUI.apk" | cut -d ' ' -f 1)" = bf3a703a80136bdf3726089c3e65043f503e5f7cd68fe15d9b93b5df75e78743 ] || return 1
if [ -e "$WORK_DIR/system/system/system_ext/priv-app/SystemUI/SystemUI.apk" ]; then
 case "$(sha256sum "$WORK_DIR/system/system/system_ext/priv-app/SystemUI/SystemUI.apk" | cut -d ' ' -f 1)" in 8f0edf82dde2a8c607617d477ee392c14bc51e00cd77ed0128774f5b0b0e7fe0|bf3a703a80136bdf3726089c3e65043f503e5f7cd68fe15d9b93b5df75e78743) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/product__etc__build.prop" | cut -d ' ' -f 1)" = ec1fd14fef22ca33ea3d899e09b0bffcd882d8e3366e778a0581d7349bb4da1e ] || return 1
if [ -e "$WORK_DIR/system/product/etc/build.prop" ]; then
 case "$(sha256sum "$WORK_DIR/system/product/etc/build.prop" | cut -d ' ' -f 1)" in 7601f16cd0a8fd1989efb1d1969a804cdd688570869ae418acfac1768a3c4984|ec1fd14fef22ca33ea3d899e09b0bffcd882d8e3366e778a0581d7349bb4da1e|9542f9b8235db7008cbd1398fd788dcbdf474a2474d575f7110c06eb8fce0973|2ae9aac41bbd27a709b23fc4ddfe8fb81dc6cf58e8e7c09f33676c6edb15c6e2) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/system__system_ext__etc__build.prop" | cut -d ' ' -f 1)" = 8878d8d5a8f8182fd5b9a0d5e0c7d84f5dc03ebb4553c00255f9cdf04ff9d06b ] || return 1
if [ -e "$WORK_DIR/system/system/system_ext/etc/build.prop" ]; then
 case "$(sha256sum "$WORK_DIR/system/system/system_ext/etc/build.prop" | cut -d ' ' -f 1)" in d69bdb77858c94e1f279dc3d0af8b1ee42ef9a19f40230ab302ab90c304aa16f|8878d8d5a8f8182fd5b9a0d5e0c7d84f5dc03ebb4553c00255f9cdf04ff9d06b|f0b7cb705842efd1a9a3917d2dd815278c5d40f15932ebf69b94f81294215f0f) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/system__etc__floating_feature.xml" | cut -d ' ' -f 1)" = 0ed9a71cfdd50bd527fc4cac2d7fc70d78c2b943fd17e6a906b865ec6ef3057c ] || return 1
if [ -e "$WORK_DIR/system/system/etc/floating_feature.xml" ]; then
 case "$(sha256sum "$WORK_DIR/system/system/etc/floating_feature.xml" | cut -d ' ' -f 1)" in e86a89afc6dad130f45705b1a70c83d5e03194f56ad4196700b08041985985f1|0ed9a71cfdd50bd527fc4cac2d7fc70d78c2b943fd17e6a906b865ec6ef3057c|4a0d0a25e67fc108934b87c01d9c99e5ab6df2530af4c9509440c5d455abdf0d|528443888697696e747f9618a95bffbcfc9551321d4f7b0cb44d396c335337b5) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/system__framework__services.jar" | cut -d ' ' -f 1)" = dc4ae1a9fad2952502d864a4b34b162e62b8404c87bf9b04de91a97c8f6c3d4f ] || return 1
if [ -e "$WORK_DIR/system/system/framework/services.jar" ]; then
 case "$(sha256sum "$WORK_DIR/system/system/framework/services.jar" | cut -d ' ' -f 1)" in 76ab39d967a4952314a37dcea8339efb1d1c9fda06977e8eb3f7156f04caac68|dc4ae1a9fad2952502d864a4b34b162e62b8404c87bf9b04de91a97c8f6c3d4f|cf488f219e11d5bf7fbd778157f8b4a7ba918759e41b538d2b185026f17ba34a) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/vendor__etc__init__android.hardware.keymaster@4.0-service.rc" | cut -d ' ' -f 1)" = bcc2819ff403709d6319ddbb9f65f54849a855a6871b4dc9c5de7f02e6d8b963 ] || return 1
if [ -e "$WORK_DIR/vendor/etc/init/android.hardware.keymaster@4.0-service.rc" ]; then
 case "$(sha256sum "$WORK_DIR/vendor/etc/init/android.hardware.keymaster@4.0-service.rc" | cut -d ' ' -f 1)" in 19e08c038d8fe2ad46f55429c6ee8022c8fc0d5c6f27ec5b672e18b797289e4a|bcc2819ff403709d6319ddbb9f65f54849a855a6871b4dc9c5de7f02e6d8b963) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/vendor__etc__hyper__config_vendor.json" | cut -d ' ' -f 1)" = 18e2f404cc0de9e11a1c5ac0862dc199a56ee434d241ef9d3193f56432f65a6b ] || return 1
if [ -e "$WORK_DIR/vendor/etc/hyper/config_vendor.json" ]; then
 case "$(sha256sum "$WORK_DIR/vendor/etc/hyper/config_vendor.json" | cut -d ' ' -f 1)" in 4109ea529102dab0969b0949bbe45fd19ffe9ca4f113da1736cbdda14dae5799|18e2f404cc0de9e11a1c5ac0862dc199a56ee434d241ef9d3193f56432f65a6b) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/vendor__etc__selinux__vendor_sepolicy.cil" | cut -d ' ' -f 1)" = df212c39802599382cc5e611aa3b76fc0c700e68b59a7b8be2b060b50f6aec9f ] || return 1
if [ -e "$WORK_DIR/vendor/etc/selinux/vendor_sepolicy.cil" ]; then
 case "$(sha256sum "$WORK_DIR/vendor/etc/selinux/vendor_sepolicy.cil" | cut -d ' ' -f 1)" in e88193da6b16dc55a4a2e4e10d2cfb61ba42a27686a53018891b3ac7bddec94a|df212c39802599382cc5e611aa3b76fc0c700e68b59a7b8be2b060b50f6aec9f) ;; *) return 1 ;; esac
fi
[ "$(sha256sum "$MODPATH/payload/vendor__etc__selinux__precompiled_sepolicy" | cut -d ' ' -f 1)" = ce3e744985f5b89d00e1ae3e98c82600c5515a1704ccc83f7f95d91fe47c1472 ] || return 1
if [ -e "$WORK_DIR/vendor/etc/selinux/precompiled_sepolicy" ]; then
 case "$(sha256sum "$WORK_DIR/vendor/etc/selinux/precompiled_sepolicy" | cut -d ' ' -f 1)" in 4062a455dc27d49aba1b86010ee9c625a95a777bdb4f5ea50bf04d654e0f1829|ce3e744985f5b89d00e1ae3e98c82600c5515a1704ccc83f7f95d91fe47c1472) ;; *) return 1 ;; esac
fi
if [ -e "$WORK_DIR/system/system/app/TEEgrisTuiService/TEEgrisTuiService.apk" ]; then
 [ "$(sha256sum "$WORK_DIR/system/system/app/TEEgrisTuiService/TEEgrisTuiService.apk" | cut -d ' ' -f 1)" = c40d349299981dd0b2e3ea3bea8ba52b078193048420737a5bc6e0e492aa3bf2 ] || return 1
fi
if [ -e "$WORK_DIR/system/system/priv-app/imsservice/imsservice.apk" ]; then
 [ "$(sha256sum "$WORK_DIR/system/system/priv-app/imsservice/imsservice.apk" | cut -d ' ' -f 1)" = c47ac8bb59f0a20946bd58320af12b10f3c18582297a32706a6e8cc1d1126948 ] || return 1
fi
if [ -e "$WORK_DIR/system/system/priv-app/ImsLogger/ImsLogger.apk" ]; then
 [ "$(sha256sum "$WORK_DIR/system/system/priv-app/ImsLogger/ImsLogger.apk" | cut -d ' ' -f 1)" = 98daf634321b37daedd931dec8500848c82b140fd59d548b93bdb36753d986dc ] || return 1
fi
if [ -e "$WORK_DIR/system/system/app/ImsSettings/ImsSettings.apk" ]; then
 [ "$(sha256sum "$WORK_DIR/system/system/app/ImsSettings/ImsSettings.apk" | cut -d ' ' -f 1)" = 1948fa3e4997e1da2582e6d9ad4d08c7c1d94e6d6e0b89e02316d36bc236b3e5 ] || return 1
fi
if [ -e "$WORK_DIR/system/system/app/BluetoothAgent/BluetoothAgent.apk" ]; then
 [ "$(sha256sum "$WORK_DIR/system/system/app/BluetoothAgent/BluetoothAgent.apk" | cut -d ' ' -f 1)" = 8ed7752f49fdc8b1eafa69f0b027943733c98fe9f8b62a1245574dc7cf17656d ] || return 1
fi
if [ -e "$WORK_DIR/system/system/app/BluetoothMidiService/BluetoothMidiService.apk" ]; then
 [ "$(sha256sum "$WORK_DIR/system/system/app/BluetoothMidiService/BluetoothMidiService.apk" | cut -d ' ' -f 1)" = 3678889f824e74d8ef20afc8feaa1b2a92ce3002b169a1b389ce75b4fa92ac2c ] || return 1
fi
if [ -e "$WORK_DIR/system/system/priv-app/SecureFolder/SecureFolder.apk" ]; then
 [ "$(sha256sum "$WORK_DIR/system/system/priv-app/SecureFolder/SecureFolder.apk" | cut -d ' ' -f 1)" = a206387bb5dfc740ec8a205724bec3821ff05f5e34dbd4544aa609fae9ceb88a ] || return 1
fi
if [ -e "$WORK_DIR/system/system/priv-app/SKMSAgent/SKMSAgent.apk" ]; then
 [ "$(sha256sum "$WORK_DIR/system/system/priv-app/SKMSAgent/SKMSAgent.apk" | cut -d ' ' -f 1)" = 6db821e86c780bd4490a2ac31e9ab19a77cc7015a6604eeab5412cc148c8958e ] || return 1
fi
if [ -e "$WORK_DIR/system/system/priv-app/KnoxMposAgent/KnoxMposAgent.apk" ]; then
 [ "$(sha256sum "$WORK_DIR/system/system/priv-app/KnoxMposAgent/KnoxMposAgent.apk" | cut -d ' ' -f 1)" = 73b31eb27f85888af9400b20f013f2980620625ac4fd7d16779507748788a5fb ] || return 1
fi
if [ -e "$WORK_DIR/system/system/priv-app/TasManager/TasManager.apk" ]; then
 [ "$(sha256sum "$WORK_DIR/system/system/priv-app/TasManager/TasManager.apk" | cut -d ' ' -f 1)" = 2174bf39e7b5385ad3c46d424a41e356208a582303ac8d18aaa6a38452cc4bf6 ] || return 1
fi
if [ -e "$WORK_DIR/system/system/priv-app/EasySetup/EasySetup.apk" ]; then
 [ "$(sha256sum "$WORK_DIR/system/system/priv-app/EasySetup/EasySetup.apk" | cut -d ' ' -f 1)" = 702058e2c221fb639d591f45415010e053fa732c36246964ed67d335383035ff ] || return 1
fi
mkdir -p "$WORK_DIR/vendor/etc/init" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/init 0 0 755 u:object_r:vendor_configs_file:s0 || return 1
cp "$MODPATH/payload/vendor__etc__init__android.hardware.bluetooth@1.0-service.rc" "$WORK_DIR/vendor/etc/init/android.hardware.bluetooth@1.0-service.rc" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/init/android.hardware.bluetooth@1.0-service.rc 0 0 644 u:object_r:vendor_configs_file:s0 || return 1
mkdir -p "$WORK_DIR/vendor/etc/init" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/init 0 0 755 u:object_r:vendor_configs_file:s0 || return 1
cp "$MODPATH/payload/vendor__etc__init__face-default-sec.rc" "$WORK_DIR/vendor/etc/init/face-default-sec.rc" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/init/face-default-sec.rc 0 0 644 u:object_r:vendor_configs_file:s0 || return 1
mkdir -p "$WORK_DIR/vendor/etc/init" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/init 0 0 755 u:object_r:vendor_configs_file:s0 || return 1
cp "$MODPATH/payload/vendor__etc__init__init.baseband.rc" "$WORK_DIR/vendor/etc/init/init.baseband.rc" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/init/init.baseband.rc 0 0 644 u:object_r:vendor_configs_file:s0 || return 1
mkdir -p "$WORK_DIR/vendor/etc/init" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/init 0 0 755 u:object_r:vendor_configs_file:s0 || return 1
cp "$MODPATH/payload/vendor__etc__init__vendor.samsung.hardware.biometrics.face@2.0-service.rc" "$WORK_DIR/vendor/etc/init/vendor.samsung.hardware.biometrics.face@2.0-service.rc" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/init/vendor.samsung.hardware.biometrics.face@2.0-service.rc 0 0 644 u:object_r:vendor_configs_file:s0 || return 1
mkdir -p "$WORK_DIR/vendor/etc/init" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/init 0 0 755 u:object_r:vendor_configs_file:s0 || return 1
cp "$MODPATH/payload/vendor__etc__init__vendor.samsung.rilchip.slsi.rc" "$WORK_DIR/vendor/etc/init/vendor.samsung.rilchip.slsi.rc" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/init/vendor.samsung.rilchip.slsi.rc 0 0 644 u:object_r:vendor_configs_file:s0 || return 1
mkdir -p "$WORK_DIR/vendor/etc/init" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/init 0 0 755 u:object_r:vendor_configs_file:s0 || return 1
cp "$MODPATH/payload/vendor__etc__init__vendor.sem.rilchip.rc" "$WORK_DIR/vendor/etc/init/vendor.sem.rilchip.rc" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/init/vendor.sem.rilchip.rc 0 0 644 u:object_r:vendor_configs_file:s0 || return 1
mkdir -p "$WORK_DIR/system/system/etc/init" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/init 0 0 755 u:object_r:system_file:s0 || return 1
cp "$MODPATH/payload/system__etc__init__imsd.rc" "$WORK_DIR/system/system/etc/init/imsd.rc" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/init/imsd.rc 0 0 644 u:object_r:system_file:s0 || return 1
mkdir -p "$WORK_DIR/system/system/etc/init" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/init 0 0 755 u:object_r:system_file:s0 || return 1
cp "$MODPATH/payload/system__etc__init__init.rilchip.slsi.rc" "$WORK_DIR/system/system/etc/init/init.rilchip.slsi.rc" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/init/init.rilchip.slsi.rc 0 0 644 u:object_r:system_file:s0 || return 1
mkdir -p "$WORK_DIR/system/system/etc/init" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/init 0 0 755 u:object_r:system_file:s0 || return 1
cp "$MODPATH/payload/system__etc__init__init.rilcommon.rc" "$WORK_DIR/system/system/etc/init/init.rilcommon.rc" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/init/init.rilcommon.rc 0 0 644 u:object_r:system_file:s0 || return 1
mkdir -p "$WORK_DIR/vendor/etc/vintf" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/vintf 0 0 755 u:object_r:vendor_configs_file:s0 || return 1
cp "$MODPATH/payload/vendor__etc__vintf__manifest.xml" "$WORK_DIR/vendor/etc/vintf/manifest.xml" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/vintf/manifest.xml 0 0 644 u:object_r:vendor_configs_file:s0 || return 1
mkdir -p "$WORK_DIR/vendor/etc/vintf/manifest" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/vintf/manifest 0 0 755 u:object_r:vendor_configs_file:s0 || return 1
cp "$MODPATH/payload/vendor__etc__vintf__manifest__bluetooth_audio.xml" "$WORK_DIR/vendor/etc/vintf/manifest/bluetooth_audio.xml" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/vintf/manifest/bluetooth_audio.xml 0 0 644 u:object_r:vendor_configs_file:s0 || return 1
mkdir -p "$WORK_DIR/vendor/etc/vintf/manifest" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/vintf/manifest 0 0 755 u:object_r:vendor_configs_file:s0 || return 1
cp "$MODPATH/payload/vendor__etc__vintf__manifest__face-default-sec.xml" "$WORK_DIR/vendor/etc/vintf/manifest/face-default-sec.xml" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/vintf/manifest/face-default-sec.xml 0 0 644 u:object_r:vendor_configs_file:s0 || return 1
mkdir -p "$WORK_DIR/vendor/etc/vintf/manifest" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/vintf/manifest 0 0 755 u:object_r:vendor_configs_file:s0 || return 1
cp "$MODPATH/payload/vendor__etc__vintf__manifest__vendor.samsung.hardware.radio.exclude.slsi.xml" "$WORK_DIR/vendor/etc/vintf/manifest/vendor.samsung.hardware.radio.exclude.slsi.xml" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/vintf/manifest/vendor.samsung.hardware.radio.exclude.slsi.xml 0 0 644 u:object_r:vendor_configs_file:s0 || return 1
mkdir -p "$WORK_DIR/vendor/etc/vintf/manifest" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/vintf/manifest 0 0 755 u:object_r:vendor_configs_file:s0 || return 1
cp "$MODPATH/payload/vendor__etc__vintf__manifest__vendor.samsung.hardware.radio_manifest_2_31.xml" "$WORK_DIR/vendor/etc/vintf/manifest/vendor.samsung.hardware.radio_manifest_2_31.xml" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/vintf/manifest/vendor.samsung.hardware.radio_manifest_2_31.xml 0 0 644 u:object_r:vendor_configs_file:s0 || return 1
mkdir -p "$WORK_DIR/vendor/etc/vintf/manifest" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/vintf/manifest 0 0 755 u:object_r:vendor_configs_file:s0 || return 1
cp "$MODPATH/payload/vendor__etc__vintf__manifest__vendor.samsung.hardware.sehradio_manifest_2_31.xml" "$WORK_DIR/vendor/etc/vintf/manifest/vendor.samsung.hardware.sehradio_manifest_2_31.xml" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/vintf/manifest/vendor.samsung.hardware.sehradio_manifest_2_31.xml 0 0 644 u:object_r:vendor_configs_file:s0 || return 1
mkdir -p "$WORK_DIR/system/system/etc/vintf" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/vintf 0 0 755 u:object_r:system_file:s0 || return 1
cp "$MODPATH/payload/system__etc__vintf__compatibility_matrix.202404.xml" "$WORK_DIR/system/system/etc/vintf/compatibility_matrix.202404.xml" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/vintf/compatibility_matrix.202404.xml 0 0 644 u:object_r:system_file:s0 || return 1
mkdir -p "$WORK_DIR/system/system/etc/vintf" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/vintf 0 0 755 u:object_r:system_file:s0 || return 1
cp "$MODPATH/payload/system__etc__vintf__compatibility_matrix.202504.xml" "$WORK_DIR/system/system/etc/vintf/compatibility_matrix.202504.xml" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/vintf/compatibility_matrix.202504.xml 0 0 644 u:object_r:system_file:s0 || return 1
mkdir -p "$WORK_DIR/system/system/etc/vintf" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/vintf 0 0 755 u:object_r:system_file:s0 || return 1
cp "$MODPATH/payload/system__etc__vintf__compatibility_matrix.6.xml" "$WORK_DIR/system/system/etc/vintf/compatibility_matrix.6.xml" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/vintf/compatibility_matrix.6.xml 0 0 644 u:object_r:system_file:s0 || return 1
mkdir -p "$WORK_DIR/system/system/etc/vintf" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/vintf 0 0 755 u:object_r:system_file:s0 || return 1
cp "$MODPATH/payload/system__etc__vintf__compatibility_matrix.7.xml" "$WORK_DIR/system/system/etc/vintf/compatibility_matrix.7.xml" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/vintf/compatibility_matrix.7.xml 0 0 644 u:object_r:system_file:s0 || return 1
mkdir -p "$WORK_DIR/system/system/etc/vintf" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/vintf 0 0 755 u:object_r:system_file:s0 || return 1
cp "$MODPATH/payload/system__etc__vintf__compatibility_matrix.8.xml" "$WORK_DIR/system/system/etc/vintf/compatibility_matrix.8.xml" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/vintf/compatibility_matrix.8.xml 0 0 644 u:object_r:system_file:s0 || return 1
mkdir -p "$WORK_DIR/system/system/etc/vintf" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/vintf 0 0 755 u:object_r:system_file:s0 || return 1
cp "$MODPATH/payload/system__etc__vintf__compatibility_matrix.device.xml" "$WORK_DIR/system/system/etc/vintf/compatibility_matrix.device.xml" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/vintf/compatibility_matrix.device.xml 0 0 644 u:object_r:system_file:s0 || return 1
mkdir -p "$WORK_DIR/system/system" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system 0 0 755 u:object_r:system_file:s0 || return 1
cp "$MODPATH/payload/system__build.prop" "$WORK_DIR/system/system/build.prop" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/build.prop 0 0 644 u:object_r:system_file:s0 || return 1
mkdir -p "$WORK_DIR/system/system/etc/init" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/init 0 0 755 u:object_r:system_file:s0 || return 1
cp "$MODPATH/payload/system__etc__init__portkit-boot-logcat.rc" "$WORK_DIR/system/system/etc/init/portkit-boot-logcat.rc" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/init/portkit-boot-logcat.rc 0 0 644 u:object_r:system_file:s0 || return 1
mkdir -p "$WORK_DIR/system/system/etc/init" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/init 0 0 755 u:object_r:system_file:s0 || return 1
cp "$MODPATH/payload/system__etc__init__portkit-early-logcat.rc" "$WORK_DIR/system/system/etc/init/portkit-early-logcat.rc" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/init/portkit-early-logcat.rc 0 0 644 u:object_r:system_file:s0 || return 1
mkdir -p "$WORK_DIR/system/system/etc/init" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/init 0 0 755 u:object_r:system_file:s0 || return 1
cp "$MODPATH/payload/system__etc__init__portkit-keystore-probe.rc" "$WORK_DIR/system/system/etc/init/portkit-keystore-probe.rc" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/init/portkit-keystore-probe.rc 0 0 644 u:object_r:system_file:s0 || return 1
mkdir -p "$WORK_DIR/system/system/etc/init" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/init 0 0 755 u:object_r:system_file:s0 || return 1
cp "$MODPATH/payload/system__etc__init__portkit-usb-snapshot.rc" "$WORK_DIR/system/system/etc/init/portkit-usb-snapshot.rc" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/init/portkit-usb-snapshot.rc 0 0 644 u:object_r:system_file:s0 || return 1
mkdir -p "$WORK_DIR/system/system/etc/permissions" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/permissions 0 0 755 u:object_r:system_file:s0 || return 1
cp "$MODPATH/payload/system__etc__permissions__portkit-phonefarm-unsupported.xml" "$WORK_DIR/system/system/etc/permissions/portkit-phonefarm-unsupported.xml" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/permissions/portkit-phonefarm-unsupported.xml 0 0 644 u:object_r:system_file:s0 || return 1
mkdir -p "$WORK_DIR/system/system/etc/portkit" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/portkit 0 0 755 u:object_r:system_file:s0 || return 1
cp "$MODPATH/payload/system__etc__portkit__phonefarm-consumers.sh" "$WORK_DIR/system/system/etc/portkit/phonefarm-consumers.sh" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/portkit/phonefarm-consumers.sh 0 0 644 u:object_r:system_file:s0 || return 1
mkdir -p "$WORK_DIR/system/system/etc/init" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/init 0 0 755 u:object_r:system_file:s0 || return 1
cp "$MODPATH/payload/system__etc__init__portkit-phonefarm-consumers.rc" "$WORK_DIR/system/system/etc/init/portkit-phonefarm-consumers.rc" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/init/portkit-phonefarm-consumers.rc 0 0 644 u:object_r:system_file:s0 || return 1
mkdir -p "$WORK_DIR/system/product/overlay" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/product/overlay 0 0 755 u:object_r:system_file:s0 || return 1
cp "$MODPATH/payload/product__overlay__PhonefarmFrameworkOverlay.apk" "$WORK_DIR/system/product/overlay/PhonefarmFrameworkOverlay.apk" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/product/overlay/PhonefarmFrameworkOverlay.apk 0 0 644 u:object_r:system_file:s0 || return 1
mkdir -p "$WORK_DIR/vendor/etc/init" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/init 0 0 755 u:object_r:vendor_configs_file:s0 || return 1
cp "$MODPATH/payload/vendor__etc__init__emservice.rc" "$WORK_DIR/vendor/etc/init/emservice.rc" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/init/emservice.rc 0 0 644 u:object_r:vendor_configs_file:s0 || return 1
mkdir -p "$WORK_DIR/vendor/etc/init" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/init 0 0 755 u:object_r:vendor_configs_file:s0 || return 1
cp "$MODPATH/payload/vendor__etc__init__init.vendor.rilcommon.rc" "$WORK_DIR/vendor/etc/init/init.vendor.rilcommon.rc" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/init/init.vendor.rilcommon.rc 0 0 644 u:object_r:vendor_configs_file:s0 || return 1
mkdir -p "$WORK_DIR/system/system/system_ext/priv-app/SystemUI" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/system_ext/priv-app/SystemUI 0 0 755 u:object_r:system_file:s0 || return 1
cp "$MODPATH/payload/system__system_ext__priv-app__SystemUI__SystemUI.apk" "$WORK_DIR/system/system/system_ext/priv-app/SystemUI/SystemUI.apk" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/system_ext/priv-app/SystemUI/SystemUI.apk 0 0 644 u:object_r:system_file:s0 || return 1
mkdir -p "$WORK_DIR/system/product/etc" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/product/etc 0 0 755 u:object_r:system_file:s0 || return 1
cp "$MODPATH/payload/product__etc__build.prop" "$WORK_DIR/system/product/etc/build.prop" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/product/etc/build.prop 0 0 644 u:object_r:system_file:s0 || return 1
mkdir -p "$WORK_DIR/system/system/system_ext/etc" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/system_ext/etc 0 0 755 u:object_r:system_file:s0 || return 1
cp "$MODPATH/payload/system__system_ext__etc__build.prop" "$WORK_DIR/system/system/system_ext/etc/build.prop" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/system_ext/etc/build.prop 0 0 644 u:object_r:system_file:s0 || return 1
mkdir -p "$WORK_DIR/system/system/etc" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc 0 0 755 u:object_r:system_file:s0 || return 1
cp "$MODPATH/payload/system__etc__floating_feature.xml" "$WORK_DIR/system/system/etc/floating_feature.xml" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/floating_feature.xml 0 0 644 u:object_r:system_file:s0 || return 1
mkdir -p "$WORK_DIR/system/system/framework" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/framework 0 0 755 u:object_r:system_file:s0 || return 1
cp "$MODPATH/payload/system__framework__services.jar" "$WORK_DIR/system/system/framework/services.jar" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/framework/services.jar 0 0 644 u:object_r:system_file:s0 || return 1
mkdir -p "$WORK_DIR/vendor/etc/init" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/init 0 0 755 u:object_r:vendor_configs_file:s0 || return 1
cp "$MODPATH/payload/vendor__etc__init__android.hardware.keymaster@4.0-service.rc" "$WORK_DIR/vendor/etc/init/android.hardware.keymaster@4.0-service.rc" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/init/android.hardware.keymaster@4.0-service.rc 0 0 644 u:object_r:vendor_configs_file:s0 || return 1
mkdir -p "$WORK_DIR/vendor/etc/hyper" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/hyper 0 0 755 u:object_r:vendor_configs_file:s0 || return 1
cp "$MODPATH/payload/vendor__etc__hyper__config_vendor.json" "$WORK_DIR/vendor/etc/hyper/config_vendor.json" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/hyper/config_vendor.json 0 0 644 u:object_r:vendor_configs_file:s0 || return 1
mkdir -p "$WORK_DIR/vendor/etc/selinux" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/selinux 0 0 755 u:object_r:vendor_configs_file:s0 || return 1
cp "$MODPATH/payload/vendor__etc__selinux__vendor_sepolicy.cil" "$WORK_DIR/vendor/etc/selinux/vendor_sepolicy.cil" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/selinux/vendor_sepolicy.cil 0 0 644 u:object_r:vendor_configs_file:s0 || return 1
mkdir -p "$WORK_DIR/vendor/etc/selinux" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/selinux 0 0 755 u:object_r:vendor_configs_file:s0 || return 1
cp "$MODPATH/payload/vendor__etc__selinux__precompiled_sepolicy" "$WORK_DIR/vendor/etc/selinux/precompiled_sepolicy" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/selinux/precompiled_sepolicy 0 2000 644 u:object_r:vendor_file:s0 || return 1
DELETE_FROM_WORK_DIR system "system/app/TEEgrisTuiService/TEEgrisTuiService.apk" || return 1
DELETE_FROM_WORK_DIR system "system/priv-app/imsservice/imsservice.apk" || return 1
DELETE_FROM_WORK_DIR system "system/priv-app/ImsLogger/ImsLogger.apk" || return 1
DELETE_FROM_WORK_DIR system "system/app/ImsSettings/ImsSettings.apk" || return 1
DELETE_FROM_WORK_DIR system "system/app/BluetoothAgent/BluetoothAgent.apk" || return 1
DELETE_FROM_WORK_DIR system "system/app/BluetoothMidiService/BluetoothMidiService.apk" || return 1
DELETE_FROM_WORK_DIR system "system/priv-app/SecureFolder/SecureFolder.apk" || return 1
DELETE_FROM_WORK_DIR system "system/priv-app/SKMSAgent/SKMSAgent.apk" || return 1
DELETE_FROM_WORK_DIR system "system/priv-app/KnoxMposAgent/KnoxMposAgent.apk" || return 1
DELETE_FROM_WORK_DIR system "system/priv-app/TasManager/TasManager.apk" || return 1
DELETE_FROM_WORK_DIR system "system/priv-app/EasySetup/EasySetup.apk" || return 1
LOG '- Real S9+ custom identity; genuine KM3; unsupported consumers gated; standard framework retained'
