flutter pub add http shared_preferences
sed -i 's|<application|<uses-permission android:name="android.permission.INTERNET"/><application|' android/app/src/main/AndroidManifest.xml
flutter pub add path_provider
sed -i 's|<application|<application android:usesCleartextTraffic="true"|' android/app/src/main/AndroidManifest.xml
flutter pub add google_fonts
flutter pub add webview_flutter
sed -i "s/minSdk = flutter.minSdkVersion/minSdk = 24/; s/minSdkVersion flutter.minSdkVersion/minSdkVersion 24/" android/app/build.gradle.kts android/app/build.gradle 2>/dev/null || true
