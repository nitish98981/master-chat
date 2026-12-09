import re
p='lib/main.dart'
s=open(p).read()
def rep(t,x,y):
    assert t.count(x)==1,'anchor count!=1: '+x[:60]
    return t.replace(x,y)

s=rep(s,"if (r.statusCode == 404) {","if (r.statusCode == 404 || r.statusCode == 410) {")
s=rep(s,"'NVIDIA': ['https://integrate.api.nvidia.com/v1', 'meta/llama-3.3-70b-instruct'],","'NVIDIA': ['https://integrate.api.nvidia.com/v1', 'moonshotai/kimi-k3.1-pro'],")

a=s.index("Future<Uint8List> _imgCloudflare(String prompt, SharedPreferences p) async {")
b=s.index("Future<Uint8List> _imgNvidia(String prompt, SharedPreferences p) async {",a)
NEW=r"""Future<Uint8List> _imgCloudflare(String prompt, SharedPreferences p) async {
    final acc = (p.getString('cfAccount') ?? '').trim();
    final tok = (p.getString('cfToken') ?? '')
        .trim()
        .replaceFirst(RegExp(r'^Bearer\s+', caseSensitive: false), '');
    if (acc.isEmpty || tok.isEmpty) {
      throw 'Cloudflare Account ID aur token save nahi hai (Image engine me Cloudflare chuno)';
    }
    final model = p.getString('cfModel') ?? '@cf/black-forest-labs/flux-1-schnell';
    final uri = Uri.parse('https://api.cloudflare.com/client/v4/accounts/$acc/ai/run/$model');
    http.Response r;
    if (model.contains('flux-2')) {
      final req = http.MultipartRequest('POST', uri)
        ..headers['Authorization'] = 'Bearer $tok'
        ..fields['prompt'] = prompt
        ..fields['width'] = '1024'
        ..fields['height'] = '1024';
      if (model.contains('flux-2-dev')) req.fields['steps'] = '25';
      final sr = await req.send().timeout(Duration(seconds: 150));
      r = await http.Response.fromStream(sr);
    } else {
      final body = model.contains('flux')
          ? <String, dynamic>{'prompt': prompt, 'steps': 4}
          : <String, dynamic>{'prompt': prompt};
      r = await http
          .post(uri,
              headers: {'Authorization': 'Bearer $tok', 'Content-Type': 'application/json'},
              body: jsonEncode(body))
          .timeout(Duration(seconds: 120));
    }
    if (r.statusCode != 200) {
      var msg = utf8.decode(r.bodyBytes, allowMalformed: true);
      if (msg.length > 300) msg = msg.substring(0, 300);
      if (r.statusCode == 401 || r.statusCode == 403) {
        throw 'Cloudflare ${r.statusCode}: Account ID ya API token galat hai, ya token me Workers AI permission nahi hai. $msg';
      }
      throw 'Cloudflare ${r.statusCode}: $msg';
    }
    if ((r.headers['content-type'] ?? '').startsWith('image/')) return r.bodyBytes;
    final j = jsonDecode(utf8.decode(r.bodyBytes));
    final res = j['result'];
    final b64 = res is Map ? res['image'] : res;
    if (b64 is! String || b64.isEmpty) throw 'Cloudflare ne image nahi di';
    return base64Decode(b64);
  }

  """
s=s[:a]+NEW+s[b:]

s=rep(s,"throw 'NVIDIA ${r.statusCode}: $msg';","if (r.statusCode == 404) {\n        throw 'NVIDIA ka ye image model tumhari key pe nahi mila (retire ho gaya ya access nahi). $msg';\n      }\n      throw 'NVIDIA ${r.statusCode}: $msg';")
open(p,'w').write(s)
print('patch38 OK')
