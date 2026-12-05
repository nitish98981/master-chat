p='lib/main.dart'
s=open(p).read()
def rep(s,a,b):
    assert s.count(a)==1,'anchor count!=1: '+a[:60]
    return s.replace(a,b)

s=rep(s,"if (v == 'gimg') Navigator.push(context, MaterialPageRoute(builder: (_) => GeminiImageScreen()));","if (v == 'gimg') Navigator.push(context, MaterialPageRoute(builder: (_) => GeminiImageScreen()));\n            if (v == 'gaud') Navigator.push(context, MaterialPageRoute(builder: (_) => AudioStudioScreen()));")
s=rep(s,"child: _MenuRow(Icons.palette_outlined, 'Gemini image')),","child: _MenuRow(Icons.palette_outlined, 'Gemini image')),\n            PopupMenuItem(\n                value: 'gaud',\n                child: _MenuRow(Icons.graphic_eq_rounded, 'Audio banao')),")

s+=r"""

Uint8List _studioWav(Uint8List pcm, int rate) {
  final n = pcm.length;
  final h = ByteData(44);
  void tag(int o, String t) {
    for (var i = 0; i < t.length; i++) {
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
  h.setUint32(24, rate, Endian.little);
  h.setUint32(28, rate * 2, Endian.little);
  h.setUint16(32, 2, Endian.little);
  h.setUint16(34, 16, Endian.little);
  tag(36, 'data');
  h.setUint32(40, n, Endian.little);
  final out = Uint8List(44 + n);
  out.setRange(0, 44, h.buffer.asUint8List());
  out.setRange(44, 44 + n, pcm);
  return out;
}

class AudioStudioScreen extends StatefulWidget {
  @override
  State<AudioStudioScreen> createState() => _AudioStudioScreenState();
}

class _AudioStudioScreenState extends State<AudioStudioScreen> {
  final tc = TextEditingController();
  final sc = TextEditingController();
  final mc = TextEditingController(text: 'gemini-3.1-flash-tts-preview');
  final ap = AudioPlayer();
  static const voices = ['Kore', 'Puck', 'Zephyr', 'Charon', 'Fenrir', 'Leda', 'Orus', 'Aoede'];
  String voice = 'Kore';
  Uint8List? wav;
  String note = '';
  bool busy = false;

  @override
  void dispose() {
    ap.dispose();
    super.dispose();
  }

  Future<void> _gen() async {
    final text = tc.text.trim();
    if (text.isEmpty || busy) return;
    if (text.length > 5000) {
      setState(() => note = 'Text bahut lamba hai (5000 akshar tak).');
      return;
    }
    final p = await SharedPreferences.getInstance();
    final key = p.getString('apiKey|${providers['Gemini']![0]}') ?? '';
    if (key.isEmpty) {
      setState(() => note = 'Pehle AI settings me Gemini ki key save karo.');
      return;
    }
    setState(() {
      busy = true;
      note = '';
      wav = null;
    });
    try {
      final style = sc.text.trim();
      final r = await http
          .post(
              Uri.parse(
                  'https://generativelanguage.googleapis.com/v1beta/models/${mc.text.trim()}:generateContent'),
              headers: {'Content-Type': 'application/json', 'x-goog-api-key': key},
              body: jsonEncode({
                'contents': [
                  {
                    'parts': [
                      {'text': style.isEmpty ? text : 'Say $style: $text'}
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
              }))
          .timeout(Duration(seconds: 90));
      final j = jsonDecode(utf8.decode(r.bodyBytes));
      if (r.statusCode != 200) {
        throw '${r.statusCode}: ${j['error'] != null ? j['error']['message'] : ''}';
      }
      Uint8List? raw;
      var rate = 24000;
      for (final part in (j['candidates'][0]['content']['parts'] as List)) {
        final d = part['inlineData'] ?? part['inline_data'];
        if (d != null) {
          raw = base64Decode('${d['data']}');
          final m = RegExp(r'rate=(\d+)').firstMatch('${d['mimeType'] ?? d['mime_type'] ?? ''}');
          if (m != null) rate = int.parse(m.group(1)!);
        }
      }
      final b = raw;
      if (b == null) throw 'Awaaz nahi mili (model ya voice galat?)';
      final isWav = b.length > 4 && b[0] == 0x52 && b[1] == 0x49 && b[2] == 0x46 && b[3] == 0x46;
      final out = isWav ? b : _studioWav(b, rate);
      setState(() => wav = out);
    } catch (e) {
      setState(() => note = 'Error: $e');
    }
    if (mounted) setState(() => busy = false);
  }

  Future<void> _play() async {
    final b = wav;
    if (b == null) return;
    try {
      final dir = await getTemporaryDirectory();
      final f = File('${dir.path}/studio_${DateTime.now().millisecondsSinceEpoch}.wav');
      await f.writeAsBytes(b);
      await ap.stop();
      await ap.play(DeviceFileSource(f.path));
    } catch (e) {
      setState(() => note = 'Play nahi hua: $e');
    }
  }

  Future<void> _saveAudio() async {
    final b = wav;
    if (b == null) return;
    try {
      final dir = await getExternalStorageDirectory();
      final f = File('${dir!.path}/audio_${DateTime.now().millisecondsSinceEpoch}.wav');
      await f.writeAsBytes(b);
      if (mounted) {
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text('Save: ${f.path}')));
      }
    } catch (e) {
      setState(() => note = 'Save nahi hua: $e');
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: kBg,
      appBar: AppBar(backgroundColor: kBg, title: Text('Audio banao')),
      body: ListView(padding: EdgeInsets.all(16), children: [
        TextField(
            controller: tc,
            minLines: 3,
            maxLines: 8,
            decoration: InputDecoration(hintText: 'Kya bolwana hai?')),
        TextField(
            controller: sc,
            decoration: InputDecoration(
                labelText: 'Style (optional)',
                helperText: 'jaise: slowly and calmly, ya cheerful')),
        SizedBox(height: 8),
        DropdownButton<String>(
          isExpanded: true,
          value: voice,
          items: voices.map((v) => DropdownMenuItem(value: v, child: Text(v))).toList(),
          onChanged: (v) {
            if (v != null) setState(() => voice = v);
          },
        ),
        TextField(controller: mc, decoration: InputDecoration(labelText: 'Model')),
        SizedBox(height: 10),
        FilledButton.icon(
            onPressed: busy ? null : _gen,
            icon: Icon(Icons.graphic_eq_rounded),
            label: Text(busy ? 'Ban rahi hai...' : 'Banao')),
        if (busy) Padding(padding: EdgeInsets.all(20), child: Center(child: CircularProgressIndicator())),
        if (note.isNotEmpty)
          Padding(
              padding: EdgeInsets.only(top: 12),
              child: SelectableText(note, style: TextStyle(fontSize: 13, color: kFaint))),
        if (wav != null)
          Wrap(children: [
            TextButton.icon(
                onPressed: _play,
                icon: Icon(Icons.play_arrow_rounded),
                label: Text('Sunao')),
            TextButton.icon(
                onPressed: () => ap.stop(),
                icon: Icon(Icons.stop_rounded),
                label: Text('Ruko')),
            TextButton.icon(
                onPressed: _saveAudio,
                icon: Icon(Icons.save_alt_rounded),
                label: Text('Phone me save karo')),
          ]),
      ]),
    );
  }
}
"""
open(p,'w').write(s)
print('patch28 OK')
