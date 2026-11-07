set -eu
K=/home/mkla1111/s9-port-build/port-kit
U=$K/workspace/un1ca
J=$(cat "$K/workspace/apksig-helper/apksig-classpath.txt")
java -cp "$J:$K/workspace/apksig-helper" SignDiagnosticOverlay "$K/inspect/phonefarm-consistency/rro/unsigned.apk" "$K/inspect/phonefarm-consistency/PhonefarmFrameworkOverlay-v2.apk" "$U/external/android-tools/vendor/build/target/product/security/testkey.pk8" "$U/external/android-tools/vendor/build/target/product/security/testkey.x509.pem"
