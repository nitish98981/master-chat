import re
p='lib/main.dart'
s=open(p).read()
def rep(s,a,b):
    assert s.count(a)==1,'anchor count!=1: '+a[:60]
    return s.replace(a,b)
def rep_re(s,pat,b,what):
    n=len(re.findall(pat,s))
    assert n==1,'regex anchor count!=1 (%d): %s'%(n,what)
    return re.sub(pat,lambda m:b,s)

s=rep(s,"if ((text.isEmpty && _att.isEmpty) || busy) return;","if ((text.isEmpty && _att.isEmpty) || busy) return;\n    if (_imgMode && text.isNotEmpty) {\n      ctrl.clear();\n      await _chatImage(text);\n      return;\n    }")

s=rep(s,"MsgView(m.text, streaming: streaming, accent: _ac),","_asstBody(m.text, streaming),")

s=rep(s,"hintText: coding ? 'Kya banana hai?' : 'Kuch bhi poocho',","hintText: _imgMode ? 'Image: kya banana hai?' : (coding ? 'Kya banana hai?' : 'Kuch bhi poocho'),")

s=rep_re(s,r"ListTile\(\s*leading: Icon\(Icons\.photo_outlined\),","ListTile(\n              leading: Icon(_imgMode ? Icons.image : Icons.image_outlined),\n              title: Text(_imgMode ? 'Image mode: ON (band karo)' : 'Image mode ON karo'),\n              onTap: () => Navigator.pop(ctx, 'imgmode')),\n          ListTile(\n              leading: Icon(Icons.tune_rounded),\n              title: Text('Image engine badlo'),\n              onTap: () => Navigator.pop(ctx, 'imgeng')),\n          ListTile(\n              leading: Icon(Icons.photo_outlined),","attach sheet")
s=rep(s,"if (v == 'photo') await _pickPhoto(false);","if (v == 'imgmode') {\n      setState(() => _imgMode = !_imgMode);\n      if (mounted) _toast(context, _imgMode ? 'Image mode ON: ab jo likhoge uski image banegi' : 'Image mode OFF');\n    }\n    if (v == 'imgeng') await _pickImgEngine();\n    if (v == 'photo') await _pickPhoto(false);")

s=rep(s,"if (m['role'] != 'user' || !re.hasMatch(t)) return <String, dynamic>{...m};","if (m['role'] == 'assistant' && t.contains('[[gen:')) {\n        return <String, dynamic>{\n          'role': 'assistant',\n          'content': t.replaceAll(RegExp(r'\\[\\[gen:[^\\]]+\\]\\]'), '(image banayi gayi)')\n        };\n      }\n      if (m['role'] != 'user' || !re.hasMatch(t)) return <String, dynamic>{...m};")

METHODS=r"""bool _imgMode = false;

  Future<void> _pickImgEngine() async {
    final p = await SharedPreferences.getInstance();
    final cur = p.getString('imgEngine') ?? 'pollinations';
    if (!mounted) return;
    final v = await showDialog<String>(
      context: context,
      builder: (ctx) => SimpleDialog(
        title: Text('Image engine'),
        children: [
          SimpleDialogOption(
              onPressed: () => Navigator.pop(ctx, 'pollinations'),
              child: Text('${cur == 'pollinations' ? '● ' : '○ '}Pollinations (free, watermark)')),
          SimpleDialogOption(
              onPressed: () => Navigator.pop(ctx, 'gemini'),
              child: Text('${cur == 'gemini' ? '● ' : '○ '}Gemini (billing chahiye)')),
        ],
      ),
    );
    if (v == null) return;
    await p.setString('imgEngine', v);
    if (mounted) _toast(context, 'Image engine: $v');
  }

  Future<void> _chatImage(String prompt) async {
    final reply = Msg('assistant', '');
    setState(() {
      msgs.add(Msg('user', prompt));
      msgs.add(reply);
      busy = true;
      if (!chats.contains(cur)) chats.insert(0, cur);
      if (cur.title == 'Nayi chat') {
        cur.title = prompt.length > 30 ? prompt.substring(0, 30) : prompt;
      }
    });
    _down(force: true);
    try {
      final p = await SharedPreferences.getInstance();
      final eng = p.getString('imgEngine') ?? 'pollinations';
      Uint8List? bytes;
      if (eng == 'gemini') {
        final key = p.getString('apiKey|${providers['Gemini']![0]}') ?? '';
        if (key.isEmpty) throw 'Gemini key save nahi hai (AI settings)';
        final r = await http
            .post(
                Uri.parse(
                    'https://generativelanguage.googleapis.com/v1beta/models/gemini-nano-banana-2.1:generateContent'),
                headers: {'x-goog-api-key': key, 'Content-Type': 'application/json'},
                body: jsonEncode({
                  'contents': [
                    {
                      'parts': [
                        {'text': prompt}
                      ]
                    }
                  ],
                  'generationConfig': {
                    'responseModalities': ['TEXT', 'IMAGE']
                  },
                }))
            .timeout(Duration(seconds: 120));
        final j = jsonDecode(utf8.decode(r.bodyBytes));
        if (r.statusCode != 200) {
          throw '${r.statusCode}: ${j['error'] != null ? j['error']['message'] : ''}';
        }
        for (final part in (j['candidates'][0]['content']['parts'] as List)) {
          final d = part['inlineData'] ?? part['inline_data'];
          if (d != null) bytes = base64Decode('${d['data']}');
        }
        if (bytes == null) throw 'Gemini ne image nahi di (safety block?)';
      } else {
        final seed = DateTime.now().millisecondsSinceEpoch % 1000000;
        final r = await http
            .get(Uri.parse(
                'https://image.pollinations.ai/prompt/${Uri.encodeComponent(prompt)}?width=1024&height=1024&nologo=true&model=flux&seed=$seed'))
            .timeout(Duration(seconds: 90));
        if (r.statusCode != 200 || r.bodyBytes.isEmpty) {
          throw 'Pollinations ${r.statusCode} (15 second ruk ke dobara try karo)';
        }
        bytes = r.bodyBytes;
      }
      final b = bytes!;
      final png = b.length > 3 && b[0] == 0x89 && b[1] == 0x50;
      final dir = await getApplicationDocumentsDirectory();
      final f = File('${dir.path}/gen_${DateTime.now().millisecondsSinceEpoch}.${png ? 'png' : 'jpg'}');
      await f.writeAsBytes(b);
      if (mounted) setState(() => reply.text = '[[gen:${f.path}]]');
    } catch (e) {
      if (mounted) setState(() => reply.text = '⚠️ Image nahi bani: $e');
    }
    if (mounted) setState(() => busy = false);
    _saveHistory();
    _down();
  }

  Widget _asstBody(String text, bool streaming) {
    final re = RegExp(r'\[\[gen:([^\]]+)\]\]');
    final ms = re.allMatches(text).toList();
    if (ms.isEmpty) return MsgView(text, streaming: streaming, accent: _ac);
    final rest = text.replaceAll(re, '').trim();
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      for (final x in ms)
        Padding(
          padding: EdgeInsets.only(bottom: 8),
          child: GestureDetector(
            onTap: () => _viewImg(x.group(1)!),
            child: ClipRRect(
              borderRadius: BorderRadius.circular(14),
              child: Image.file(File(x.group(1)!),
                  width: 280,
                  fit: BoxFit.cover,
                  errorBuilder: (c, e, st) =>
                      Padding(padding: EdgeInsets.all(8), child: Text('Image file nahi mili'))),
            ),
          ),
        ),
      if (rest.isNotEmpty) MsgView(rest, streaming: streaming, accent: _ac),
    ]);
  }

  void _viewImg(String path) {
    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (ctx) => Scaffold(
          backgroundColor: Colors.black,
          appBar: AppBar(
            backgroundColor: Colors.black,
            foregroundColor: Colors.white,
            actions: [
              IconButton(
                icon: Icon(Icons.save_alt_rounded),
                onPressed: () async {
                  try {
                    final d = await getExternalStorageDirectory();
                    final out = File('${d!.path}/${path.split('/').last}');
                    await File(path).copy(out.path);
                    if (ctx.mounted) {
                      ScaffoldMessenger.of(ctx)
                          .showSnackBar(SnackBar(content: Text('Save: ${out.path}')));
                    }
                  } catch (e) {
                    if (ctx.mounted) {
                      ScaffoldMessenger.of(ctx)
                          .showSnackBar(SnackBar(content: Text('Save nahi hua: $e')));
                    }
                  }
                },
              ),
            ],
          ),
          body: Center(child: InteractiveViewer(child: Image.file(File(path)))),
        ),
      ),
    );
  }

  Future<void> _toggleAuto() async {"""
s=rep(s,"Future<void> _toggleAuto() async {",METHODS)
open(p,'w').write(s)
print('patch31 OK')
