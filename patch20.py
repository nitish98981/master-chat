p='lib/main.dart'
s=open(p).read()
def rep(s,a,b):
    assert s.count(a)==1,'anchor count!=1: '+a[:50]
    return s.replace(a,b)
s=rep(s,"Widget _tile(String u, String m) {",r"""List<String> get _pins => prefs?.getStringList('pinnedModels') ?? <String>[];

  bool _isPinned(String u, String m) => _pins.contains('$u||$m');

  Future<void> _togglePinModel(String u, String m) async {
    final p = prefs;
    if (p == null) return;
    final l = List<String>.from(_pins);
    final k = '$u||$m';
    if (l.contains(k)) {
      l.remove(k);
    } else {
      if (l.length >= 3) {
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text('Sirf 3 models pin ho sakte hain')));
        return;
      }
      l.add(k);
    }
    await p.setStringList('pinnedModels', l);
    if (mounted) setState(() {});
  }

  Widget _tile(String u, String m) {""")
s=rep(s,"trailing: sel ? Icon(Icons.check_rounded, color: kCode, size: 20) : null,",
"trailing: sel\n          ? Icon(Icons.check_rounded, color: kCode, size: 20)\n          : (_isPinned(u, m) ? Icon(Icons.push_pin, color: kMuted, size: 18) : null),")
s=rep(s,"onTap: () => Navigator.pop(context, {'url': u, 'model': m}),",
"onTap: () => Navigator.pop(context, {'url': u, 'model': m}),\n      onLongPress: () => _togglePinModel(u, m),")
s=rep(s,"if (query.isEmpty && ready) {",r"""final pinned = _pins.map((k) => k.split('||')).where((x) => x.length == 2).toList();
    if (query.isEmpty && pinned.isNotEmpty) {
      items.add(Padding(
        padding: EdgeInsets.fromLTRB(18, 14, 8, 2),
        child: Text('📌 PINNED',
            style: TextStyle(
                fontSize: 12,
                fontWeight: FontWeight.w700,
                letterSpacing: 1.1,
                color: kCode)),
      ));
      for (final x in pinned) {
        items.add(_tile(x[0], x[1]));
      }
    }
    if (query.isEmpty && ready) {""")
open(p,'w').write(s)
print('patch20 OK')
