p='lib/main.dart'
s=open(p).read()
def rep(s,a,b):
    assert s.count(a)==1,'anchor count!=1: '+a[:50]
    return s.replace(a,b)
s=rep(s,"Future<void> _toggleAutoRun() async {",r"""Future<String> _pluginCtx() async {
    try {
      final p = await SharedPreferences.getInstance();
      final raw = p.getString('plugins');
      if (raw == null) return '';
      final b = StringBuffer();
      for (final e in jsonDecode(raw) as List) {
        if (e['on'] == true) b.writeln('[Plugin: ${e['name']}]\n${e['prompt']}\n');
      }
      return b.toString().trim();
    } catch (_) {
      return '';
    }
  }

  Future<void> _toggleAutoRun() async {""")
s=rep(s,"final pc = ctx ? _projCtx() : null;",r"""final pc0 = ctx ? _projCtx() : null;
    final pl = ctx ? await _pluginCtx() : '';
    final pc = (pc0 == null && pl.isEmpty)
        ? null
        : [if (pc0 != null) pc0, if (pl.isNotEmpty) pl].join('\n\n');""")
s=rep(s,"if (v == 'img') Navigator.push(context, MaterialPageRoute(builder: (_) => ImageStudioScreen()));","if (v == 'img') Navigator.push(context, MaterialPageRoute(builder: (_) => ImageStudioScreen()));\n            if (v == 'plug') Navigator.push(context, MaterialPageRoute(builder: (_) => PluginsScreen()));")
s=rep(s,"child: _MenuRow(Icons.image_outlined, 'Image banao')),","child: _MenuRow(Icons.image_outlined, 'Image banao')),\n            PopupMenuItem(\n                value: 'plug',\n                child: _MenuRow(Icons.extension_outlined, 'Plugins')),")
s+=r"""

class PluginsScreen extends StatefulWidget {
  @override
  State<PluginsScreen> createState() => _PluginsScreenState();
}

class _PluginsScreenState extends State<PluginsScreen> {
  List<Map<String, dynamic>> items = [];

  @override
  void initState() {
    super.initState();
    _load();
  }

  void _toast(String m) =>
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(m)));

  Future<void> _load() async {
    final p = await SharedPreferences.getInstance();
    final raw = p.getString('plugins');
    final out = <Map<String, dynamic>>[];
    if (raw != null) {
      try {
        for (final e in jsonDecode(raw) as List) {
          out.add(<String, dynamic>{
            'name': '${e['name']}',
            'desc': '${e['desc'] ?? ''}',
            'prompt': '${e['prompt']}',
            'on': e['on'] == true
          });
        }
      } catch (_) {}
    }
    if (mounted) setState(() => items = out);
  }

  Future<void> _save() async {
    final p = await SharedPreferences.getInstance();
    await p.setString('plugins', jsonEncode(items));
  }

  Future<void> _add() async {
    final n = TextEditingController();
    final t = TextEditingController();
    final ok = await showDialog<bool>(
      context: context,
      builder: (_) => AlertDialog(
        title: Text('Plugin banao'),
        content: SingleChildScrollView(
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            TextField(controller: n, decoration: InputDecoration(labelText: 'Naam')),
            TextField(
                controller: t,
                minLines: 4,
                maxLines: 8,
                decoration: InputDecoration(labelText: 'AI ke liye instruction')),
          ]),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: Text('Cancel')),
          FilledButton(onPressed: () => Navigator.pop(context, true), child: Text('Add')),
        ],
      ),
    );
    if (ok != true) return;
    if (n.text.trim().isEmpty || t.text.trim().isEmpty) {
      _toast('Naam aur instruction dono daalo');
      return;
    }
    setState(() => items.add(<String, dynamic>{
          'name': n.text.trim(),
          'desc': '',
          'prompt': t.text.trim(),
          'on': false
        }));
    await _save();
    _toast('Add ho gaya (OFF hai, ON karo)');
  }

  Future<void> _import() async {
    final u = TextEditingController(text: 'https://');
    final ok = await showDialog<bool>(
      context: context,
      builder: (_) => AlertDialog(
        title: Text('Plugin import'),
        content: TextField(
            controller: u,
            decoration: InputDecoration(
                labelText: 'JSON URL (https)',
                helperText: '{"name":"..","prompt":".."}')),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: Text('Cancel')),
          FilledButton(onPressed: () => Navigator.pop(context, true), child: Text('Import')),
        ],
      ),
    );
    if (ok != true) return;
    final url = u.text.trim();
    if (Uri.tryParse(url)?.scheme != 'https') {
      _toast('Sirf https URL chalega');
      return;
    }
    try {
      final r = await http.get(Uri.parse(url)).timeout(Duration(seconds: 15));
      final j = jsonDecode(utf8.decode(r.bodyBytes));
      final list = j is List ? j : [j];
      var added = 0;
      for (final e in list) {
        final name = '${e['name'] ?? ''}'.trim();
        final pr = '${e['prompt'] ?? ''}'.trim();
        if (name.isEmpty || pr.isEmpty || pr.length > 4000) continue;
        if (items.any((x) => x['name'] == name)) continue;
        items.add(<String, dynamic>{
          'name': name,
          'desc': '${e['desc'] ?? ''}',
          'prompt': pr,
          'on': false
        });
        added++;
      }
      setState(() {});
      await _save();
      _toast('$added plugin aaye. Abhi OFF hain, padh ke ON karo.');
    } catch (e) {
      _toast('Import fail: JSON format check karo');
    }
  }

  Future<void> _del(int i) async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (_) => AlertDialog(
        title: Text('Delete karein?'),
        content: Text('${items[i]['name']}'),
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

  void _view(int i) {
    showDialog(
      context: context,
      builder: (_) => AlertDialog(
        title: Text('${items[i]['name']}'),
        content: SingleChildScrollView(child: SelectableText('${items[i]['prompt']}')),
        actions: [TextButton(onPressed: () => Navigator.pop(context), child: Text('Band'))],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: kBg,
      appBar: AppBar(
        backgroundColor: kBg,
        title: Text('Plugins'),
        actions: [
          IconButton(onPressed: _import, icon: Icon(Icons.download_rounded)),
          IconButton(onPressed: _add, icon: Icon(Icons.add_rounded)),
        ],
      ),
      body: items.isEmpty
          ? Padding(
              padding: EdgeInsets.all(24),
              child: Text(
                  'Abhi koi plugin nahi. + se khud banao ya download icon se JSON URL import karo.',
                  style: TextStyle(color: kFaint, height: 1.5)))
          : ListView.builder(
              itemCount: items.length,
              itemBuilder: (_, i) => ListTile(
                title: Text('${items[i]['name']}'),
                subtitle: Text(
                    '${items[i]['desc']}'.isEmpty
                        ? '${items[i]['prompt']}'
                        : '${items[i]['desc']}',
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis),
                onTap: () => _view(i),
                trailing: Row(mainAxisSize: MainAxisSize.min, children: [
                  Switch(
                      value: items[i]['on'] == true,
                      onChanged: (v) async {
                        setState(() => items[i]['on'] = v);
                        await _save();
                      }),
                  IconButton(
                      icon: Icon(Icons.delete_outline_rounded),
                      onPressed: () => _del(i)),
                ]),
              ),
            ),
    );
  }
}
"""
open(p,'w').write(s)
print('patch22 OK')
