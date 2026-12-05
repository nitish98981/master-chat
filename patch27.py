p='lib/main.dart'
s=open(p).read()
def rep(s,a,b):
    assert s.count(a)==1,'anchor count!=1: '+a[:60]
    return s.replace(a,b)
def rep_opt(s,a,b,what):
    if s.count(a)==1:
        return s.replace(a,b)
    print('SKIP (optional):',what)
    return s

s=rep(s,"req.body = jsonEncode({'model': c[2], 'stream': true, 'messages': out0});",r"""final tp = await SharedPreferences.getInstance();
        final body = <String, dynamic>{'model': c[2], 'stream': true, 'messages': out0};
        final eff = _thinkEffort(c[0], c[2], tp.getString('think') ?? 'default');
        if (eff != null) body['reasoning_effort'] = eff;
        req.body = jsonEncode(body);""")

A="final pl = ctx ? await _pluginCtx() : '';"
B="final pc = ctx ? _projCtx() : null;"
if s.count(A)==1:
    s=s.replace(A,"final pl0 = ctx ? await _pluginCtx() : '';\n    final ml = ctx ? await _memCtx() : '';\n    final pl = [if (pl0.isNotEmpty) pl0, if (ml.isNotEmpty) ml].join('\\n\\n');")
elif s.count(B)==1:
    s=s.replace(B,"final pc0 = ctx ? _projCtx() : null;\n    final ml = ctx ? await _memCtx() : '';\n    final pc = (pc0 == null && ml.isEmpty)\n        ? null\n        : [if (pc0 != null) pc0, if (ml.isNotEmpty) ml].join('\\n\\n');")
else:
    raise AssertionError('call() context anchor not found')

METHODS=r"""String? _thinkEffort(String url, String model, String level) {
    if (level == 'default') return null;
    final m = model.toLowerCase();
    final gem = url.contains('generativelanguage.googleapis.com') &&
        (m.contains('gemini-2.5') || m.contains('gemini-3') || m.contains('gemini-4'));
    final oss = m.contains('gpt-oss') && url.contains('groq.com');
    if (!gem && !oss) return null;
    switch (level) {
      case 'fast':
        return gem ? 'minimal' : 'low';
      case 'low':
        return 'low';
      case 'medium':
        return 'medium';
      case 'high':
        return 'high';
      case 'ultra':
        return 'high';
      case 'max':
        return (gem && m.contains('gemini-4-hydrogen')) ? 'xhigh' : 'high';
    }
    return null;
  }

  Future<void> _pickThink() async {
    final p = await SharedPreferences.getInstance();
    final cur = p.getString('think') ?? 'default';
    const opts = [
      ['default', 'Default (model ka apna)'],
      ['fast', 'Fast'],
      ['low', 'Low'],
      ['medium', 'Medium'],
      ['high', 'High'],
      ['ultra', 'Ultra'],
      ['max', 'Max'],
    ];
    if (!mounted) return;
    final v = await showDialog<String>(
      context: context,
      builder: (ctx) => SimpleDialog(
        title: Text('Thinking level'),
        children: [
          for (final o in opts)
            SimpleDialogOption(
              onPressed: () => Navigator.pop(ctx, o[0]),
              child: Row(children: [
                Icon(cur == o[0] ? Icons.radio_button_checked : Icons.radio_button_off,
                    size: 18),
                SizedBox(width: 10),
                Text(o[1]),
              ]),
            ),
          Padding(
            padding: EdgeInsets.fromLTRB(24, 8, 24, 12),
            child: Text(
                'Sirf Gemini (2.5/3/4) aur Groq ke gpt-oss pe asar karta hai. Ultra aur Max asal me High hi hain (Max sirf gemini-4-hydrogen pe xhigh deta hai). Zyada level = zyada tokens aur der.',
                style: TextStyle(fontSize: 12, color: kFaint, height: 1.4)),
          ),
        ],
      ),
    );
    if (v == null) return;
    await p.setString('think', v);
    if (mounted) _toast(context, 'Thinking: $v');
  }

  Future<String> _memCtx() async {
    try {
      final p = await SharedPreferences.getInstance();
      final raw = p.getString('memories');
      if (raw == null) return '';
      final b = StringBuffer();
      for (final e in jsonDecode(raw) as List) {
        if (e['on'] == true) b.writeln('[Saved memory: ${e['title']}]\n${e['content']}\n');
      }
      var t = b.toString().trim();
      if (t.length > 6000) t = t.substring(0, 6000);
      return t.isEmpty ? '' : 'Notes the user saved from earlier chats (use as context only):\n$t';
    } catch (_) {
      return '';
    }
  }

  Future<void> _saveMemory() async {
    if (msgs.isEmpty || busy) {
      _toast(context, 'Pehle kuch chat karo');
      return;
    }
    _toast(context, 'Memory bana raha hoon...');
    final chat = msgs.map((m) => '${m.role}: ${m.text}').join('\n');
    final clipped = chat.length > 14000 ? chat.substring(chat.length - 14000) : chat;
    var sum = '';
    try {
      sum = await _call([
        {
          'role': 'system',
          'content':
              'Summarize this chat as a memory note so the conversation can be continued later. Keep: goal, decisions, important facts, file names, code state, open tasks, next steps. Max 300 words. Write in the same language the user used.'
        },
        {'role': 'user', 'content': clipped},
      ], ctx: false, respectStop: false);
    } catch (e) {
      if (mounted) _toast(context, 'Memory nahi bani: $e');
      return;
    }
    if (!mounted) return;
    final first = msgs.firstWhere((m) => m.role == 'user', orElse: () => msgs.first).text;
    final t = TextEditingController(
        text: first.length > 40 ? first.substring(0, 40) : first);
    final c = TextEditingController(text: sum.trim());
    final ok = await showDialog<bool>(
      context: context,
      builder: (_) => AlertDialog(
        title: Text('Memory save karein?'),
        content: SingleChildScrollView(
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            TextField(controller: t, decoration: InputDecoration(labelText: 'Naam')),
            TextField(
                controller: c,
                minLines: 5,
                maxLines: 12,
                decoration: InputDecoration(labelText: 'Kya yaad rakhna hai')),
          ]),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: Text('Cancel')),
          FilledButton(onPressed: () => Navigator.pop(context, true), child: Text('Save')),
        ],
      ),
    );
    if (ok != true || c.text.trim().isEmpty) return;
    final p = await SharedPreferences.getInstance();
    final list = <dynamic>[];
    try {
      list.addAll(jsonDecode(p.getString('memories') ?? '[]') as List);
    } catch (_) {}
    list.insert(0, {
      'id': '${DateTime.now().millisecondsSinceEpoch}',
      'title': t.text.trim().isEmpty ? 'Memory' : t.text.trim(),
      'content': c.text.trim(),
      'on': false,
    });
    await p.setString('memories', jsonEncode(list));
    if (mounted) _toast(context, 'Memory me save ho gaya (menu me Memory)');
  }

  void _continueMemory(Map<String, dynamic> m) {
    _newChat();
    Future.delayed(Duration(milliseconds: 300), () {
      if (mounted) {
        ctrl.text =
            'Memory "${m['title']}" se continue karo. Pehle 2 line me batao ki abhi tak kya hua aur agla step kya hai.';
      }
    });
  }

  Future<void> _toggleAuto() async {"""
s=rep(s,"Future<void> _toggleAuto() async {",METHODS)

s=rep(s,"if (v == 'auto') _toggleAuto();","if (v == 'auto') _toggleAuto();\n            if (v == 'think') _pickThink();\n            if (v == 'memsave') _saveMemory();\n            if (v == 'mem') Navigator.push(context, MaterialPageRoute(builder: (_) => MemoryScreen(_continueMemory)));\n            if (v == 'gimg') Navigator.push(context, MaterialPageRoute(builder: (_) => GeminiImageScreen()));")
s=rep(s,"child: _MenuRow(Icons.auto_awesome_rounded, 'Auto model ON/OFF')),","child: _MenuRow(Icons.auto_awesome_rounded, 'Auto model ON/OFF')),\n            PopupMenuItem(\n                value: 'think',\n                child: _MenuRow(Icons.psychology_outlined, 'Thinking level')),\n            PopupMenuItem(\n                value: 'memsave',\n                child: _MenuRow(Icons.bookmark_add_outlined, 'Is chat ko Memory me save karo')),\n            PopupMenuItem(\n                value: 'mem',\n                child: _MenuRow(Icons.bookmarks_outlined, 'Memory')),\n            PopupMenuItem(\n                value: 'gimg',\n                child: _MenuRow(Icons.palette_outlined, 'Gemini image')),")

s=rep_opt(s,"final text = ctrl.text.trim();\n    if (text.isEmpty || busy) return;","final text = ctrl.text.trim();\n    if (text.isEmpty || busy) return;\n    if (text == '/save') {\n      ctrl.clear();\n      _saveMemory();\n      return;\n    }","/save command (menu se save karna phir bhi chalega)")

s+=r"""

class MemoryScreen extends StatefulWidget {
  final void Function(Map<String, dynamic>) onContinue;
  MemoryScreen(this.onContinue);
  @override
  State<MemoryScreen> createState() => _MemoryScreenState();
}

class _MemoryScreenState extends State<MemoryScreen> {
  List<Map<String, dynamic>> items = [];

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final p = await SharedPreferences.getInstance();
    final out = <Map<String, dynamic>>[];
    try {
      for (final e in jsonDecode(p.getString('memories') ?? '[]') as List) {
        out.add(<String, dynamic>{
          'id': '${e['id']}',
          'title': '${e['title']}',
          'content': '${e['content']}',
          'on': e['on'] == true
        });
      }
    } catch (_) {}
    if (mounted) setState(() => items = out);
  }

  Future<void> _save() async {
    final p = await SharedPreferences.getInstance();
    await p.setString('memories', jsonEncode(items));
  }

  Future<void> _edit(int? i) async {
    final t = TextEditingController(text: i == null ? '' : '${items[i]['title']}');
    final c = TextEditingController(text: i == null ? '' : '${items[i]['content']}');
    final ok = await showDialog<bool>(
      context: context,
      builder: (_) => AlertDialog(
        title: Text(i == null ? 'Memory add' : 'Memory edit'),
        content: SingleChildScrollView(
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            TextField(controller: t, decoration: InputDecoration(labelText: 'Naam')),
            TextField(
                controller: c,
                minLines: 5,
                maxLines: 12,
                decoration: InputDecoration(labelText: 'Yaad rakhna hai')),
          ]),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: Text('Cancel')),
          FilledButton(onPressed: () => Navigator.pop(context, true), child: Text('Save')),
        ],
      ),
    );
    if (ok != true || t.text.trim().isEmpty || c.text.trim().isEmpty) return;
    setState(() {
      if (i == null) {
        items.insert(0, <String, dynamic>{
          'id': '${DateTime.now().millisecondsSinceEpoch}',
          'title': t.text.trim(),
          'content': c.text.trim(),
          'on': false
        });
      } else {
        items[i]['title'] = t.text.trim();
        items[i]['content'] = c.text.trim();
      }
    });
    await _save();
  }

  Future<void> _del(int i) async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (_) => AlertDialog(
        title: Text('Memory delete karein?'),
        content: Text('${items[i]['title']}'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: Text('Nahi')),
          FilledButton(onPressed: () => Navigator.pop(context, true), child: Text('Haan')),
        ],
      ),
    );
    if (ok != true) return;
    setState(() => items.removeAt(i));
    await _save();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: kBg,
      appBar: AppBar(
        backgroundColor: kBg,
        title: Text('Memory'),
        actions: [IconButton(onPressed: () => _edit(null), icon: Icon(Icons.add_rounded))],
      ),
      body: items.isEmpty
          ? Padding(
              padding: EdgeInsets.all(24),
              child: Text(
                  'Abhi koi memory nahi. Chat me menu se "Is chat ko Memory me save karo" dabao ya chat box me /save likho.',
                  style: TextStyle(color: kFaint, height: 1.5)))
          : ListView.builder(
              itemCount: items.length,
              itemBuilder: (_, i) => ListTile(
                title: Text('${items[i]['title']}'),
                subtitle: Text('${items[i]['content']}',
                    maxLines: 2, overflow: TextOverflow.ellipsis),
                onTap: () => _edit(i),
                trailing: Row(mainAxisSize: MainAxisSize.min, children: [
                  Switch(
                      value: items[i]['on'] == true,
                      onChanged: (v) async {
                        setState(() => items[i]['on'] = v);
                        await _save();
                      }),
                  PopupMenuButton<String>(
                    onSelected: (v) async {
                      if (v == 'cont') {
                        setState(() => items[i]['on'] = true);
                        await _save();
                        final m = Map<String, dynamic>.from(items[i]);
                        if (mounted) Navigator.pop(context);
                        widget.onContinue(m);
                      }
                      if (v == 'del') _del(i);
                    },
                    itemBuilder: (_) => [
                      PopupMenuItem(value: 'cont', child: Text('Isse continue karo')),
                      PopupMenuItem(value: 'del', child: Text('Delete')),
                    ],
                  ),
                ]),
              ),
            ),
    );
  }
}

class GeminiImageScreen extends StatefulWidget {
  @override
  State<GeminiImageScreen> createState() => _GeminiImageScreenState();
}

class _GeminiImageScreenState extends State<GeminiImageScreen> {
  final pc = TextEditingController();
  final mc = TextEditingController(text: 'gemini-nano-banana-2.1');
  Uint8List? img;
  String mime = 'image/png';
  String note = '';
  bool busy = false;

  Future<void> _gen() async {
    final prompt = pc.text.trim();
    if (prompt.isEmpty || busy) return;
    final p = await SharedPreferences.getInstance();
    final key = p.getString('apiKey|${providers['Gemini']![0]}') ?? '';
    if (key.isEmpty) {
      setState(() => note = 'Pehle AI settings me Gemini ki key save karo.');
      return;
    }
    setState(() {
      busy = true;
      note = '';
      img = null;
    });
    try {
      final r = await http
          .post(
              Uri.parse(
                  'https://generativelanguage.googleapis.com/v1beta/models/${mc.text.trim()}:generateContent'),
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
      Uint8List? out;
      var txt = '';
      var mt = 'image/png';
      for (final part in (j['candidates'][0]['content']['parts'] as List)) {
        final d = part['inlineData'] ?? part['inline_data'];
        if (d != null) {
          out = base64Decode('${d['data']}');
          mt = '${d['mimeType'] ?? d['mime_type'] ?? 'image/png'}';
        } else if (part['text'] != null) {
          txt += '${part['text']}';
        }
      }
      setState(() {
        img = out;
        mime = mt;
        note = out == null ? 'Image nahi mili. ${txt.isEmpty ? '(safety block ya model galat)' : txt}' : txt;
      });
    } catch (e) {
      setState(() => note = 'Error: $e');
    }
    if (mounted) setState(() => busy = false);
  }

  Future<void> _saveImg() async {
    final b = img;
    if (b == null) return;
    try {
      final dir = await getExternalStorageDirectory();
      final ext = mime.contains('jpeg') ? 'jpg' : 'png';
      final f = File('${dir!.path}/img_${DateTime.now().millisecondsSinceEpoch}.$ext');
      await f.writeAsBytes(b);
      if (mounted) {
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text('Save: ${f.path}')));
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text('Save nahi hua: $e')));
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: kBg,
      appBar: AppBar(backgroundColor: kBg, title: Text('Gemini image')),
      body: ListView(padding: EdgeInsets.all(16), children: [
        TextField(
            controller: pc,
            minLines: 2,
            maxLines: 5,
            decoration: InputDecoration(hintText: 'Kya banana hai?')),
        TextField(
            controller: mc,
            decoration: InputDecoration(
                labelText: 'Model',
                helperText: 'Dusre: gemini-3.1-flash-image, gemini-3-pro-image')),
        SizedBox(height: 10),
        FilledButton.icon(
            onPressed: busy ? null : _gen,
            icon: Icon(Icons.auto_awesome_rounded),
            label: Text(busy ? 'Ban rahi hai...' : 'Banao')),
        if (busy) Padding(padding: EdgeInsets.all(20), child: Center(child: CircularProgressIndicator())),
        if (note.isNotEmpty)
          Padding(
              padding: EdgeInsets.only(top: 12),
              child: SelectableText(note, style: TextStyle(fontSize: 13, color: kFaint))),
        if (img != null) ...[
          SizedBox(height: 12),
          ClipRRect(borderRadius: BorderRadius.circular(14), child: Image.memory(img!)),
          TextButton.icon(
              onPressed: _saveImg,
              icon: Icon(Icons.save_alt_rounded),
              label: Text('Phone me save karo')),
        ],
      ]),
    );
  }
}
"""
open(p,'w').write(s)
print('patch27 OK')
