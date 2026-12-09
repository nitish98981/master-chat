import os, re, json, base64
p='lib/main.dart'
s=open(p).read()
def rep(t,x,y):
    assert t.count(x)==1,'anchor count!=1: '+x[:60]
    return t.replace(x,y)

sb_url=os.environ.get('SB_URL','').strip().rstrip('/')
sb_key=os.environ.get('SB_KEY','').strip()
if sb_url:
    assert re.fullmatch(r'https://[A-Za-z0-9.\-]+',sb_url),'SB_URL galat (https://xxxx.supabase.co jaisa hona chahiye)'
if sb_key:
    assert not sb_key.startswith('sb_secret_'),'Ye SECRET key hai. Sirf publishable (ya anon) key use karo'
    assert re.fullmatch(r'[A-Za-z0-9._\-]+',sb_key),'SB_KEY me galat akshar hain'
    if sb_key.startswith('eyJ'):
        try:
            pl=sb_key.split('.')[1]; pl+='='*(-len(pl)%4)
            role=json.loads(base64.urlsafe_b64decode(pl)).get('role')
        except Exception:
            role=None
        assert role!='service_role','Ye service_role key hai. Sirf anon/publishable key use karo'

s=rep(s,"import 'package:file_picker/file_picker.dart';","import 'package:file_picker/file_picker.dart';\nimport 'package:cryptography/cryptography.dart' as cr;")

s=rep(s,"_drawerLabel('AI'),","_drawerLabel('ACCOUNT'),\n            _setTile(Icons.cloud_sync_outlined, 'Account & Sync', 'Login, keys ka encrypted backup', () => Navigator.push(ctx, MaterialPageRoute(builder: (_) => AccountScreen(_reloadAfterRestore)))),\n            _drawerLabel('AI'),")

s=rep(s,"Future<void> _toggleAuto() async {",r"""Future<void> _reloadAfterRestore() async {
    final p = await SharedPreferences.getInstance();
    final u = p.getString('baseUrl') ?? baseUrl;
    if (mounted) {
      setState(() {
        baseUrl = u;
        model = p.getString('model') ?? model;
        apiKey = p.getString('apiKey|$u') ?? apiKey;
      });
    }
    try {
      await loadCustomProviders();
    } catch (_) {}
  }

  Future<void> _toggleAuto() async {""")

CODE=r"""

const kSbUrl = '__SB_URL__';
const kSbKey = '__SB_KEY__';

bool _sbKeyBad(String k) {
  if (k.startsWith('sb_secret_')) return true;
  if (k.startsWith('eyJ')) {
    try {
      final parts = k.split('.');
      final payload = utf8.decode(base64Url.decode(base64Url.normalize(parts[1])));
      if (payload.contains('service_role')) return true;
    } catch (_) {}
  }
  return false;
}

bool _syncKeyOk(String k) {
  const exact = {
    'baseUrl', 'model', 'customProviders', 'ghToken', 'ghRepo', 'ghFolder', 'tavilyKey',
    'runToken', 'cfAccount', 'cfToken', 'cfModel', 'nvImgModel', 'imgEngine', 'think',
    'gemVoice', 'ttsEngine', 'ttsLang', 'ttsRate', 'ttsPitch', 'memories', 'plugins',
    'webSources', 'profileName', 'pinnedModels', 'freeOnly', 'autoFallback', 'micLang',
    'autoRun', 'runTarget', 'autoMode'
  };
  return exact.contains(k) ||
      k.startsWith('apiKey|') ||
      k.startsWith('customModels|') ||
      k.startsWith('ttsVoice|');
}

Map<String, dynamic> _syncSnapshot(SharedPreferences p) {
  final out = <String, dynamic>{};
  for (final k in p.getKeys()) {
    if (!_syncKeyOk(k)) continue;
    final v = p.get(k);
    if (v is String) {
      out[k] = {'t': 's', 'v': v};
    } else if (v is bool) {
      out[k] = {'t': 'b', 'v': v};
    } else if (v is int) {
      out[k] = {'t': 'i', 'v': v};
    } else if (v is double) {
      out[k] = {'t': 'd', 'v': v};
    } else if (v is List) {
      out[k] = {'t': 'l', 'v': v.map((e) => '$e').toList()};
    }
  }
  return out;
}

Future<int> _syncApply(SharedPreferences p, Map<String, dynamic> m) async {
  var n = 0;
  for (final e in m.entries) {
    if (!_syncKeyOk(e.key)) continue;
    final t = e.value['t'];
    final v = e.value['v'];
    if (t == 's') {
      await p.setString(e.key, '$v');
    } else if (t == 'b') {
      await p.setBool(e.key, v == true);
    } else if (t == 'i') {
      await p.setInt(e.key, (v as num).toInt());
    } else if (t == 'd') {
      await p.setDouble(e.key, (v as num).toDouble());
    } else if (t == 'l') {
      await p.setStringList(e.key, (v as List).map((x) => '$x').toList());
    } else {
      continue;
    }
    n++;
  }
  return n;
}

Future<String> _syncEnc(String plain, String pass) async {
  const iter = 100000;
  final salt = cr.SecretKeyData.random(length: 16).bytes;
  final kdf = cr.Pbkdf2(macAlgorithm: cr.Hmac.sha256(), iterations: iter, bits: 256);
  final key = await kdf.deriveKeyFromPassword(password: pass, nonce: salt);
  final box = await cr.AesGcm.with256bits().encrypt(utf8.encode(plain), secretKey: key);
  return jsonEncode({
    'v': 1,
    'iter': iter,
    'salt': base64Encode(salt),
    'blob': base64Encode(box.concatenation()),
  });
}

Future<String> _syncDec(String env, String pass) async {
  final j = jsonDecode(env);
  final iter = ((j['iter'] as num).toInt()).clamp(10000, 200000);
  final kdf = cr.Pbkdf2(macAlgorithm: cr.Hmac.sha256(), iterations: iter, bits: 256);
  final key = await kdf.deriveKeyFromPassword(
      password: pass, nonce: base64Decode('${j['salt']}'));
  final box = cr.SecretBox.fromConcatenation(base64Decode('${j['blob']}'),
      nonceLength: 12, macLength: 16);
  final clear = await cr.AesGcm.with256bits().decrypt(box, secretKey: key);
  return utf8.decode(clear);
}

class SbApi {
  static Future<Map<String, String>> cfg() async {
    final p = await SharedPreferences.getInstance();
    final url = (p.getString('sbUrl') ?? kSbUrl).trim().replaceAll(RegExp(r'/+$'), '');
    final key = (p.getString('sbKey') ?? kSbKey).trim();
    return {'url': url, 'key': key};
  }

  static Future<Map<String, dynamic>> auth(String path, Map<String, dynamic> body) async {
    final c = await cfg();
    if (c['url']!.isEmpty || c['key']!.isEmpty) throw 'Supabase URL aur key daalo';
    final r = await http
        .post(Uri.parse('${c['url']}/auth/v1/$path'),
            headers: {'apikey': c['key']!, 'Content-Type': 'application/json'},
            body: jsonEncode(body))
        .timeout(Duration(seconds: 30));
    final j = jsonDecode(utf8.decode(r.bodyBytes));
    if (r.statusCode >= 400) {
      final m = j is Map ? (j['msg'] ?? j['error_description'] ?? j['message'] ?? j['error']) : null;
      throw '${m ?? 'Error ${r.statusCode}'}';
    }
    return Map<String, dynamic>.from(j as Map);
  }

  static Future<void> saveSession(Map<String, dynamic> j) async {
    final p = await SharedPreferences.getInstance();
    if (j['refresh_token'] != null) await p.setString('sbRefresh', '${j['refresh_token']}');
    final u = j['user'];
    if (u is Map) {
      if (u['id'] != null) await p.setString('sbUid', '${u['id']}');
      if (u['email'] != null) await p.setString('sbEmail', '${u['email']}');
    }
  }

  static Future<void> clearSession() async {
    final p = await SharedPreferences.getInstance();
    for (final k in ['sbRefresh', 'sbUid', 'sbEmail', 'syncPass']) {
      await p.remove(k);
    }
  }

  static Future<Map<String, String>> authed() async {
    final c = await cfg();
    final p = await SharedPreferences.getInstance();
    final rt = p.getString('sbRefresh') ?? '';
    if (rt.isEmpty) throw 'Pehle login karo';
    Map<String, dynamic> j;
    try {
      j = await auth('token?grant_type=refresh_token', {'refresh_token': rt});
    } catch (e) {
      await clearSession();
      throw 'Login khatam ho gaya, dobara login karo ($e)';
    }
    await saveSession(j);
    return {
      'apikey': c['key']!,
      'Authorization': 'Bearer ${j['access_token']}',
      'Content-Type': 'application/json',
    };
  }

  static void _check(http.Response r) {
    if (r.statusCode < 400) return;
    var m = utf8.decode(r.bodyBytes, allowMalformed: true);
    if (m.contains('user_data') && (r.statusCode == 404 || m.contains('PGRST'))) {
      throw 'Supabase me user_data table nahi mili. SQL editor me wo SQL chalao.';
    }
    if (m.length > 200) m = m.substring(0, 200);
    throw 'Supabase ${r.statusCode}: $m';
  }

  static Future<String?> load() async {
    final c = await cfg();
    final h = await authed();
    final r = await http
        .get(Uri.parse('${c['url']}/rest/v1/user_data?select=data&limit=1'), headers: h)
        .timeout(Duration(seconds: 30));
    _check(r);
    final l = jsonDecode(utf8.decode(r.bodyBytes)) as List;
    if (l.isEmpty) return null;
    return '${l.first['data']}';
  }

  static Future<void> save(String data) async {
    final c = await cfg();
    final h = await authed();
    final p = await SharedPreferences.getInstance();
    final r = await http
        .post(Uri.parse('${c['url']}/rest/v1/user_data?on_conflict=user_id'),
            headers: {...h, 'Prefer': 'resolution=merge-duplicates,return=minimal'},
            body: jsonEncode({
              'user_id': p.getString('sbUid') ?? '',
              'data': data,
              'updated_at': DateTime.now().toUtc().toIso8601String(),
            }))
        .timeout(Duration(seconds: 30));
    _check(r);
  }

  static Future<void> wipe() async {
    final c = await cfg();
    final h = await authed();
    final p = await SharedPreferences.getInstance();
    final uid = p.getString('sbUid') ?? '';
    final r = await http
        .delete(Uri.parse('${c['url']}/rest/v1/user_data?user_id=eq.$uid'), headers: h)
        .timeout(Duration(seconds: 30));
    _check(r);
  }
}

class AccountScreen extends StatefulWidget {
  final Future<void> Function() onRestored;
  AccountScreen(this.onRestored);
  @override
  State<AccountScreen> createState() => _AccountScreenState();
}

class _AccountScreenState extends State<AccountScreen> {
  final urlC = TextEditingController();
  final keyC = TextEditingController();
  final mailC = TextEditingController();
  final passC = TextEditingController();
  final phraseC = TextEditingController();
  String? email;
  bool busy = false;
  bool hidePass = true;
  String note = '';

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final p = await SharedPreferences.getInstance();
    urlC.text = p.getString('sbUrl') ?? kSbUrl;
    keyC.text = p.getString('sbKey') ?? kSbKey;
    phraseC.text = p.getString('syncPass') ?? '';
    if (mounted) setState(() => email = p.getString('sbEmail'));
  }

  Future<bool> _ask(String t, String b) async {
    final r = await showDialog<bool>(
      context: context,
      builder: (_) => AlertDialog(
        title: Text(t),
        content: Text(b),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: Text('Nahi')),
          FilledButton(onPressed: () => Navigator.pop(context, true), child: Text('Haan')),
        ],
      ),
    );
    return r == true;
  }

  Future<void> _sign(bool up) async {
    if (busy) return;
    final u = urlC.text.trim().replaceAll(RegExp(r'/+$'), '');
    final k = keyC.text.trim();
    final em = mailC.text.trim();
    final pw = passC.text;
    if (!u.startsWith('https://') || k.isEmpty) {
      setState(() => note = 'Supabase URL (https://...) aur publishable key daalo.');
      return;
    }
    if (_sbKeyBad(k)) {
      setState(() => note =
          'Ye secret / service_role key hai. Isse app me kabhi mat daalo. "Publishable" (ya anon) key daalo.');
      return;
    }
    if (!em.contains('@') || pw.length < 6) {
      setState(() => note = 'Sahi email aur kam se kam 6 akshar ka password daalo.');
      return;
    }
    setState(() {
      busy = true;
      note = '';
    });
    final p = await SharedPreferences.getInstance();
    try {
      await p.setString('sbUrl', u);
      await p.setString('sbKey', k);
      final j = await SbApi.auth(
          up ? 'signup' : 'token?grant_type=password', {'email': em, 'password': pw});
      if (j['access_token'] == null) {
        setState(() => note = up
            ? 'Sign up ho gaya. Email me confirm link aaya ho to confirm karo, phir Login dabao.'
            : 'Login nahi hua.');
      } else {
        await SbApi.saveSession(j);
        passC.clear();
        setState(() {
          email = em;
          note = 'Login ho gaya.';
        });
      }
    } catch (e) {
      setState(() => note = '$e');
    }
    if (mounted) setState(() => busy = false);
  }

  Future<void> _backup() async {
    if (busy) return;
    final ph = phraseC.text;
    if (ph.length < 6) {
      setState(() => note = 'Passphrase kam se kam 6 akshar ki rakho.');
      return;
    }
    setState(() {
      busy = true;
      note = 'Encrypt ho raha hai (kuch second lag sakte hain)...';
    });
    try {
      final p = await SharedPreferences.getInstance();
      final snap = _syncSnapshot(p);
      final env = await _syncEnc(jsonEncode(snap), ph);
      await SbApi.save(env);
      await p.setString('syncPass', ph);
      setState(() => note = 'Backup ho gaya (${snap.length} cheezein, encrypted).');
    } catch (e) {
      setState(() => note = 'Backup nahi hua: $e');
    }
    if (mounted) setState(() => busy = false);
  }

  Future<void> _restore() async {
    if (busy) return;
    final ph = phraseC.text;
    if (ph.isEmpty) {
      setState(() => note = 'Passphrase daalo.');
      return;
    }
    setState(() {
      busy = true;
      note = 'Cloud se la raha hoon...';
    });
    try {
      final env = await SbApi.load();
      if (env == null) throw 'Cloud me abhi koi backup nahi hai';
      String plain;
      try {
        plain = await _syncDec(env, ph);
      } catch (_) {
        throw 'Passphrase galat hai ya backup kharab hai';
      }
      final m = Map<String, dynamic>.from(jsonDecode(plain));
      if (!mounted) return;
      final ok = await _ask('Restore karein?',
          'Cloud ki ${m.length} cheezein is phone ki matching keys ko overwrite karengi.');
      if (ok) {
        final p = await SharedPreferences.getInstance();
        final n = await _syncApply(p, m);
        await p.setString('syncPass', ph);
        await widget.onRestored();
        setState(() => note = 'Restore ho gaya ($n cheezein).');
      } else {
        setState(() => note = 'Restore cancel kiya.');
      }
    } catch (e) {
      setState(() => note = '$e');
    }
    if (mounted) setState(() => busy = false);
  }

  Future<void> _logout() async {
    await SbApi.clearSession();
    phraseC.clear();
    if (mounted) {
      setState(() {
        email = null;
        note = 'Logout ho gaya. Phone ki keys waisi hi hain.';
      });
    }
  }

  Future<void> _wipe() async {
    if (!await _ask('Cloud backup delete karein?', 'Cloud ka backup hat jayega. Phone ki keys nahi hatengi.')) return;
    setState(() => busy = true);
    try {
      await SbApi.wipe();
      setState(() => note = 'Cloud backup delete ho gaya.');
    } catch (e) {
      setState(() => note = '$e');
    }
    if (mounted) setState(() => busy = false);
  }

  @override
  Widget build(BuildContext context) {
    final hint = TextStyle(fontSize: 12.5, color: kFaint, height: 1.4);
    return Scaffold(
      backgroundColor: kBg,
      appBar: AppBar(backgroundColor: kBg, title: Text('Account & Sync')),
      body: ListView(padding: EdgeInsets.all(18), children: [
        if (email == null) ...[
          Text(
              'Login karke apni keys encrypt karke cloud me rakho. Reinstall ya naye phone pe login karke restore kar lo.',
              style: hint),
          SizedBox(height: 8),
          if (kSbUrl.isEmpty) ...[
            TextField(
                controller: urlC,
                decoration: InputDecoration(
                    labelText: 'Supabase URL', hintText: 'https://xxxx.supabase.co')),
            TextField(
                controller: keyC,
                obscureText: true,
                decoration: InputDecoration(labelText: 'Publishable (anon) key')),
          ],
          TextField(
              controller: mailC,
              keyboardType: TextInputType.emailAddress,
              decoration: InputDecoration(labelText: 'Email')),
          TextField(
              controller: passC,
              obscureText: hidePass,
              decoration: InputDecoration(
                  labelText: 'Password',
                  suffixIcon: IconButton(
                      icon: Icon(hidePass
                          ? Icons.visibility_outlined
                          : Icons.visibility_off_outlined),
                      onPressed: () => setState(() => hidePass = !hidePass)))),
          SizedBox(height: 14),
          Row(children: [
            Expanded(
                child: FilledButton(
                    onPressed: busy ? null : () => _sign(false), child: Text('Login'))),
            SizedBox(width: 10),
            Expanded(
                child: OutlinedButton(
                    onPressed: busy ? null : () => _sign(true), child: Text('Sign up'))),
          ]),
        ] else ...[
          ListTile(
              contentPadding: EdgeInsets.zero,
              leading: Icon(Icons.account_circle_outlined, size: 34),
              title: Text(email!),
              subtitle: Text('Login hai')),
          TextField(
              controller: phraseC,
              obscureText: true,
              decoration: InputDecoration(
                  labelText: 'Sync passphrase',
                  helperMaxLines: 3,
                  helperText:
                      'Isse backup encrypt hota hai. Ye cloud pe nahi jati. Bhool gaye to restore nahi hoga.')),
          SizedBox(height: 14),
          FilledButton.icon(
              onPressed: busy ? null : _backup,
              icon: Icon(Icons.cloud_upload_outlined),
              label: Text('Backup karo (keys cloud me)')),
          SizedBox(height: 8),
          OutlinedButton.icon(
              onPressed: busy ? null : _restore,
              icon: Icon(Icons.cloud_download_outlined),
              label: Text('Restore karo')),
          SizedBox(height: 8),
          Row(children: [
            TextButton(onPressed: busy ? null : _logout, child: Text('Logout')),
            TextButton(
                onPressed: busy ? null : _wipe,
                child: Text('Cloud backup delete', style: TextStyle(color: Colors.red))),
          ]),
        ],
        if (busy)
          Padding(
              padding: EdgeInsets.all(16), child: Center(child: CircularProgressIndicator())),
        if (note.isNotEmpty)
          Padding(
              padding: EdgeInsets.only(top: 12),
              child: SelectableText(note, style: TextStyle(fontSize: 13.5, height: 1.4))),
      ]),
    );
  }
}
"""
CODE=CODE.replace('__SB_URL__',sb_url).replace('__SB_KEY__',sb_key)
s+=CODE
open(p,'w').write(s)
print('patch40 OK', '| URL/key app me bake ho gaye' if (sb_url and sb_key) else '| URL/key app me daalni padegi')
