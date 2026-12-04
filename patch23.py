p='lib/main.dart'
s=open(p).read()
def rep(s,a,b):
    assert s.count(a)==1,'anchor count!=1: '+a[:50]
    return s.replace(a,b)
s=rep(s,"Future<void> _toggleAutoRun() async {",r"""Future<void> _toggleRunTarget() async {
    final p = await SharedPreferences.getInstance();
    final gh = (p.getString('runTarget') ?? 'termux') == 'github';
    await p.setString('runTarget', gh ? 'termux' : 'github');
    if (mounted) _toast(context, gh ? 'Run ab Termux me hoga' : 'Run ab GitHub Actions pe hoga');
  }

  Future<void> _toggleAutoRun() async {""")
s=rep(s,"if (v == 'autorun') _toggleAutoRun();","if (v == 'autorun') _toggleAutoRun();\n            if (v == 'runtarget') _toggleRunTarget();")
s=rep(s,"child: _MenuRow(Icons.play_circle_outline_rounded, 'Auto-run ON/OFF')),","child: _MenuRow(Icons.play_circle_outline_rounded, 'Auto-run ON/OFF')),\n            PopupMenuItem(\n                value: 'runtarget',\n                child: _MenuRow(Icons.cloud_queue_rounded, 'Run kahan: Termux / GitHub')),")
i=s.index("Future<Map<String, dynamic>?> _runAgent(")
j=s.index("final cmd = TextEditingController(text: guess);",i)
k=s.find("if ((p.getBool('autoRun') ?? false) &&",i)
pos=k if (k!=-1 and k<j) else j
hook="if ((p.getString('runTarget') ?? 'termux') == 'github') {\n    return _runOnGithub(context, files, guess);\n  }\n  "
s=s[:pos]+hook+s[pos:]
s+=r"""

const _runYml = r'''name: run
on:
  workflow_dispatch:
    inputs:
      folder:
        required: true
      cmd:
        required: true
permissions:
  contents: read
jobs:
  run:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - uses: actions/setup-node@v4
        with:
          node-version: '20'
      - name: run
        working-directory: ${{ inputs.folder }}
        env:
          CMD: ${{ inputs.cmd }}
        run: $CMD
''';

Future<Map<String, dynamic>?> _runOnGithub(
    BuildContext context, Map<String, String> files, String cmd) async {
  final p = await SharedPreferences.getInstance();
  void say(String m) =>
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(m)));
  final token = p.getString('ghToken') ?? '';
  if (token.isEmpty) {
    await _githubSettings(context);
    return null;
  }
  var repo = p.getString('ghRunRepo') ?? '';
  if (repo.isEmpty) {
    final c = TextEditingController();
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text('Run ke liye alag private repo'),
        content: TextField(
            controller: c,
            decoration: InputDecoration(
                labelText: 'user/repo',
                helperText: 'Naya khaali private repo, koi secret nahi')),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: Text('Cancel')),
          TextButton(onPressed: () => Navigator.pop(ctx, true), child: Text('Save')),
        ],
      ),
    );
    final v = c.text.trim();
    if (ok != true || !RegExp(r'^[\w.-]+/[\w.-]+$').hasMatch(v)) return null;
    if (v == (p.getString('ghRepo') ?? '')) {
      say('Ye app wala repo hai. Alag khaali repo use karo.');
      return null;
    }
    repo = v;
    await p.setString('ghRunRepo', repo);
  }
  if (!RegExp(r'^(python|node) [\w./-]+( [\w./=-]+)*$').hasMatch(cmd)) {
    say('GitHub run sirf simple python/node command chalata hai');
    return null;
  }
  final h = {
    'Authorization': 'Bearer $token',
    'Accept': 'application/vnd.github+json',
    'X-GitHub-Api-Version': '2022-11-28',
  };
  final api = 'https://api.github.com/repos/$repo';
  Future<bool> put(String path, String text) async {
    final u = Uri.parse('$api/contents/$path');
    String? sha;
    final g = await http.get(u, headers: h);
    if (g.statusCode == 200) sha = jsonDecode(g.body)['sha'] as String?;
    final r = await http.put(u,
        headers: h,
        body: jsonEncode({
          'message': 'run',
          'content': base64Encode(utf8.encode(text)),
          if (sha != null) 'sha': sha,
        }));
    return r.statusCode == 200 || r.statusCode == 201;
  }

  showDialog(
    context: context,
    barrierDismissible: false,
    builder: (_) => AlertDialog(
      content: Row(children: [
        CircularProgressIndicator(),
        SizedBox(width: 16),
        Expanded(child: Text('GitHub pe chal raha hai...')),
      ]),
    ),
  );
  var log = '';
  var success = false;
  try {
    if (!await put('.github/workflows/run.yml', _runYml)) {
      throw 'Workflow file push nahi hui. Token me repo + workflow permission chahiye.';
    }
    final dir = 'runs/${DateTime.now().millisecondsSinceEpoch}';
    for (final e in files.entries) {
      final n = e.key.replaceAll('\\', '/');
      if (n.startsWith('/') || n.contains('..')) continue;
      if (!await put('$dir/$n', e.value)) throw '${e.key} push nahi hui';
    }
    final info = jsonDecode((await http.get(Uri.parse(api), headers: h)).body);
    final branch = '${info['default_branch'] ?? 'main'}';
    final t0 = DateTime.now().toUtc().subtract(Duration(seconds: 15));
    var started = false;
    for (var i = 0; i < 6 && !started; i++) {
      final d = await http.post(
          Uri.parse('$api/actions/workflows/run.yml/dispatches'),
          headers: h,
          body: jsonEncode({
            'ref': branch,
            'inputs': {'folder': dir, 'cmd': cmd}
          }));
      started = d.statusCode == 204;
      if (!started) await Future.delayed(Duration(seconds: 3));
    }
    if (!started) throw 'Workflow start nahi hua (token me workflow permission hai?)';
    int? runId;
    var status = '';
    var conclusion = '';
    for (var i = 0; i < 80; i++) {
      await Future.delayed(Duration(seconds: 4));
      final r = jsonDecode((await http.get(
              Uri.parse('$api/actions/runs?event=workflow_dispatch&per_page=5'),
              headers: h))
          .body);
      for (final x in (r['workflow_runs'] as List)) {
        if (DateTime.parse('${x['created_at']}').isAfter(t0)) {
          runId = x['id'] as int;
          status = '${x['status']}';
          conclusion = '${x['conclusion']}';
          break;
        }
      }
      if (runId != null && status == 'completed') break;
    }
    if (runId == null || status != 'completed') {
      throw 'Run time pe khatam nahi hua. GitHub ke Actions tab me dekho.';
    }
    final jobs = jsonDecode((await http
            .get(Uri.parse('$api/actions/runs/$runId/jobs'), headers: h))
        .body);
    final jid = (jobs['jobs'] as List).first['id'];
    final lg = await http.get(Uri.parse('$api/actions/jobs/$jid/logs'), headers: h);
    log = utf8.decode(lg.bodyBytes, allowMalformed: true);
    if (log.length > 5000) log = '...' + log.substring(log.length - 5000);
    success = conclusion == 'success';
  } catch (e) {
    log = 'Error: $e';
  }
  Navigator.of(context, rootNavigator: true).pop();
  await showDialog(
    context: context,
    builder: (ctx) => AlertDialog(
      title: Text(success ? '✅ GitHub pe chal gaya' : '⚠️ Run me dikkat'),
      content: SingleChildScrollView(
          child: SelectableText(log, style: TextStyle(fontSize: 11.5))),
      actions: [
        TextButton(
            onPressed: () => Clipboard.setData(ClipboardData(text: log)),
            child: Text('Log copy')),
        TextButton(onPressed: () => Navigator.pop(ctx), child: Text('Band')),
      ],
    ),
  );
  return {'files': files, 'success': success};
}
"""
open(p,'w').write(s)
print('patch23 OK')
