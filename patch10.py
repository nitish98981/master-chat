import sys
f = 'lib/main.dart'
s = open(f, encoding='utf-8').read()
old = """    final items = <Widget>[];
    for (final u in urls) {
      final list = List<String>.from(models[u] ?? <String>[]);"""
if s.count(old) != 1:
    sys.exit('ANCHOR FAIL')
new = """    final items = <Widget>[];
    if (query.isEmpty && ready) {
      final groups = [
        ['deepseek-v4.1-flash', 'deepseek-v4-flash', 'deepseek-v4'],
        ['glm-5.3', 'glm-5'],
        ['gemini-3.8-flash', 'gemini-3-flash'],
      ];
      final picks = <List<String>>[];
      for (final g in groups) {
        var done = false;
        for (final pat in g) {
          if (done) break;
          for (final u in urls) {
            if (done) break;
            for (final m in (models[u] ?? <String>[])) {
              if (m.toLowerCase().contains(pat)) {
                picks.add([u, m]);
                done = true;
                break;
              }
            }
          }
        }
      }
      if (picks.isNotEmpty) {
        items.add(Padding(
          padding: EdgeInsets.fromLTRB(18, 14, 8, 2),
          child: Text('⭐ CODING · TOP PICKS',
              style: TextStyle(
                  fontSize: 12,
                  fontWeight: FontWeight.w700,
                  letterSpacing: 1.1,
                  color: kCode)),
        ));
        for (final p in picks) {
          items.add(_tile(p[0], p[1]));
        }
      }
    }
    for (final u in urls) {
      final list = List<String>.from(models[u] ?? <String>[]);"""
s = s.replace(old, new)
open(f, 'w', encoding='utf-8').write(s)
print('top picks OK')
