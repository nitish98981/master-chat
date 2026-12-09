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
python3 - << 'PY'
import zlib, struct, math
def png(p, w, h, px):
    raw = b''.join(b'\x00' + px[y*w*4:(y+1)*w*4] for y in range(h))
    def ch(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    open(p, 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw, 9)) + ch(b'IEND', b''))
def seg(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))
def make(p, S, sc, bg):
    u = [(.26, .72), (.26, .28), (.5, .56), (.74, .28), (.74, .72)]
    pts = [(S * (.5 + (x - .5) * sc), S * (.5 + (y - .5) * sc)) for x, y in u]
    r = S * 0.075 * sc
    c1, c2 = (139, 92, 246), (52, 211, 153)
    o = bytearray()
    for y in range(S):
        for x in range(S):
            d = min(seg(x + .5, y + .5, *pts[i], *pts[i + 1]) for i in range(4))
            a = max(0, min(1, r - d + .5))
            t = (x + y) / (2 * S)
            c = [c1[i] + (c2[i] - c1[i]) * t for i in range(3)]
            if bg:
                o += bytes([int(20*(1-a)+c[0]*a), int(22*(1-a)+c[1]*a), int(28*(1-a)+c[2]*a), 255])
            else:
                o += bytes([int(c[0]), int(c[1]), int(c[2]), int(a * 255)])
    png(p, S, S, bytes(o))
make('icon.png', 512, 1.0, True)
make('icon_fg.png', 512, 0.62, False)
PY
flutter pub add dev:flutter_launcher_icons
printf 'flutter_launcher_icons:\n  android: true\n  ios: false\n  image_path: "icon.png"\n  adaptive_icon_background: "#14161C"\n  adaptive_icon_foreground: "icon_fg.png"\n' > flutter_launcher_icons.yaml
dart run flutter_launcher_icons
sed -i 's|android:label="[^"]*"|android:label="Manthan"|' android/app/src/main/AndroidManifest.xml
flutter pub add image_picker
flutter pub add file_picker:^13.4.1
flutter pub add cryptography
