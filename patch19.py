p='lib/main.dart'
s=open(p).read()
def rep(s,a,b):
    assert s.count(a)==1,'anchor count!=1: '+a[:50]
    return s.replace(a,b)
s=rep(s,"Future<List<List<String>>> _fallbackList() async {",r"""Future<void> _toggleAuto() async {
    final p = await SharedPreferences.getInstance();
    final v = !(p.getBool('autoMode') ?? false);
    await p.setBool('autoMode', v);
    if (mounted) _toast(context, v ? 'Auto model ON: kaam ke hisaab se khud model chunega' : 'Auto model OFF');
  }

  Future<List<String>?> _autoPick(SharedPreferences p) async {
    const bad = ['guard', 'whisper', 'orpheus', 'embed', 'tts', 'allam', 'image'];
    final pri = coding
        ? ['coder', 'claude', 'gpt-5', 'deepseek', 'qwen3', 'kimi', 'glm', 'gpt-oss-120b', 'llama-3.3-70b']
        : ['claude', 'gpt-5', 'gemini', 'deepseek', 'llama-3.3-70b', 'gpt-oss-120b', 'qwen3', 'gpt-4o'];
    List<String>? best;
    var bestRank = 999;
    for (final k in p.getKeys()) {
      if (!k.startsWith('apiKey|')) continue;
      final u = k.substring(7);
      final key = p.getString(k) ?? '';
      if (u.isEmpty || key.isEmpty) continue;
      final ms = <String>[
        ...(p.getStringList('models|$u') ?? <String>[]),
        ...(p.getStringList('customModels|$u') ?? <String>[])
      ];
      for (final m in ms) {
        final l = m.toLowerCase();
        if (bad.any((x) => l.contains(x))) continue;
        final r = pri.indexWhere((x) => l.contains(x));
        if (r >= 0 && r < bestRank) {
          bestRank = r;
          best = [u, key, m];
        }
      }
    }
    return best;
  }

  Future<List<List<String>>> _fallbackList() async {""")
s=rep(s,"final out = <List<String>>[[baseUrl, apiKey, model]];",r"""final out = <List<String>>[[baseUrl, apiKey, model]];
    try {
      final p0 = await SharedPreferences.getInstance();
      if (p0.getBool('autoMode') ?? false) {
        final a = await _autoPick(p0);
        if (a != null) out.insert(0, a);
      }
    } catch (_) {}""")
s=rep(s,"if (v == 'websrc') Navigator.push(context, MaterialPageRoute(builder: (_) => WebSourcesScreen()));","if (v == 'websrc') Navigator.push(context, MaterialPageRoute(builder: (_) => WebSourcesScreen()));\n            if (v == 'auto') _toggleAuto();")
s=rep(s,"child: _MenuRow(Icons.public_rounded, 'Web Sources')),","child: _MenuRow(Icons.public_rounded, 'Web Sources')),\n            PopupMenuItem(\n                value: 'auto',\n                child: _MenuRow(Icons.auto_awesome_rounded, 'Auto model ON/OFF')),")
open(p,'w').write(s)
print('patch19 OK')
