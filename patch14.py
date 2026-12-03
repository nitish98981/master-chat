import sys
f = 'lib/main.dart'
s = open(f, encoding='utf-8').read()

def rep(old, new):
    global s
    if s.count(old) != 1:
        sys.exit('ANCHOR FAIL: ' + old[:70])
    s = s.replace(old, new)

rep("  Future<String> _call(List<Map<String, String>> messages,", r"""  Future<List<List<String>>> _fallbackList() async {
    final out = <List<String>>[[baseUrl, apiKey, model]];
    try {
      final p = await SharedPreferences.getInstance();
      if (!(p.getBool('autoFallback') ?? true)) return out;
      for (final k in p.getKeys()) {
        if (!k.startsWith('apiKey|')) continue;
        final u = k.substring(7);
        final key = p.getString(k) ?? '';
        if (u.isEmpty || key.isEmpty || u == baseUrl) continue;
        var m = '';
        final custom = p.getStringList('customModels|$u') ?? <String>[];
        if (custom.isNotEmpty) m = custom.first;
        if (m.isEmpty) {
          for (final v in providers.values) {
            if (v[0] == u) m = v[1];
          }
        }
        if (m.isEmpty) {
          final c = p.getStringList('models|$u') ?? <String>[];
          if (c.isNotEmpty) m = c.first;
        }
        if (m.isNotEmpty) out.add([u, key, m]);
      }
    } catch (_) {}
    return out;
  }

  Future<String> _call(List<Map<String, String>> messages,""")

rep(r"""    final url = baseUrl.replaceAll(RegExp(r'/+$'), '');
    final req = http.Request('POST', Uri.parse('$url/chat/completions'));
    req.headers.addAll({
      'Content-Type': 'application/json',
      'Authorization': 'Bearer $apiKey',
    });
    req.body = jsonEncode({'model': model, 'stream': true, 'messages': out0});
    final res = await http.Client().send(req);
    if (res.statusCode != 200) {
      throw 'Error ${res.statusCode}: ${await res.stream.bytesToString()}';
    }""", r"""    final cands = await _fallbackList();
    http.StreamedResponse? res0;
    var lastErr = '';
    for (var i = 0; i < cands.length; i++) {
      final c = cands[i];
      try {
        final url = c[0].replaceAll(RegExp(r'/+$'), '');
        final req = http.Request('POST', Uri.parse('$url/chat/completions'));
        req.headers.addAll({
          'Content-Type': 'application/json',
          'Authorization': 'Bearer ${c[1]}',
        });
        req.body = jsonEncode({'model': c[2], 'stream': true, 'messages': out0});
        final r = await http.Client().send(req).timeout(Duration(seconds: 25));
        if (r.statusCode == 200) {
          res0 = r;
          if (i > 0 && mounted) _toast(context, '${_provName(c[0])} pe chala gaya');
          break;
        }
        lastErr = 'Error ${r.statusCode}: ${await r.stream.bytesToString()}';
      } catch (e) {
        lastErr = '$e';
      }
    }
    if (res0 == null) throw lastErr;
    final res = res0!;""")

open(f, 'w', encoding='utf-8').write(s)
print('fallback OK')
