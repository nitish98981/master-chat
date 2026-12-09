import re
p='lib/main.dart'
s=open(p).read()
def rep(t,x,y):
    assert t.count(x)==1,'anchor count!=1: '+x[:60]
    return t.replace(x,y)

a=s.index("Future<void> _chatImage(String prompt) async {")
b=s.index("Widget _asstBody(String text, bool streaming) {",a)
blk=s[a:b]
blk=rep(blk,"if (eng == 'gemini') {","if (eng == 'cloudflare') {\n        bytes = await _imgCloudflare(finalPrompt, p);\n      } else if (eng == 'nvidia') {\n        bytes = await _imgNvidia(finalPrompt, p);\n      } else if (eng == 'gemini') {")
s=s[:a]+blk+s[b:]

pat=r"SimpleDialogOption\(\s*onPressed: \(\) => Navigator\.pop\(ctx, 'gemini'\),"
assert len(re.findall(pat,s))==1,'engine picker anchor count!=1 (patch31 laga hai?)'
newopts=("SimpleDialogOption(\n              onPressed: () => Navigator.pop(ctx, 'cloudflare'),\n              child: Text('${cur == 'cloudflare' ? '● ' : '○ '}Cloudflare (free, roz ki limit)')),\n"
         "          SimpleDialogOption(\n              onPressed: () => Navigator.pop(ctx, 'nvidia'),\n              child: Text('${cur == 'nvidia' ? '● ' : '○ '}NVIDIA (trial)')),\n"
         "          SimpleDialogOption(\n              onPressed: () => Navigator.pop(ctx, 'gemini'),")
s=re.sub(pat,lambda m:newopts,s)
s=rep(s,"await p.setString('imgEngine', v);","await p.setString('imgEngine', v);\n    if (v == 'cloudflare') await _cfSetup(p);\n    if (v == 'nvidia') await _nvSetup(p);")

METHODS=r"""Future<void> _cfSetup(SharedPreferences p) async {
    final a = TextEditingController(text: p.getString('cfAccount') ?? '');
    final t = TextEditingController(text: p.getString('cfToken') ?? '');
    final m = TextEditingController(
        text: p.getString('cfModel') ?? '@cf/black-forest-labs/flux-1-schnell');
    if (!mounted) return;
    final ok = await showDialog<bool>(
      context: context,
      builder: (_) => AlertDialog(
        title: Text('Cloudflare Workers AI'),
        content: SingleChildScrollView(
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            TextField(controller: a, decoration: InputDecoration(labelText: 'Account ID')),
            TextField(
                controller: t,
                obscureText: true,
                decoration: InputDecoration(labelText: 'API token (Workers AI)')),
            TextField(controller: m, decoration: InputDecoration(labelText: 'Model')),
          ]),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: Text('Cancel')),
          FilledButton(onPressed: () => Navigator.pop(context, true), child: Text('Save')),
        ],
      ),
    );
    if (ok != true) return;
    await p.setString('cfAccount', a.text.trim());
    await p.setString('cfToken', t.text.trim());
    await p.setString('cfModel',
        m.text.trim().isEmpty ? '@cf/black-forest-labs/flux-1-schnell' : m.text.trim());
    if (mounted) _toast(context, 'Cloudflare save ho gaya');
  }

  Future<void> _nvSetup(SharedPreferences p) async {
    final m = TextEditingController(
        text: p.getString('nvImgModel') ?? 'black-forest-labs/flux.1-schnell');
    final hasKey = (p.getString('apiKey|${providers['NVIDIA']![0]}') ?? '').isNotEmpty;
    if (!mounted) return;
    final ok = await showDialog<bool>(
      context: context,
      builder: (_) => AlertDialog(
        title: Text('NVIDIA image model'),
        content: SingleChildScrollView(
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            TextField(
                controller: m,
                decoration: InputDecoration(
                    labelText: 'Model path',
                    helperText: 'jaise black-forest-labs/flux.1-schnell')),
            SizedBox(height: 8),
            Text(
                hasKey
                    ? 'NVIDIA ki key AI settings se li jayegi.'
                    : 'Pehle AI settings me NVIDIA provider ki key save karo.',
                style: TextStyle(fontSize: 12.5, color: kFaint)),
          ]),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: Text('Cancel')),
          FilledButton(onPressed: () => Navigator.pop(context, true), child: Text('Save')),
        ],
      ),
    );
    if (ok != true) return;
    await p.setString('nvImgModel',
        m.text.trim().isEmpty ? 'black-forest-labs/flux.1-schnell' : m.text.trim());
    if (mounted) _toast(context, 'NVIDIA image model save ho gaya');
  }

  Future<Uint8List> _imgCloudflare(String prompt, SharedPreferences p) async {
    final acc = p.getString('cfAccount') ?? '';
    final tok = p.getString('cfToken') ?? '';
    if (acc.isEmpty || tok.isEmpty) {
      throw 'Cloudflare Account ID aur token save nahi hai (Image engine me Cloudflare chuno)';
    }
    final model = p.getString('cfModel') ?? '@cf/black-forest-labs/flux-1-schnell';
    final body = model.contains('flux')
        ? <String, dynamic>{'prompt': prompt, 'steps': 4}
        : <String, dynamic>{'prompt': prompt};
    final r = await http
        .post(Uri.parse('https://api.cloudflare.com/client/v4/accounts/$acc/ai/run/$model'),
            headers: {'Authorization': 'Bearer $tok', 'Content-Type': 'application/json'},
            body: jsonEncode(body))
        .timeout(Duration(seconds: 120));
    if (r.statusCode != 200) {
      var msg = utf8.decode(r.bodyBytes, allowMalformed: true);
      if (msg.length > 300) msg = msg.substring(0, 300);
      throw 'Cloudflare ${r.statusCode}: $msg';
    }
    if ((r.headers['content-type'] ?? '').startsWith('image/')) return r.bodyBytes;
    final j = jsonDecode(utf8.decode(r.bodyBytes));
    final res = j['result'];
    final b64 = res is Map ? res['image'] : res;
    if (b64 is! String || b64.isEmpty) throw 'Cloudflare ne image nahi di';
    return base64Decode(b64);
  }

  Future<Uint8List> _imgNvidia(String prompt, SharedPreferences p) async {
    final key = p.getString('apiKey|${providers['NVIDIA']![0]}') ?? '';
    if (key.isEmpty) throw 'NVIDIA key save nahi hai (AI settings me NVIDIA chuno)';
    final model = p.getString('nvImgModel') ?? 'black-forest-labs/flux.1-schnell';
    final body = <String, dynamic>{
      'prompt': prompt,
      'width': 1024,
      'height': 1024,
      'seed': DateTime.now().millisecondsSinceEpoch % 1000000,
      'steps': model.contains('schnell') ? 4 : 30,
    };
    if (model.contains('flux.1-dev')) body['mode'] = 'base';
    final r = await http
        .post(Uri.parse('https://ai.api.nvidia.com/v1/genai/$model'),
            headers: {
              'Authorization': 'Bearer $key',
              'Accept': 'application/json',
              'Content-Type': 'application/json'
            },
            body: jsonEncode(body))
        .timeout(Duration(seconds: 120));
    if (r.statusCode != 200) {
      var msg = utf8.decode(r.bodyBytes, allowMalformed: true);
      if (msg.length > 300) msg = msg.substring(0, 300);
      throw 'NVIDIA ${r.statusCode}: $msg';
    }
    final j = jsonDecode(utf8.decode(r.bodyBytes));
    String? b64;
    if (j['artifacts'] is List && (j['artifacts'] as List).isNotEmpty) {
      final a = j['artifacts'][0];
      if ('${a['finishReason']}' == 'CONTENT_FILTERED') throw 'NVIDIA ne content filter laga diya';
      b64 = a['base64'] as String?;
    } else if (j['image'] is String) {
      b64 = j['image'] as String;
    }
    if (b64 == null || b64.isEmpty) throw 'NVIDIA ne image nahi di';
    return base64Decode(b64);
  }

  Future<void> _pickImgEngine() async {"""
s=rep(s,"Future<void> _pickImgEngine() async {",METHODS)
open(p,'w').write(s)
print('patch37 OK')
