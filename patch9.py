import sys
f = 'lib/main.dart'
s = open(f, encoding='utf-8').read()

def rep(old, new):
    global s
    if s.count(old) != 1:
        sys.exit('ANCHOR FAIL: ' + old[:50])
    s = s.replace(old, new)

rep("  bool ready = false;\n  SharedPreferences? prefs;",
    "  bool ready = false;\n  bool freeOnly = false;\n  SharedPreferences? prefs;")

rep("    prefs = p;\n    final found = <String>[];",
    "    prefs = p;\n    freeOnly = p.getBool('freeOnly') ?? false;\n    final found = <String>[];")

rep("models[u] = [...custom, ...cached.where((m) => !custom.contains(m))];",
    "models[u] = [...custom, ..._vis(u, cached.where((m) => !custom.contains(m)).toList())];")

rep("models[u] = [...custom, ...ids.where((m) => !custom.contains(m))];",
    "models[u] = [...custom, ..._vis(u, ids.where((m) => !custom.contains(m)).toList())];")

rep("  Future<void> _refresh(String u) async {", """  bool _isFree(String u, String m) {
    if (!freeOnly) return true;
    final l = m.toLowerCase();
    if (u.contains('generativelanguage')) {
      if (l.contains('preview') || l.contains('image') || l.contains('tts') || l.contains('live')) return false;
      return l.contains('flash') || l.contains('gemma');
    }
    if (u.contains('openrouter')) return l.endsWith(':free');
    return true;
  }

  List<String> _vis(String u, List<String> all) => all.where((m) => _isFree(u, m)).toList();

  Future<void> _toggleFree() async {
    final p = prefs;
    final nv = !freeOnly;
    if (p != null) await p.setBool('freeOnly', nv);
    setState(() {
      freeOnly = nv;
      for (final u in urls) {
        final custom = List<String>.from(p?.getStringList('customModels|$u') ?? <String>[]);
        final cached = List<String>.from(p?.getStringList('models|$u') ?? <String>[]);
        models[u] = [...custom, ..._vis(u, cached.where((m) => !custom.contains(m)).toList())];
      }
    });
  }

  Future<void> _refresh(String u) async {""")

rep("          Spacer(),\n          if (loading.contains(u))",
    """          Spacer(),
          TextButton(
            onPressed: _toggleFree,
            child: Text(freeOnly ? '🆓 ON' : '🆓',
                style: TextStyle(fontSize: 12, color: freeOnly ? kCode : kMuted)),
          ),
          if (loading.contains(u))""")

open(f, 'w', encoding='utf-8').write(s)
print('free filter OK')
