import re
f='lib/main.dart'; s=open(f).read()
def rep(a,b):
    global s
    assert s.count(a)==1, 'anchor not unique/found: '+a[:60]
    s=s.replace(a,b)

# 0) providers map must be mutable (const -> final)
m=re.search(r'^(const |final )?(Map<[^\n=]*>\s+)?providers\s*=\s*(const\s+)?\{', s, re.M)
assert m, 'providers decl not found'
decl=m.group(0).replace('const ','final ',1) if m.group(1)=='const ' else m.group(0)
decl=re.sub(r'=\s*const\s+\{','= {',decl)
s=s[:m.start()]+decl+s[m.end():]

# 1) global loader
rep('Future<void> main() async {',
'''Future<void> loadCustomProviders() async {
  try {
    final p = await SharedPreferences.getInstance();
    final list = p.getStringList('customProviders') ?? [];
    final custom = providers.remove('Custom') ?? ['', ''];
    for (final e in list) {
      final parts = e.split('|');
      if (parts.length >= 3) providers[parts[0]] = [parts[1], parts[2]];
    }
    providers['Custom'] = custom;
  } catch (_) {}
}

Future<void> main() async {''')

# 2) call at startup
rep('''  } catch (_) {}
  runApp(ValueListenableBuilder<bool>(''',
'''  } catch (_) {}
  await loadCustomProviders();
  runApp(ValueListenableBuilder<bool>(''')

# 3) name controller
rep('''    final m = TextEditingController(text: model);
    String prov = providers.entries''',
'''    final m = TextEditingController(text: model);
    final n = TextEditingController();
    String prov = providers.entries''')

# 4) save-as / delete buttons
rep('''              TextField(controller: m, decoration: InputDecoration(labelText: 'Model')),
            ]),''',
'''              TextField(controller: m, decoration: InputDecoration(labelText: 'Model')),
              if (prov == 'Custom')
                TextField(controller: n, decoration: InputDecoration(labelText: 'Provider name (to save)')),
              if (prov == 'Custom')
                TextButton(
                  onPressed: () async {
                    final name = n.text.trim();
                    final url = b.text.trim();
                    if (name.isEmpty || url.isEmpty || name == 'Custom') return;
                    final list = p.getStringList('customProviders') ?? [];
                    list.removeWhere((e) => e.split('|')[0] == name);
                    list.add('$name|$url|${m.text.trim()}');
                    await p.setStringList('customProviders', list);
                    await p.setString('apiKey|$url', k.text.trim());
                    await loadCustomProviders();
                    setD(() => prov = name);
                  },
                  child: Text('Save as provider'),
                ),
              if ((p.getStringList('customProviders') ?? []).any((e) => e.split('|')[0] == prov))
                TextButton(
                  onPressed: () async {
                    final list = p.getStringList('customProviders') ?? [];
                    list.removeWhere((e) => e.split('|')[0] == prov);
                    await p.setStringList('customProviders', list);
                    providers.remove(prov);
                    setD(() => prov = 'Custom');
                  },
                  child: Text('Delete provider', style: TextStyle(color: Colors.red)),
                ),
            ]),''')

open(f,'w').write(s); print('patch15 OK')
