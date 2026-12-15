#!/bin/bash
# Compila a app de widgets sem Android Studio nem Gradle: aapt2 + javac + d8 + apksigner.
set -e
SDK=${ANDROID_SDK:-$HOME/AppData/Local/Android/Sdk}
BT=$SDK/build-tools/35.0.0
JAR=$SDK/platforms/android-35/android.jar
rm -rf build && mkdir -p build/gen build/classes build/dex
"$BT/aapt2" compile --dir res -o build/res.zip
"$BT/aapt2" link -I "$JAR" --manifest AndroidManifest.xml --java build/gen -o build/base.apk build/res.zip \
  --min-sdk-version 26 --target-sdk-version 35 --version-code ${VERSAO:-1} --version-name 1.${VERSAO:-1}
javac -encoding UTF-8 --release 17 -nowarn -classpath "$JAR" -d build/classes $(find src build/gen -name '*.java')
"$BT/d8.bat" --release --min-api 26 --lib "$JAR" --output build/dex $(find build/classes -name '*.class') 2>/dev/null || \
  "$BT/d8" --release --min-api 26 --lib "$JAR" --output build/dex $(find build/classes -name '*.class')
(cd build/dex && "$BT/aapt" add ../base.apk classes.dex >/dev/null)
"$BT/zipalign" -f -p 4 build/base.apk build/alinhado.apk
[ -f chave-assinatura.jks ] || keytool -genkeypair -keystore chave-assinatura.jks -alias homelab -keyalg RSA -keysize 2048 \
  -validity 10000 -storepass homelab -keypass homelab -dname "CN=Homelab" >/dev/null 2>&1
"$BT/apksigner.bat" sign --ks chave-assinatura.jks --ks-pass pass:homelab --out Homelab-widgets.apk build/alinhado.apk
echo "APK: $(pwd)/Homelab-widgets.apk"
