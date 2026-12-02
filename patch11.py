import sys
f = 'lib/main.dart'
s = open(f, encoding='utf-8').read()

def rep(old, new):
    global s
    if s.count(old) != 1:
        sys.exit('ANCHOR FAIL: ' + old[:60])
    s = s.replace(old, new)

rep("import 'package:webview_flutter/webview_flutter.dart';",
    "import 'package:webview_flutter/webview_flutter.dart';\nimport 'package:flutter_tts/flutter_tts.dart';")

rep("if (last) _iconBtn(Icons.refresh_rounded, 'Dobara banao', _regen, size: 16),",
    "_iconBtn(Icons.volume_up_rounded, 'Sunao', () => Speaker.toggle(m.text), size: 16),\n            if (last) _iconBtn(Icons.refresh_rounded, 'Dobara banao', _regen, size: 16),")

rep("            if (v == 'tavily') _tavilyKeyDialog(context);\n",
    "            if (v == 'tavily') _tavilyKeyDialog(context);\n            if (v == 'voice') showVoiceSettings(context);\n")

rep("            PopupMenuItem(\n                value: 'clear',",
    "            PopupMenuItem(\n                value: 'voice',\n                child: _MenuRow(Icons.record_voice_over_rounded, 'Awaaz settings')),\n            PopupMenuItem(\n                value: 'clear',")

s += r"""

class Speaker {
  static final FlutterTts _t = FlutterTts();
  static bool _init = false;
  static bool speaking = false;

  static Future<void> _setup() async {
    if (_init) return;
    _init = true;
    _t.setCompletionHandler(() => speaking = false);
    _t.setCancelHandler(() => speaking = false);
    _t.setErrorHandler((_) => speaking = false);
  }

  static String _clean(String s) {
    var t = s.replaceAll(RegExp(r'```[\s\S]*?```'), ' code block. ');
    t = t.replaceAll(RegExp(r'\[([^\]]*)\]\([^)]*\)'), r'$1');
    t = t.replaceAll(RegExp(r'https?://\S+'), ' link ');
    t = t.replaceAll(RegExp(r'[`*#_>|~]'), ' ');
    t = t.replaceAll(RegExp(r'[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}]', unicode: true), ' ');
    t = t.replaceAll(RegExp(r'\s+'), ' ').trim();
    if (t.length > 3800) t = t.substring(0, 3800);
    return t;
  }

  static Future<List<String>> voicesFor(String code) async {
    try {
      final v = await _t.getVoices;
      final out = <String>[];
      for (final e in (v as List)) {
        if (e is Map) {
          final loc = (e['locale'] ?? '').toString().replaceAll('_', '-');
          if (loc.toLowerCase() == code.toLowerCase()) {
            out.add((e['name'] ?? '').toString());
          }
        }
      }
      out.sort();
      return out;
    } catch (_) {
      return <String>[];
    }
  }

  static Future<void> _apply() async {
    final p = await SharedPreferences.getInstance();
    final lang = p.getString('ttsLang') ?? 'hinglish';
    final code = lang == 'hindi' ? 'hi-IN' : 'en-IN';
    await _t.setLanguage(code);
    final vn = p.getString('ttsVoice|$code') ?? '';
    if (vn.isNotEmpty) await _t.setVoice({'name': vn, 'locale': code});
    await _t.setSpeechRate(p.getDouble('ttsRate') ?? 0.5);
    await _t.setPitch(p.getDouble('ttsPitch') ?? 1.0);
  }

  static Future<void> stop() async {
    try {
      await _t.stop();
    } catch (_) {}
    speaking = false;
  }

  static Future<void> toggle(String text) async {
    await _setup();
    if (speaking) {
      await stop();
      return;
    }
    final c = _clean(text);
    if (c.isEmpty) return;
    try {
      await _apply();
      speaking = true;
      await _t.speak(c);
    } catch (_) {
      speaking = false;
    }
  }
}

void showVoiceSettings(BuildContext context) {
  showModalBottomSheet(
    context: context,
    isScrollControlled: true,
    builder: (_) => VoiceSheet(),
  );
}

class VoiceSheet extends StatefulWidget {
  @override
  State<VoiceSheet> createState() => _VoiceSheetState();
}

class _VoiceSheetState extends State<VoiceSheet> {
  String lang = 'hinglish';
  double pitch = 1.0;
  double rate = 0.5;
  String voice = '';
  List<String> voices = [];
  SharedPreferences? p;

  String get code => lang == 'hindi' ? 'hi-IN' : 'en-IN';

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    p = await SharedPreferences.getInstance();
    lang = p!.getString('ttsLang') ?? 'hinglish';
    pitch = p!.getDouble('ttsPitch') ?? 1.0;
    rate = p!.getDouble('ttsRate') ?? 0.5;
    await _loadVoices();
  }

  Future<void> _loadVoices() async {
    voice = p?.getString('ttsVoice|$code') ?? '';
    final vs = await Speaker.voicesFor(code);
    if (mounted) setState(() => voices = vs);
  }

  Future<void> _save() async {
    final q = p;
    if (q == null) return;
    await q.setString('ttsLang', lang);
    await q.setDouble('ttsPitch', pitch);
    await q.setDouble('ttsRate', rate);
    await q.setString('ttsVoice|$code', voice);
  }

  Future<void> _test() async {
    await _save();
    await Speaker.stop();
    await Speaker.toggle(lang == 'hindi'
        ? 'नमस्ते, मैं मास्टर चैट हूँ। आप कैसे हैं?'
        : 'Hello, main Master Chat hoon. Aap kaise ho?');
  }

  Widget _chip(String label, bool sel, VoidCallback onTap) => Padding(
        padding: EdgeInsets.only(right: 8),
        child: ChoiceChip(label: Text(label), selected: sel, onSelected: (_) => onTap()),
      );

  @override
  Widget build(BuildContext context) {
    return SafeArea(
      child: SingleChildScrollView(
        padding: EdgeInsets.fromLTRB(18, 16, 18, 18),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text('Awaaz settings',
              style: TextStyle(fontSize: 20, fontWeight: FontWeight.w700)),
          SizedBox(height: 14),
          Text('Language', style: TextStyle(fontWeight: FontWeight.w600)),
          SizedBox(height: 6),
          Row(children: [
            _chip('Hindi', lang == 'hindi', () async {
              setState(() => lang = 'hindi');
              await _save();
              _loadVoices();
            }),
            _chip('Hinglish', lang == 'hinglish', () async {
              setState(() => lang = 'hinglish');
              await _save();
              _loadVoices();
            }),
            _chip('English', lang == 'english', () async {
              setState(() => lang = 'english');
              await _save();
              _loadVoices();
            }),
          ]),
          SizedBox(height: 14),
          Text('Awaaz type', style: TextStyle(fontWeight: FontWeight.w600)),
          SizedBox(height: 6),
          Row(children: [
            _chip('Boy (bhari)', pitch < 0.9, () => setState(() => pitch = 0.75)),
            _chip('Normal', pitch >= 0.9 && pitch <= 1.1, () => setState(() => pitch = 1.0)),
            _chip('Girl (patli)', pitch > 1.1, () => setState(() => pitch = 1.25)),
          ]),
          SizedBox(height: 10),
          Text('Speed', style: TextStyle(fontWeight: FontWeight.w600)),
          Slider(
              value: rate,
              min: 0.25,
              max: 0.8,
              onChanged: (v) => setState(() => rate = v)),
          SizedBox(height: 4),
          Text('Voice chuno (tap = test)',
              style: TextStyle(fontWeight: FontWeight.w600)),
          if (voices.isEmpty)
            Padding(
              padding: EdgeInsets.symmetric(vertical: 8),
              child: Text(
                  'Is language ki koi voice nahi mili. Phone ki Settings > Text-to-speech me Google TTS ki voice download karo.',
                  style: TextStyle(fontSize: 12.5, color: kMuted, height: 1.4)),
            )
          else
            for (final v in voices.take(10))
              ListTile(
                dense: true,
                contentPadding: EdgeInsets.zero,
                title: Text(v, style: TextStyle(fontSize: 14)),
                trailing: v == voice ? Icon(Icons.check_rounded, color: kCode) : null,
                onTap: () async {
                  setState(() => voice = v);
                  await _test();
                },
              ),
          SizedBox(height: 10),
          Row(children: [
            FilledButton(onPressed: _test, child: Text('Test sunao')),
            SizedBox(width: 10),
            TextButton(
                onPressed: () async {
                  await _save();
                  if (context.mounted) Navigator.pop(context);
                },
                child: Text('Save')),
          ]),
        ]),
      ),
    );
  }
}
"""
open(f, 'w', encoding='utf-8').write(s)
print('voice OK')
