p='lib/main.dart'
s=open(p).read()
def rep(s,a,b):
    assert s.count(a)==1,'anchor count!=1: '+a[:60]
    return s.replace(a,b)

s=rep(s,"lastErr = 'Error ${r.statusCode}: ${await r.stream.bytesToString()}';",r"""if (r.statusCode == 404) {
          final dp0 = await SharedPreferences.getInstance();
          final dl0 = List<String>.from(dp0.getStringList('deadModels') ?? <String>[]);
          final dk0 = '${c[0]}||${c[2]}';
          if (!dl0.contains(dk0)) {
            dl0.add(dk0);
            await dp0.setStringList('deadModels', dl0);
          }
        }
        lastErr = 'Error ${r.statusCode}: ${await r.stream.bytesToString()}';""")
s=rep(s,"if (m.isNotEmpty) out.add([u, key, m]);","if (m.isNotEmpty && !(p.getStringList('deadModels') ?? <String>[]).contains('$u||$m')) out.add([u, key, m]);")
s=rep(s,"if (bad.any((x) => l.contains(x))) continue;","if (bad.any((x) => l.contains(x))) continue;\n        if ((p.getStringList('deadModels') ?? <String>[]).contains('$u||$m')) continue;")

s=rep(s,"Future<void> _toggleAuto() async {",r"""Future<void> _resetDead() async {
    final p = await SharedPreferences.getInstance();
    final n = (p.getStringList('deadModels') ?? <String>[]).length;
    await p.remove('deadModels');
    if (mounted) _toast(context, '$n band model ki list saaf ho gayi');
  }

  Future<void> _toggleAuto() async {""")
s=rep(s,"if (v == 'auto') _toggleAuto();","if (v == 'auto') _toggleAuto();\n            if (v == 'deadreset') _resetDead();")
s=rep(s,"child: _MenuRow(Icons.auto_awesome_rounded, 'Auto model ON/OFF')),","child: _MenuRow(Icons.auto_awesome_rounded, 'Auto model ON/OFF')),\n            PopupMenuItem(\n                value: 'deadreset',\n                child: _MenuRow(Icons.restart_alt_rounded, 'Band models ki list reset')),")
open(p,'w').write(s)
print('patch29 OK')
