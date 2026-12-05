p='lib/main.dart'
s=open(p).read()
A="  Future<void> _settings() async {"
B="  Future<void> _toggleTheme() async {"
assert s.count(A)==1 and s.count(B)==1,'anchor count!=1'
a=s.index(A); b=s.index(B)
assert a<b,'order'
NEW=r"""  Future<void> _settings() async {
    final p = await SharedPreferences.getInstance();
    final b = TextEditingController(text: baseUrl);
    final k = TextEditingController(text: apiKey);
    final m = TextEditingController(text: model);
    final n = TextEditingController();
    const builtin = ['Groq', 'OpenRouter', 'OpenAI', 'NVIDIA', 'Gemini', 'DeepSeek'];
    var hide = true;
    String prov = providers.entries
        .firstWhere((e) => e.value[0] == baseUrl,
            orElse: () => MapEntry('Custom', ['', '']))
        .key;
    if (!mounted) return;
    bool okUrl(String u) {
      final x = Uri.tryParse(u);
      return x != null &&
          (x.scheme == 'https' || x.scheme == 'http') &&
          x.host.isNotEmpty;
    }

    await Navigator.of(context).push(MaterialPageRoute(
      builder: (_) => StatefulBuilder(
        builder: (ctx, setD) {
          void say(String t) =>
              ScaffoldMessenger.of(ctx).showSnackBar(SnackBar(content: Text(t)));
          final saved = (p.getStringList('customProviders') ?? [])
              .any((e) => e.split('|')[0] == prov);

          Future<void> save() async {
            final url = b.text.trim();
            final mm = m.text.trim();
            if (!okUrl(url)) {
              say('Sahi Base URL daalo (https://...)');
              return;
            }
            if (mm.isEmpty) {
              say('Model ka naam daalo');
              return;
            }
            await p.setString('baseUrl', url);
            await p.setString('model', mm);
            await p.setString('apiKey|$url', k.text.trim());
            setState(() {
              baseUrl = url;
              model = mm;
              apiKey = k.text.trim();
            });
            if (ctx.mounted) Navigator.pop(ctx);
            if (mounted) _toast(context, 'Save ho gaya');
          }

          return Scaffold(
            backgroundColor: kBg,
            appBar: AppBar(
              backgroundColor: kBg,
              title: Text('AI settings'),
              actions: [TextButton(onPressed: save, child: Text('Save'))],
            ),
            body: ListView(
              padding: EdgeInsets.fromLTRB(18, 8, 18, 32),
              children: [
                DropdownButton<String>(
                  isExpanded: true,
                  value: prov,
                  items: providers.keys
                      .map((x) => DropdownMenuItem(value: x, child: Text(x)))
                      .toList(),
                  onChanged: (v) {
                    if (v == null) return;
                    setD(() {
                      prov = v;
                      if (v != 'Custom') {
                        b.text = providers[v]![0];
                        m.text = providers[v]![1];
                      }
                      k.text = p.getString('apiKey|${b.text}') ?? '';
                    });
                  },
                ),
                SizedBox(height: 8),
                TextField(
                    controller: b,
                    readOnly: builtin.contains(prov),
                    decoration: InputDecoration(
                        labelText: 'Base URL',
                        helperText: builtin.contains(prov)
                            ? 'Built-in provider: URL locked'
                            : null)),
                TextField(
                    controller: k,
                    obscureText: hide,
                    decoration: InputDecoration(
                        labelText: 'API key',
                        suffixIcon: IconButton(
                            icon: Icon(hide
                                ? Icons.visibility_outlined
                                : Icons.visibility_off_outlined),
                            onPressed: () => setD(() => hide = !hide)))),
                TextField(controller: m, decoration: InputDecoration(labelText: 'Model')),
                if (prov == 'Custom') ...[
                  TextField(
                      controller: n,
                      decoration: InputDecoration(labelText: 'Provider name (to save)')),
                  TextButton(
                    onPressed: () async {
                      final name = n.text.trim();
                      final url = b.text.trim();
                      if (name.isEmpty || name == 'Custom' || builtin.contains(name)) {
                        say('Alag naam daalo');
                        return;
                      }
                      if (!okUrl(url)) {
                        say('Sahi Base URL daalo (https://...)');
                        return;
                      }
                      final list = p.getStringList('customProviders') ?? [];
                      list.removeWhere((e) => e.split('|')[0] == name);
                      list.add('$name|$url|${m.text.trim()}');
                      await p.setStringList('customProviders', list);
                      await p.setString('apiKey|$url', k.text.trim());
                      await loadCustomProviders();
                      setD(() => prov = name);
                      say('Provider save ho gaya');
                    },
                    child: Text('Save as provider'),
                  ),
                ],
                if (saved)
                  TextButton(
                    onPressed: () async {
                      final yes = await showDialog<bool>(
                        context: ctx,
                        builder: (d) => AlertDialog(
                          title: Text('Provider delete karein?'),
                          content: Text(prov),
                          actions: [
                            TextButton(
                                onPressed: () => Navigator.pop(d, false),
                                child: Text('Nahi')),
                            TextButton(
                                onPressed: () => Navigator.pop(d, true),
                                child: Text('Haan')),
                          ],
                        ),
                      );
                      if (yes != true) return;
                      final list = p.getStringList('customProviders') ?? [];
                      list.removeWhere((e) => e.split('|')[0] == prov);
                      await p.setStringList('customProviders', list);
                      providers.remove(prov);
                      setD(() => prov = 'Custom');
                    },
                    child: Text('Delete provider', style: TextStyle(color: Colors.red)),
                  ),
                SizedBox(height: 16),
                FilledButton(onPressed: save, child: Text('Save')),
              ],
            ),
          );
        },
      ),
    ));
  }

"""
s=s[:a]+NEW+s[b:]
open(p,'w').write(s)
print('patch25 OK')
