import sys
f = 'lib/main.dart'
s = open(f, encoding='utf-8').read()

def rep(old, new):
    global s
    if s.count(old) != 1:
        sys.exit('ANCHOR FAIL: ' + old[:60])
    s = s.replace(old, new)

rep("import 'package:flutter_tts/flutter_tts.dart';",
    "import 'package:flutter_tts/flutter_tts.dart';\nimport 'package:speech_to_text/speech_to_text.dart' as stt;")

rep("  static Future<void> stop() async {", r"""  static Future<void> say(String text) async {
    await _setup();
    final c = _clean(text);
    if (c.isEmpty) return;
    try {
      await _apply();
      if (RegExp(r'[\u0900-\u097F]').hasMatch(c)) {
        await _t.setLanguage('hi-IN');
        final p = await SharedPreferences.getInstance();
        final vn = p.getString('ttsVoice|hi-IN') ?? '';
        if (vn.isNotEmpty) await _t.setVoice({'name': vn, 'locale': 'hi-IN'});
      }
      await _t.awaitSpeakCompletion(true);
      speaking = true;
      await _t.speak(c);
    } catch (_) {}
    speaking = false;
  }

  static Future<void> stop() async {""")

rep("  Future<void> _send() async {", r"""  Future<String> _voiceAsk(String text) async {
    ctrl.text = text;
    await _send();
    var n = 0;
    while (busy && n < 600) {
      await Future.delayed(Duration(milliseconds: 200));
      n++;
    }
    if (msgs.isEmpty) return '';
    return msgs.last.role == 'assistant' ? msgs.last.text : '';
  }

  Widget _micButton() => GestureDetector(
        onTap: () {
          if (apiKey.isEmpty) {
            _settings();
            return;
          }
          Navigator.of(context).push(
              MaterialPageRoute(builder: (_) => VoiceScreen(ask: _voiceAsk)));
        },
        child: Container(
          width: 44,
          height: 44,
          decoration: BoxDecoration(
              color: _ac, borderRadius: BorderRadius.circular(15)),
          child: Icon(Icons.graphic_eq_rounded, size: 23, color: kBg),
        ),
      );

  Future<void> _send() async {""")

rep("  Widget _sendButton() => GestureDetector(", r"""  Widget _sendButton() => ValueListenableBuilder<TextEditingValue>(
        valueListenable: ctrl,
        builder: (c, v, _) =>
            (v.text.trim().isEmpty && !busy) ? _micButton() : _sendButton2(),
      );

  Widget _sendButton2() => GestureDetector(""")

s += r"""

class VoiceScreen extends StatefulWidget {
  final Future<String> Function(String) ask;
  VoiceScreen({required this.ask});
  @override
  State<VoiceScreen> createState() => _VoiceScreenState();
}

class _VoiceScreenState extends State<VoiceScreen>
    with SingleTickerProviderStateMixin {
  final stt.SpeechToText _stt = stt.SpeechToText();
  late AnimationController _anim;
  String mode = 'idle';
  String heard = '';
  String note = 'Orb pe tap karke bolo';
  bool hindi = true;
  bool closed = false;
  bool ok = false;
  bool handled = false;
  int empties = 0;
  int session = 0;

  @override
  void initState() {
    super.initState();
    _anim = AnimationController(vsync: this, duration: Duration(seconds: 2))
      ..repeat(reverse: true);
    _init();
  }

  @override
  void dispose() {
    closed = true;
    try {
      _stt.cancel();
    } catch (_) {}
    Speaker.stop();
    _anim.dispose();
    super.dispose();
  }

  Future<void> _init() async {
    final p = await SharedPreferences.getInstance();
    hindi = (p.getString('micLang') ?? 'hi') == 'hi';
    try {
      ok = await _stt.initialize(
        onError: (e) {},
        onStatus: (st) {
          final sid = session;
          if ((st == 'done' || st == 'notListening') &&
              mode == 'listen' &&
              !handled) {
            Future.delayed(Duration(milliseconds: 300), () {
              if (sid == session && mode == 'listen' && !handled && mounted && !closed) {
                _gotText(heard);
              }
            });
          }
        },
      );
    } catch (_) {
      ok = false;
    }
    if (!mounted) return;
    if (!ok) {
      setState(() => note =
          'Mic ya speech service nahi mili. Mic permission aur Google app check karo.');
      return;
    }
    _listen();
  }

  Future<void> _listen() async {
    if (closed || !mounted || !ok) return;
    session++;
    handled = false;
    setState(() {
      mode = 'listen';
      heard = '';
      note = 'Sun raha hoon...';
    });
    try {
      await _stt.listen(
        localeId: hindi ? 'hi_IN' : 'en_IN',
        listenFor: Duration(seconds: 30),
        pauseFor: Duration(seconds: 3),
        onResult: (r) {
          if (closed || !mounted) return;
          setState(() => heard = r.recognizedWords);
          if (r.finalResult && !handled) _gotText(r.recognizedWords);
        },
      );
    } catch (_) {
      if (mounted) {
        setState(() {
          mode = 'idle';
          note = 'Mic start nahi hua';
        });
      }
    }
  }

  Future<void> _gotText(String t) async {
    if (handled) return;
    handled = true;
    t = t.trim();
    if (t.isEmpty) {
      empties++;
      if (empties >= 3) {
        if (mounted) {
          setState(() {
            mode = 'idle';
            note = 'Orb pe tap karke bolo';
          });
        }
      } else {
        _listen();
      }
      return;
    }
    empties = 0;
    setState(() {
      mode = 'think';
      note = 'Soch raha hoon...';
    });
    var reply = '';
    try {
      reply = await widget.ask(t);
    } catch (_) {}
    if (closed || !mounted) return;
    if (reply.trim().isEmpty) {
      setState(() {
        mode = 'idle';
        note = 'Jawab nahi aaya. Tap karke dobara bolo';
      });
      return;
    }
    setState(() {
      mode = 'speak';
      note = 'Bol raha hoon... (tap = chup)';
    });
    await Speaker.say(reply);
    if (closed || !mounted) return;
    _listen();
  }

  Future<void> _tap() async {
    if (mode == 'speak') {
      await Speaker.stop();
    } else if (mode == 'listen') {
      await _stt.stop();
    } else if (mode == 'idle') {
      empties = 0;
      _listen();
    }
  }

  Future<void> _setLang(bool h) async {
    final p = await SharedPreferences.getInstance();
    await p.setString('micLang', h ? 'hi' : 'en');
    setState(() => hindi = h);
    if (mode == 'listen') {
      handled = true;
      try {
        await _stt.cancel();
      } catch (_) {}
      _listen();
    }
  }

  Widget _orb() {
    return AnimatedBuilder(
      animation: _anim,
      builder: (c, _) {
        final t = _anim.value;
        final base = mode == 'listen' ? 170.0 : (mode == 'speak' ? 160.0 : 140.0);
        final amp = mode == 'idle' ? 4.0 : 16.0;
        final size = base + amp * t;
        return Stack(alignment: Alignment.center, children: [
          Container(
              width: size * 1.6,
              height: size * 1.6,
              decoration: BoxDecoration(
                  shape: BoxShape.circle, color: Color(0x1A4DA3FF))),
          Container(
              width: size * 1.3,
              height: size * 1.3,
              decoration: BoxDecoration(
                  shape: BoxShape.circle, color: Color(0x334DA3FF))),
          Container(
            width: size,
            height: size,
            decoration: BoxDecoration(
              shape: BoxShape.circle,
              gradient: RadialGradient(
                  colors: [Color(0xFFBFE0FF), Color(0xFF4DA3FF), Color(0xFF1F5FD6)],
                  stops: [0.0, 0.55, 1.0]),
              boxShadow: [BoxShadow(color: Color(0x884DA3FF), blurRadius: 40)],
            ),
          ),
        ]);
      },
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Color(0xFF0B1220),
      body: SafeArea(
        child: Column(children: [
          Padding(
            padding: EdgeInsets.fromLTRB(6, 6, 14, 0),
            child: Row(children: [
              IconButton(
                  icon: Icon(Icons.close_rounded, color: Colors.white70),
                  onPressed: () => Navigator.pop(context)),
              Spacer(),
              ChoiceChip(
                  label: Text('हिं'),
                  selected: hindi,
                  onSelected: (_) => _setLang(true)),
              SizedBox(width: 8),
              ChoiceChip(
                  label: Text('EN'),
                  selected: !hindi,
                  onSelected: (_) => _setLang(false)),
            ]),
          ),
          Expanded(
            child: Center(
              child: GestureDetector(onTap: _tap, child: _orb()),
            ),
          ),
          Padding(
            padding: EdgeInsets.fromLTRB(24, 0, 24, 8),
            child: Text(note,
                textAlign: TextAlign.center,
                style: TextStyle(color: Colors.white70, fontSize: 15)),
          ),
          Padding(
            padding: EdgeInsets.fromLTRB(24, 0, 24, 36),
            child: SizedBox(
              height: 60,
              child: Text(heard,
                  textAlign: TextAlign.center,
                  maxLines: 3,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(color: Colors.white, fontSize: 17)),
            ),
          ),
        ]),
      ),
    );
  }
}
"""
open(f, 'w', encoding='utf-8').write(s)
print('voice mode OK')
