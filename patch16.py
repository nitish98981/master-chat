p='lib/main.dart'
s=open(p).read()
def rep(s,a,b):
    assert s.count(a)==1,'anchor count!=1: '+a[:50]
    return s.replace(a,b)

s=rep(s,"import 'package:speech_to_text/speech_to_text.dart' as stt;",
"import 'package:speech_to_text/speech_to_text.dart' as stt;\nimport 'package:url_launcher/url_launcher.dart';")

s=rep(s,"if (v == 'voice') showVoiceSettings(context);",
"if (v == 'voice') showVoiceSettings(context);\n            if (v == 'websrc') Navigator.push(context, MaterialPageRoute(builder: (_) => WebSourcesScreen()));")

s=rep(s,"child: _MenuRow(Icons.record_voice_over_rounded, 'Awaaz settings')),",
"child: _MenuRow(Icons.record_voice_over_rounded, 'Awaaz settings')),\n            PopupMenuItem(\n                value: 'websrc',\n                child: _MenuRow(Icons.public_rounded, 'Web Sources')),")

s+=r"""

class WebSourcesScreen extends StatefulWidget {
  @override
  State<WebSourcesScreen> createState() => _WebSourcesScreenState();
}

class _WebSourcesScreenState extends State<WebSourcesScreen> {
  List<Map<String, String>> items = [];
  static const _defaults = [
    {'name': 'Gemini', 'url': 'https://gemini.google.com/app'},
    {'name': 'ChatGPT', 'url': 'https://chatgpt.com'},
    {'name': 'Claude', 'url': 'https://claude.ai'},
    {'name': 'DuckDuckGo lite', 'url': 'https://lite.duckduckgo.com/lite'},
  ];

  @override
  void initState() {
    super.initState();
    _load();
  }

  void _toast(String m) =>
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(m)));

  Future<void> _load() async {
    final p = await SharedPreferences.getInstance();
    final raw = p.getString('webSources');
    List<Map<String, String>> out = [];
    if (raw != null) {
      try {
        for (final e in jsonDecode(raw) as List) {
          out.add(<String, String>{'name': '${e['name']}', 'url': '${e['url']}'});
        }
      } catch (_) {}
    }
    if (out.isEmpty) {
      out = _defaults.map((e) => Map<String, String>.from(e)).toList();
    }
    if (mounted) setState(() => items = out);
  }

  Future<void> _save() async {
    final p = await SharedPreferences.getInstance();
    await p.setString('webSources', jsonEncode(items));
  }

  bool _okUrl(String u) {
    final x = Uri.tryParse(u);
    return x != null && (x.scheme == 'https' || x.scheme == 'http') && x.host.isNotEmpty;
  }

  Future<void> _add() async {
    final n = TextEditingController();
    final u = TextEditingController(text: 'https://');
    final ok = await showDialog<bool>(
      context: context,
      builder: (_) => AlertDialog(
        title: Text('Site add karo'),
        content: Column(mainAxisSize: MainAxisSize.min, children: [
          TextField(controller: n, decoration: InputDecoration(labelText: 'Naam')),
          TextField(controller: u, decoration: InputDecoration(labelText: 'URL')),
        ]),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: Text('Cancel')),
          FilledButton(onPressed: () => Navigator.pop(context, true), child: Text('Add')),
        ],
      ),
    );
    if (ok != true) return;
    final url = u.text.trim();
    if (n.text.trim().isEmpty || !_okUrl(url)) {
      _toast('Naam aur sahi URL daalo');
      return;
    }
    setState(() => items.add({'name': n.text.trim(), 'url': url}));
    await _save();
    _toast('Add ho gaya');
  }

  Future<void> _import() async {
    final u = TextEditingController(text: 'https://');
    final ok = await showDialog<bool>(
      context: context,
      builder: (_) => AlertDialog(
        title: Text('JSON list import'),
        content: TextField(
            controller: u,
            decoration: InputDecoration(
                labelText: 'JSON URL',
                helperText: '[{"name":"..","url":".."}]')),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: Text('Cancel')),
          FilledButton(onPressed: () => Navigator.pop(context, true), child: Text('Import')),
        ],
      ),
    );
    if (ok != true) return;
    if (!_okUrl(u.text.trim())) {
      _toast('Sahi URL daalo');
      return;
    }
    try {
      final r = await http.get(Uri.parse(u.text.trim())).timeout(Duration(seconds: 15));
      final list = jsonDecode(r.body) as List;
      int added = 0;
      for (final e in list) {
        final name = '${e['name']}'.trim();
        final url = '${e['url']}'.trim();
        if (name.isEmpty || !_okUrl(url)) continue;
        if (items.any((x) => x['url'] == url)) continue;
        items.add({'name': name, 'url': url});
        added++;
      }
      setState(() {});
      await _save();
      _toast('$added site import hui');
    } catch (e) {
      _toast('Import fail: JSON format check karo');
    }
  }

  Future<void> _del(int i) async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (_) => AlertDialog(
        title: Text('Delete karein?'),
        content: Text(items[i]['name'] ?? ''),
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
        title: Text('Web Sources'),
        actions: [
          IconButton(onPressed: _import, icon: Icon(Icons.download_rounded)),
          IconButton(onPressed: _add, icon: Icon(Icons.add_rounded)),
        ],
      ),
      body: ListView.builder(
        itemCount: items.length,
        itemBuilder: (_, i) => ListTile(
          leading: Icon(Icons.public_rounded),
          title: Text(items[i]['name'] ?? ''),
          subtitle: Text(items[i]['url'] ?? '', maxLines: 1, overflow: TextOverflow.ellipsis),
          trailing: IconButton(
              icon: Icon(Icons.delete_outline_rounded), onPressed: () => _del(i)),
          onTap: () => Navigator.push(
              context,
              MaterialPageRoute(
                  builder: (_) => _WebSrcPage(items[i]['name'] ?? '', items[i]['url'] ?? ''))),
        ),
      ),
    );
  }
}

class _WebSrcPage extends StatefulWidget {
  final String name, url;
  _WebSrcPage(this.name, this.url);
  @override
  State<_WebSrcPage> createState() => _WebSrcPageState();
}

class _WebSrcPageState extends State<_WebSrcPage> {
  late final WebViewController c;
  int prog = 0;

  @override
  void initState() {
    super.initState();
    c = WebViewController()
      ..setJavaScriptMode(JavaScriptMode.unrestricted)
      ..setNavigationDelegate(NavigationDelegate(onProgress: (v) {
        if (mounted) setState(() => prog = v);
      }))
      ..loadRequest(Uri.parse(widget.url));
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: kBg,
      appBar: AppBar(
        backgroundColor: kBg,
        title: Text(widget.name),
        actions: [
          IconButton(
              icon: Icon(Icons.arrow_back_rounded),
              onPressed: () async {
                if (await c.canGoBack()) c.goBack();
              }),
          IconButton(icon: Icon(Icons.refresh_rounded), onPressed: () => c.reload()),
          IconButton(
              icon: Icon(Icons.open_in_browser_rounded),
              tooltip: 'Chrome me kholo (Google login)',
              onPressed: () => launchUrl(Uri.parse(widget.url),
                  mode: LaunchMode.externalApplication)),
        ],
        bottom: prog < 100
            ? PreferredSize(
                preferredSize: Size.fromHeight(2),
                child: LinearProgressIndicator(value: prog / 100, minHeight: 2))
            : null,
      ),
      body: WebViewWidget(controller: c),
    );
  }
}
"""
open(p,'w').write(s)
print('patch16 OK')
