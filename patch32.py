import re
p='lib/main.dart'
s=open(p).read()
def rep(s,a,b):
    assert s.count(a)==1,'anchor count!=1: '+a[:60]
    return s.replace(a,b)

gone=['settings','tavily','voice','websrc','deadreset','think','mem','gimg','gaud','img','plug']
pat=r"PopupMenuItem\(\s*value: '(%s)',\s*child: _MenuRow\([^\n]*\)\),\s*"%('|'.join(gone))
s,n=re.subn(pat,'',s)
assert n==len(gone),'menu items removed: %d of %d (kuch item nahi mila)'%(n,len(gone))

dp=r"(for \(final c in free(?:\.where\(\(x\) => !x\.pinned\))?\) _chatTile\(c\),\s*\],\s*\),\s*\),)"
assert len(re.findall(dp,s))==1,'drawer anchor count!=1'
s=re.sub(dp,lambda m:m.group(1)+"\n          Divider(height: 1, color: kLine),\n          _drawerBottom(),",s)

METHODS=r"""Widget _drawerBottom() {
    return FutureBuilder<SharedPreferences>(
      future: SharedPreferences.getInstance(),
      builder: (ctx, snap) {
        final p = snap.data;
        final photo = p?.getString('profilePhoto');
        final name = p?.getString('profileName') ?? 'Mera profile';
        final has = photo != null && File(photo).existsSync();
        return Padding(
          padding: EdgeInsets.fromLTRB(12, 8, 8, 8),
          child: Row(children: [
            InkWell(
              borderRadius: BorderRadius.circular(24),
              onTap: _profileMenu,
              child: Row(mainAxisSize: MainAxisSize.min, children: [
                CircleAvatar(
                  radius: 20,
                  backgroundColor: kSurface2,
                  backgroundImage: (photo != null && has) ? FileImage(File(photo)) : null,
                  child: has ? null : Icon(Icons.person_rounded, color: kMuted),
                ),
                SizedBox(width: 10),
                ConstrainedBox(
                  constraints: BoxConstraints(maxWidth: 100),
                  child: Text(name,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: TextStyle(fontWeight: FontWeight.w600)),
                ),
              ]),
            ),
            Spacer(),
            IconButton(
                tooltip: 'Saari chats saaf karo',
                icon: Icon(Icons.delete_sweep_outlined),
                onPressed: _clearAllChats),
            IconButton(
                tooltip: 'Settings',
                icon: Icon(Icons.settings_outlined),
                onPressed: () {
                  Navigator.pop(context);
                  _openSettingsHome();
                }),
          ]),
        );
      },
    );
  }

  Future<void> _profileMenu() async {
    final p = await SharedPreferences.getInstance();
    if (!mounted) return;
    final v = await showModalBottomSheet<String>(
      context: context,
      builder: (ctx) => SafeArea(
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          ListTile(
              leading: Icon(Icons.photo_outlined),
              title: Text('Photo badlo (gallery)'),
              onTap: () => Navigator.pop(ctx, 'photo')),
          ListTile(
              leading: Icon(Icons.camera_alt_outlined),
              title: Text('Camera se photo'),
              onTap: () => Navigator.pop(ctx, 'cam')),
          if (p.getString('profilePhoto') != null)
            ListTile(
                leading: Icon(Icons.delete_outline_rounded),
                title: Text('Photo hatao'),
                onTap: () => Navigator.pop(ctx, 'rm')),
          ListTile(
              leading: Icon(Icons.edit_outlined),
              title: Text('Naam badlo'),
              onTap: () => Navigator.pop(ctx, 'name')),
        ]),
      ),
    );
    if (v == null) return;
    if (v == 'photo' || v == 'cam') {
      try {
        final x = await ImagePicker().pickImage(
            source: v == 'cam' ? ImageSource.camera : ImageSource.gallery,
            maxWidth: 512,
            imageQuality: 85);
        if (x == null) return;
        final bytes = await x.readAsBytes();
        final dir = await getApplicationDocumentsDirectory();
        final out = File('${dir.path}/profile_${DateTime.now().millisecondsSinceEpoch}.jpg');
        await out.writeAsBytes(bytes);
        final old = p.getString('profilePhoto');
        if (old != null) {
          try {
            await File(old).delete();
          } catch (_) {}
        }
        await p.setString('profilePhoto', out.path);
      } catch (e) {
        if (mounted) _toast(context, 'Photo nahi chuni: $e');
      }
    }
    if (v == 'rm') {
      final old = p.getString('profilePhoto');
      if (old != null) {
        try {
          await File(old).delete();
        } catch (_) {}
      }
      await p.remove('profilePhoto');
    }
    if (v == 'name') {
      final c = TextEditingController(text: p.getString('profileName') ?? '');
      if (!mounted) return;
      final ok = await showDialog<bool>(
        context: context,
        builder: (_) => AlertDialog(
          title: Text('Naam'),
          content: TextField(
              controller: c, maxLength: 24, decoration: InputDecoration(hintText: 'Apna naam')),
          actions: [
            TextButton(onPressed: () => Navigator.pop(context, false), child: Text('Cancel')),
            FilledButton(onPressed: () => Navigator.pop(context, true), child: Text('Save')),
          ],
        ),
      );
      if (ok == true) {
        final n = c.text.trim();
        if (n.isEmpty) {
          await p.remove('profileName');
        } else {
          await p.setString('profileName', n);
        }
      }
    }
    if (mounted) setState(() {});
  }

  Future<void> _clearAllChats() async {
    if (_blockedByBusy()) return;
    final ok = await _confirm('Saari chats delete karein?',
        'Sab chats hat jayengi (projects ki bhi). Ye wapas nahi aayega.');
    if (!ok) return;
    setState(() {
      chats.clear();
      cur = Chat(_newId());
      chats.add(cur);
      msgs = cur.msgs;
    });
    _saveHistory();
    if (mounted) Navigator.pop(context);
  }

  Widget _setTile(IconData ic, String t, String sub, VoidCallback f) => ListTile(
        leading: Icon(ic, color: kMuted),
        title: Text(t, style: TextStyle(fontWeight: FontWeight.w600)),
        subtitle: Text(sub, style: TextStyle(fontSize: 12.5, color: kFaint)),
        trailing: Icon(Icons.chevron_right_rounded, color: kFaint),
        onTap: f,
      );

  void _openSettingsHome() {
    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (ctx) => Scaffold(
          backgroundColor: kBg,
          appBar: AppBar(backgroundColor: kBg, title: Text('Settings')),
          body: ListView(padding: EdgeInsets.only(bottom: 24), children: [
            _drawerLabel('AI'),
            _setTile(Icons.tune_rounded, 'AI settings', 'Provider, API key, model', () => _settings()),
            _setTile(Icons.psychology_outlined, 'Thinking level', 'Fast se Max tak', () => _pickThink()),
            _setTile(Icons.restart_alt_rounded, 'Band models ki list reset',
                'Jo model 404 de gaye unhe dobara try karo', () => _resetDead()),
            _setTile(Icons.bookmarks_outlined, 'Memory', 'Save ki hui chats ke notes',
                () => Navigator.push(
                    ctx,
                    MaterialPageRoute(
                        builder: (_) => MemoryScreen((m) {
                              if (ctx.mounted) Navigator.pop(ctx);
                              _continueMemory(m);
                            })))),
            _setTile(Icons.extension_outlined, 'Plugins', 'AI ke liye extra instructions',
                () => Navigator.push(ctx, MaterialPageRoute(builder: (_) => PluginsScreen()))),
            _drawerLabel('AWAAZ'),
            _setTile(Icons.record_voice_over_rounded, 'Voice', 'Boy ya Girl awaaz', () => showVoiceSettings(ctx)),
            _drawerLabel('WEB'),
            _setTile(Icons.travel_explore_rounded, 'Web search key', 'Tavily key', () => _tavilyKeyDialog(ctx)),
            _setTile(Icons.public_rounded, 'Web Sources', 'Gemini, ChatGPT, Claude sites',
                () => Navigator.push(ctx, MaterialPageRoute(builder: (_) => WebSourcesScreen()))),
            _drawerLabel('BANAO'),
            _setTile(Icons.image_outlined, 'Image banao', 'Pollinations (free)',
                () => Navigator.push(ctx, MaterialPageRoute(builder: (_) => ImageStudioScreen()))),
            _setTile(Icons.palette_outlined, 'Gemini image', 'Gemini se image (billing chahiye)',
                () => Navigator.push(ctx, MaterialPageRoute(builder: (_) => GeminiImageScreen()))),
            _setTile(Icons.graphic_eq_rounded, 'Audio banao', 'Text se awaaz (Gemini)',
                () => Navigator.push(ctx, MaterialPageRoute(builder: (_) => AudioStudioScreen()))),
          ]),
        ),
      ),
    );
  }

  Future<void> _toggleAuto() async {"""
s=rep(s,"Future<void> _toggleAuto() async {",METHODS)
open(p,'w').write(s)
print('patch32 OK')
