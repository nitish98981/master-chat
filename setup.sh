flutter pub add http shared_preferences
sed -i 's|<application|<uses-permission android:name="android.permission.INTERNET"/><application|' android/app/src/main/AndroidManifest.xml
flutter pub add path_provider
sed -i 's|<application|<application android:usesCleartextTraffic="true"|' android/app/src/main/AndroidManifest.xml
flutter pub add google_fonts
flutter pub add webview_flutter
sed -i "s/minSdk = flutter.minSdkVersion/minSdk = 24/; s/minSdkVersion flutter.minSdkVersion/minSdkVersion 24/" android/app/build.gradle.kts android/app/build.gradle 2>/dev/null || true
flutter pub add flutter_tts speech_to_text
sed -i 's|<application|<uses-permission android:name="android.permission.RECORD_AUDIO"/><queries><intent><action android:name="android.intent.action.TTS_SERVICE"/></intent><intent><action android:name="android.speech.RecognitionService"/></intent></queries><application|' android/app/src/main/AndroidManifest.xml
flutter pub add audioplayers
flutter pub add url_launcher
