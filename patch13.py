import sys
f = 'lib/main.dart'
s = open(f, encoding='utf-8').read()

def rep(old, new):
    global s
    if s.count(old) != 1:
        sys.exit('ANCHOR FAIL: ' + old[:70])
    s = s.replace(old, new)

rep("import 'dart:convert';",
    "import 'dart:async';\nimport 'dart:convert';\nimport 'dart:typed_data';")
rep("import 'package:flutter_tts/flutter_tts.dart';",
    "import 'package:flutter_tts/flutter_tts.dart';\nimport 'package:audioplayers/audioplayers.dart';")

# toggle: natural voice first
rep("    final c = _clean(text);\n    if (c.isEmpty) return;\n    try {\n      await _apply();\n      speaking = true;",
    "    final c = _clean(text);\n    if (c.isEmpty) return;\n    if (await _natural(c, wait: false)) return;\n    try {\n      await _apply();\n      speaking = true;")

# say: natural voice first
rep("    final c = _clean(text);\n    if (c.isEmpty) return;\n    try {\n      await _apply();\n      if (RegExp(",
    "    final c = _clean(text);\n    if (c.isEmpty) return;\n    if (await _natural(c, wait: true)) return;\n    try {\n      await _apply();\n      if (RegExp(")

rep("  static Future<void> stop() async {\n    try {\n      await _t.stop();\n    } catch (_) {}\n    speaking = false;\n  }",
r"""  static final AudioPlayer _ap = AudioPlayer();
  static Completer<void>? _doneC;
  static int _gen = 0;

  static List<String> _chunks(String t) {
    if (t.length > 1500) t = t.substring(0, 1500);
    final out = <String>[];
    var cur = '';
    for (final s in t.split(RegExp(r'(?<=[.!?।])\s+'))) {
      if (cur.isNotEmpty && cur.length + s.length > 350) {
        out.add(cur);
        cur = '';
      }
      cur = cur.isEmpty ? s : '$cur $s';
    }
    if (cur.trim().isNotEmpty) out.add(cur);
    return out;
  }

  static Uint8List _wav(Uint8List pcm) {
    final n = pcm.length;
    final h = ByteData(44);
    void tag(int o, String t) {
      for (var i = 0; i < 4; i++) {
        h.setUint8(o + i, t.codeUnitAt(i));
      }
    }
    tag(0, 'RIFF');
    h.setUint32(4, 36 + n, Endian.little);
    tag(8, 'WAVE');
    tag(12, 'fmt ');
    h.setUint32(16, 16, Endian.little);
    h.setUint16(20, 1, Endian.little);
    h.setUint16(22, 1, Endian.little);
    h.setUint32(24, 24000, Endian.little);
    h.setUint32(28, 48000, Endian.little);
    h.setUint16(32, 2, Endian.little);
    h.setUint16(34, 16, Endian.little);
    tag(36, 'data');
    h.setUint32(40, n, Endian.little);
    final out = Uint8List(44 + n);
    out.setRange(0, 44, h.buffer.asUint8List());
    out.setRange(44, 44 + n, pcm);
    return out;
  }

  static Future<Uint8List?> _fetch(String text, String key, String voice) async {
    try {
      final res = await http
          .post(
            Uri.parse(
                'https://generativelanguage.googleapis.com/v1beta/models/gemini-3.1-flash-tts-preview:generateContent'),
            headers: {'Content-Type': 'application/json', 'x-goog-api-key': key},
            body: jsonEncode({
              'contents': [
                {
                  'parts': [
                    {'text': 'Say in a natural, warm, conversational Indian tone: $text'}
                  ]
                }
              ],
              'generationConfig': {
                'responseModalities': ['AUDIO'],
                'speechConfig': {
                  'voiceConfig': {
                    'prebuiltVoiceConfig': {'voiceName': voice}
                  }
                },
              },
            }),
          )
          .timeout(Duration(seconds: 40));
      if (res.statusCode != 200) return null;
      final j = jsonDecode(utf8.decode(res.bodyBytes));
      final parts = j['candidates'][0]['content']['parts'] as List;
      for (final p in parts) {
        final d = p['inlineData'];
        if (d != null) return base64Decode(d['data'] as String);
      }
    } catch (_) {}
    return null;
  }

  static Future<void> _playWav(Uint8List pcm) async {
    final dir = await getTemporaryDirectory();
    final f = File('${dir.path}/tts_${DateTime.now().microsecondsSinceEpoch}.wav');
    await f.writeAsBytes(_wav(pcm));
    final dc = Completer<void>();
    _doneC = dc;
    final sub = _ap.onPlayerComplete.listen((_) {
      if (!dc.isCompleted) dc.complete();
    });
    try {
      await _ap.play(DeviceFileSource(f.path));
      await dc.future.timeout(Duration(seconds: 120), onTimeout: () {});
    } catch (_) {}
    await sub.cancel();
    try {
      await f.delete();
    } catch (_) {}
  }

  static Future<void> _playLoop(
      List<String> chunks, Uint8List first, String key, String voice) async {
    final my = ++_gen;
    Uint8List? cur = first;
    for (var i = 0; i < chunks.length && cur != null; i++) {
      if (my != _gen || !speaking) break;
      final Future<Uint8List?>? nxt =
          i + 1 < chunks.length ? _fetch(chunks[i + 1], key, voice) : null;
      await _playWav(cur);
      if (my != _gen || !speaking) break;
      cur = nxt == null ? null : await nxt;
    }
    if (my == _gen) speaking = false;
  }

  static Future<bool> _natural(String c, {required bool wait}) async {
    final p = await SharedPreferences.getInstance();
    if ((p.getString('ttsEngine') ?? 'device') != 'gemini') return false;
    var key = '';
    for (final k in p.getKeys()) {
      if (k.startsWith('apiKey|') && k.contains('generativelanguage')) {
        key = p.getString(k) ?? '';
        if (key.isNotEmpty) break;
      }
    }
    if (key.isEmpty) return false;
    final voice = p.getString('gemVoice') ?? 'Kore';
    final chunks = _chunks(c);
    if (chunks.isEmpty) return false;
    speaking = true;
    final first = await _fetch(chunks[0], key, voice);
    if (first == null || !speaking) {
      final wasStopped = !speaking;
      speaking = false;
      return wasStopped;
    }
    final job = _playLoop(chunks, first, key, voice);
    if (wait) await job;
    return true;
  }

  static Future<void> stop() async {
    _gen++;
    try {
      await _t.stop();
    } catch (_) {}
    try {
      await _ap.stop();
    } catch (_) {}
    final dc = _doneC;
    if (dc != null && !dc.isCompleted) dc.complete();
    speaking = false;
  }""")

# settings UI
rep("  String voice = '';\n  List<String> voices = [];",
    "  String voice = '';\n  String engine = 'device';\n  String gem = 'Kore';\n  List<String> voices = [];")

rep("    rate = p!.getDouble('ttsRate') ?? 0.5;\n    await _loadVoices();",
    "    rate = p!.getDouble('ttsRate') ?? 0.5;\n    engine = p!.getString('ttsEngine') ?? 'device';\n    gem = p!.getString('gemVoice') ?? 'Kore';\n    await _loadVoices();")

rep("          Text('Language', style: TextStyle(fontWeight: FontWeight.w600)),",
r"""          Text('Awaaz engine', style: TextStyle(fontWeight: FontWeight.w600)),
          SizedBox(height: 6),
          Row(children: [
            _chip('Phone voice', engine == 'device', () async {
              setState(() => engine = 'device');
              await p?.setString('ttsEngine', 'device');
            }),
            _chip('Natural (online)', engine == 'gemini', () async {
              setState(() => engine = 'gemini');
              await p?.setString('ttsEngine', 'gemini');
            }),
          ]),
          if (engine == 'gemini') ...[
            SizedBox(height: 6),
            Wrap(spacing: 8, children: [
              for (final v in [
                ['Kore', 'Girl'],
                ['Aoede', 'Girl'],
                ['Puck', 'Boy'],
                ['Charon', 'Boy']
              ])
                ChoiceChip(
                    label: Text(v[0] + ' · ' + v[1]),
                    selected: gem == v[0],
                    onSelected: (_) async {
                      setState(() => gem = v[0]);
                      await p?.setString('gemVoice', v[0]);
                      await _test();
                    }),
            ]),
            SizedBox(height: 4),
            Text(
                'Gemini key chahiye (AI settings me ek baar Gemini chuno). Net zaroori. Fail ho to phone voice chalegi.',
                style: TextStyle(fontSize: 12, color: kMuted, height: 1.4)),
          ],
          SizedBox(height: 14),
          Text('Language', style: TextStyle(fontWeight: FontWeight.w600)),""")

open(f, 'w', encoding='utf-8').write(s)
print('natural voice OK')
