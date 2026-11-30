import 'dart:convert';
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:http/http.dart' as http;
import 'package:path_provider/path_provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() => runApp(MaterialApp(
      debugShowCheckedModeBanner: false,
      theme: ThemeData.dark(useMaterial3: true),
      home: ChatScreen(),
    ));

class Msg {
  final String role;
  String text;
  Msg(this.role, this.text);
}

const codingPrompt =
    'You are Master Coding, an expert programmer. Write complete, working, '
    'well-structured code. Put code in markdown code blocks and keep explanations short. '
    'When the user asks for a project, a runnable program or several files, put EACH file in its own code block, '
    'and write a line starting with FILE: then the relative path (for example FILE: src/main.py) '
    'immediately before each block, with no other text between that line and the block. '
    'Use only relative paths and include every needed file (README, requirements, etc). '
    'If the program can be run to test it, finish your reply with a last line RUN: followed by the command '
    '(python or node only), for example RUN: python main.py. Choose a command that finishes by itself '
    'and never waits for keyboard input.';
const reviewPrompt =
    'You are a strict senior code reviewer. Check the code for bugs, syntax errors, '
    'missing imports, wrong logic and edge cases against the request. '
    'If everything is correct, reply exactly in the form: OK: <one short line>. '
    'Otherwise reply in the form: FIX: followed by the full corrected code in a markdown code block '
    'and a one-line list of what you fixed. '
    'If the code uses FILE: lines before code blocks, keep a FILE: line before every corrected file.';

const Map<String, List<String>> providers = {
  'Groq': ['https://api.groq.com/openai/v1', 'openai/gpt-oss-120b'],
  'OpenRouter': ['https://openrouter.ai/api/v1', 'openai/gpt-oss-120b:free'],
  'OpenAI': ['https://api.openai.com/v1', 'gpt-4o-mini'],
  'Custom': ['', ''],
};

class ChatScreen extends StatefulWidget {
  @override
  State<ChatScreen> createState() => _ChatScreenState();
}

class _ChatScreenState extends State<ChatScreen> {
  final msgs = <Msg>[];
  final ctrl = TextEditingController();
  final sc = ScrollController();
  bool busy = false;
  bool coding = false;
  bool web = false;
  String baseUrl = 'https://api.groq.com/openai/v1';
  String apiKey = '';
  String model = 'openai/gpt-oss-120b';

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final p = await SharedPreferences.getInstance();
    setState(() {
      baseUrl = p.getString('baseUrl') ?? baseUrl;
      model = p.getString('model') ?? model;
      apiKey = p.getString('apiKey|$baseUrl') ?? p.getString('apiKey') ?? '';
      final h = p.getString('history');
      if (h != null) {
        try {
          msgs.addAll((jsonDecode(h) as List).map((e) => Msg(e['role'], e['text'])));
        } catch (_) {}
      }
    });
    _down();
  }

  Future<void> _saveHistory() async {
    final p = await SharedPreferences.getInstance();
    await p.setString('history',
        jsonEncode(msgs.map((m) => {'role': m.role, 'text': m.text}).toList()));
  }

  void _down() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (sc.hasClients) sc.jumpTo(sc.position.maxScrollExtent);
    });
  }

  Future<String> _call(List<Map<String, String>> messages,
      {void Function(String)? onToken}) async {
    final url = baseUrl.replaceAll(RegExp(r'/+$'), '');
    final req = http.Request('POST', Uri.parse('$url/chat/completions'));
    req.headers.addAll({
      'Content-Type': 'application/json',
      'Authorization': 'Bearer $apiKey',
    });
    req.body = jsonEncode({'model': model, 'stream': true, 'messages': messages});
    final res = await http.Client().send(req);
    if (res.statusCode != 200) {
      throw 'Error ${res.statusCode}: ${await res.stream.bytesToString()}';
    }
    var out = '';
    await for (final line in res.stream
        .transform(utf8.decoder)
        .transform(const LineSplitter())) {
      if (!line.startsWith('data: ')) continue;
      final d = line.substring(6).trim();
      if (d == '[DONE]') break;
      final ch = jsonDecode(d)['choices'];
      if (ch == null || ch.isEmpty) continue;
      final t = ch[0]['delta']['content'];
      if (t != null) {
        out += t;
        onToken?.call(t);
      }
    }
    return out;
  }

  Future<void> _send() async {
    final text = ctrl.text.trim();
    if (text.isEmpty || busy) return;
    if (apiKey.isEmpty) {
      _settings();
      return;
    }
    ctrl.clear();
    setState(() {
      msgs.add(Msg('user', text));
      msgs.add(Msg('assistant', ''));
      busy = true;
    });
    _down();
    final reply = msgs.last;
    final all = msgs
        .where((m) => m != reply)
        .map((m) => {'role': m.role, 'content': m.text})
        .toList();
    final history = all.length > 20 ? all.sublist(all.length - 20) : all;
    void onTok(String t) {
      setState(() => reply.text += t);
      _down();
    }

    try {
      if (!coding) {
        if (!web) {
          await _call(history, onToken: onTok);
        } else {
          await _askWithSearch(history, reply, onTok);
        }
      } else {
        final code = await _call(
          [
            {'role': 'system', 'content': codingPrompt},
            ...history
          ],
          onToken: onTok,
        );
        const status = '\n\n🔍 Check kar raha hoon...';
        setState(() => reply.text += status);
        _down();
        final review = await _call([
          {'role': 'system', 'content': reviewPrompt},
          {'role': 'user', 'content': 'Request:\n$text\n\nCode:\n$code'},
        ]);
        setState(() {
          reply.text = reply.text.replaceFirst(status, '');
          if (review.trim().startsWith('OK')) {
            reply.text += '\n\n✅ Check ho gaya: code sahi hai.';
          } else {
            reply.text +=
                '\n\n🛠️ Check me bugs mile, ye fixed version hai:\n\n' +
                    review.replaceFirst(RegExp(r'^\s*FIX:?'), '').trim();
          }
        });
      }
    } catch (e) {
      reply.text = 'Error: $e';
    }
    setState(() => busy = false);
    _down();
    _saveHistory();
    if (coding && mounted && !reply.text.startsWith('Error:')) {
      await _agentRun(reply);
    }
  }

  Future<void> _askWithSearch(List<Map<String, String>> history, Msg reply,
      void Function(String) onTok) async {
    const sys =
        'You can use web search. If the question needs current or factual information '
        'you do not reliably know, reply with ONLY one line: SEARCH: <short search query>. '
        'Otherwise answer normally.';
    var buf = '';
    var shown = false;
    final first = await _call([
      {'role': 'system', 'content': sys},
      ...history
    ], onToken: (t) {
      buf += t;
      if (shown) {
        onTok(t);
      } else if (buf.trimLeft().length >= 7) {
        if (!buf.trimLeft().startsWith('SEARCH:')) {
          shown = true;
          onTok(buf);
        }
      }
    });
    if (!first.trimLeft().startsWith('SEARCH:')) {
      if (!shown) setState(() => reply.text = first);
      return;
    }
    final m = RegExp(r'SEARCH:\s*(.+)').firstMatch(first);
    final q = (m?.group(1) ?? '').trim();
    setState(() => reply.text = '🔍 Search: $q\n\n');
    _down();
    var results = '';
    try {
      results = await _tavily(q);
    } catch (e) {
      setState(() => reply.text += '⚠️ Search nahi hua: $e\n\n');
      results = 'Search failed.';
    }
    await _call([
      {
        'role': 'system',
        'content':
            'Answer the user using these web search results. Mention source names or URLs briefly. '
                'If the results do not help, say so.\n\n$results'
      },
      ...history
    ], onToken: onTok);
  }

  Future<void> _agentRun(Msg reply) async {
    final files = _parseFiles(reply.text);
    if (files.isEmpty) return;
    final ms = RegExp(r'RUN:\s*`?([^\n`]+)`?').allMatches(reply.text).toList();
    final cmd = ms.isEmpty ? null : ms.last.group(1)!.trim();
    final res = await _runAgent(context, files, cmd);
    if (res == null) return;
    final nf = Map<String, String>.from(res['files']);
    final changed = nf.entries.any((e) => files[e.key] != e.value);
    setState(() {
      if (changed) {
        reply.text += '\n\n🔧 Run ke baad final files:\n\n' +
            nf.entries
                .map((e) => 'FILE: ${e.key}\n```\n${e.value}```')
                .join('\n\n');
      }
      reply.text += res['success'] == true
          ? '\n\n▶️ Run ho gaya, sab theek chala.'
          : '\n\n⚠️ Run me dikkat rahi.';
    });
    _saveHistory();
    _down();
  }

  void _clear() {
    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text('Chat saaf karein?'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: Text('Nahi')),
          TextButton(
            onPressed: () async {
              final p = await SharedPreferences.getInstance();
              await p.remove('history');
              setState(() => msgs.clear());
              Navigator.pop(ctx);
            },
            child: Text('Haan'),
          ),
        ],
      ),
    );
  }

  Future<void> _settings() async {
    final p = await SharedPreferences.getInstance();
    final b = TextEditingController(text: baseUrl);
    final k = TextEditingController(text: apiKey);
    final m = TextEditingController(text: model);
    String prov = providers.entries
        .firstWhere((e) => e.value[0] == baseUrl,
            orElse: () => MapEntry('Custom', ['', '']))
        .key;
    if (!mounted) return;
    showDialog(
      context: context,
      builder: (_) => StatefulBuilder(
        builder: (ctx, setD) => AlertDialog(
          title: Text('Settings'),
          content: SingleChildScrollView(
            child: Column(mainAxisSize: MainAxisSize.min, children: [
              DropdownButton<String>(
                isExpanded: true,
                value: prov,
                items: providers.keys
                    .map((n) => DropdownMenuItem(value: n, child: Text(n)))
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
              TextField(controller: b, decoration: InputDecoration(labelText: 'Base URL')),
              TextField(controller: k, obscureText: true, decoration: InputDecoration(labelText: 'API key')),
              TextField(controller: m, decoration: InputDecoration(labelText: 'Model')),
            ]),
          ),
          actions: [
            TextButton(
              onPressed: () async {
                final url = b.text.trim();
                await p.setString('baseUrl', url);
                await p.setString('model', m.text.trim());
                await p.setString('apiKey|$url', k.text.trim());
                setState(() {
                  baseUrl = url;
                  model = m.text.trim();
                  apiKey = k.text.trim();
                });
                Navigator.pop(ctx);
              },
              child: Text('Save'),
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text(coding ? 'Master Coding' : 'Master Chat'),
        actions: [
          IconButton(
            icon: Icon(coding ? Icons.code : Icons.chat_bubble_outline),
            onPressed: () => setState(() => coding = !coding),
          ),
          GestureDetector(
            onLongPress: () => _tavilyKeyDialog(context),
            child: IconButton(
              icon: Icon(Icons.travel_explore,
                  color: web ? Colors.lightBlueAccent : null),
              onPressed: () async {
                var k = (await SharedPreferences.getInstance())
                        .getString('tavilyKey') ??
                    '';
                if (k.isEmpty) {
                  await _tavilyKeyDialog(context);
                  k = (await SharedPreferences.getInstance())
                          .getString('tavilyKey') ??
                      '';
                }
                if (k.isNotEmpty) setState(() => web = !web);
              },
            ),
          ),
          IconButton(icon: Icon(Icons.delete_outline), onPressed: _clear),
          IconButton(icon: Icon(Icons.settings), onPressed: _settings),
        ],
      ),
      body: Column(children: [
        Expanded(
          child: ListView.builder(
            controller: sc,
            padding: EdgeInsets.all(12),
            itemCount: msgs.length,
            itemBuilder: (_, i) {
              final m = msgs[i];
              final me = m.role == 'user';
              return Align(
                alignment: me ? Alignment.centerRight : Alignment.centerLeft,
                child: Container(
                  margin: EdgeInsets.symmetric(vertical: 4),
                  padding: EdgeInsets.all(12),
                  constraints: BoxConstraints(
                      maxWidth: MediaQuery.of(context).size.width * 0.9),
                  decoration: BoxDecoration(
                    color: me ? Color(0xFF2F2F2F) : Colors.transparent,
                    borderRadius: BorderRadius.circular(16),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      MsgView(m.text.isEmpty ? '...' : m.text),
                      if (!me && !busy) ProjectBar(m.text),
                    ],
                  ),
                ),
              );
            },
          ),
        ),
        SafeArea(
          child: Padding(
            padding: EdgeInsets.all(8),
            child: Row(children: [
              Expanded(
                child: TextField(
                  controller: ctrl,
                  minLines: 1,
                  maxLines: 5,
                  decoration: InputDecoration(
                    hintText: coding ? 'Kya code banana hai?' : 'Kuch bhi poocho...',
                    filled: true,
                    border: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(24),
                        borderSide: BorderSide.none),
                  ),
                ),
              ),
              IconButton(icon: Icon(Icons.arrow_upward), onPressed: _send),
            ]),
          ),
        ),
      ]),
    );
  }
}

List<InlineSpan> _md(String text) {
  final spans = <InlineSpan>[];
  final re = RegExp(r'\*\*(.+?)\*\*|`([^`\n]+)`');
  final lines = text.split('\n');
  for (var i = 0; i < lines.length; i++) {
    var line = lines[i];
    var base = TextStyle();
    final h = RegExp(r'^#{1,6}\s+(.*)$').firstMatch(line);
    if (h != null) {
      line = h.group(1)!;
      base = TextStyle(fontWeight: FontWeight.bold, fontSize: 16);
    }
    var pos = 0;
    for (final m in re.allMatches(line)) {
      if (m.start > pos) {
        spans.add(TextSpan(text: line.substring(pos, m.start), style: base));
      }
      if (m.group(1) != null) {
        spans.add(TextSpan(
            text: m.group(1), style: base.copyWith(fontWeight: FontWeight.bold)));
      } else {
        spans.add(TextSpan(
            text: m.group(2),
            style: base.copyWith(
                fontFamily: 'monospace', backgroundColor: Color(0xFF2A2A2A))));
      }
      pos = m.end;
    }
    if (pos < line.length) {
      spans.add(TextSpan(text: line.substring(pos), style: base));
    }
    if (i < lines.length - 1) spans.add(TextSpan(text: '\n'));
  }
  return spans;
}

class MsgView extends StatelessWidget {
  final String text;
  MsgView(this.text);

  @override
  Widget build(BuildContext context) {
    final parts = text.split('```');
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        for (var i = 0; i < parts.length; i++)
          if (i % 2 == 0)
            (parts[i].trim().isEmpty
                ? SizedBox.shrink()
                : Padding(
                    padding: EdgeInsets.symmetric(vertical: 4),
                    child: SelectableText.rich(
                        TextSpan(children: _md(parts[i].trim())))))
          else
            CodeBlock(parts[i]),
      ],
    );
  }
}

class CodeBlock extends StatelessWidget {
  final String raw;
  CodeBlock(this.raw);

  @override
  Widget build(BuildContext context) {
    const plain = {'', 'text', 'txt', 'plaintext', 'output', 'console', 'bash', 'sh', 'shell', 'code'};
    final nl = raw.indexOf('\n');
    final lang = nl == -1 ? '' : raw.substring(0, nl).trim().toLowerCase();
    final code = nl == -1 ? raw : raw.substring(nl + 1).trimRight();
    final isFile = !plain.contains(lang);
    return Container(
      margin: EdgeInsets.symmetric(vertical: 6),
      decoration: BoxDecoration(
          color: Color(0xFF0D0D0D), borderRadius: BorderRadius.circular(12)),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Padding(
          padding: EdgeInsets.only(left: 12),
          child: Row(children: [
            Text(lang.isEmpty ? 'code' : lang,
                style: TextStyle(fontSize: 12, color: Colors.grey)),
            Spacer(),
            TextButton(
                onPressed: () {
                  Clipboard.setData(ClipboardData(text: code));
                  _toast(context, 'Copy ho gaya');
                },
                child: Text('Copy')),
            if (isFile) ...[
              TextButton(
                  onPressed: () => _save(context, lang, code),
                  child: Text('Save file')),
              TextButton(
                  onPressed: () => _push(context, lang, code),
                  onLongPress: () => _githubSettings(context),
                  child: Text('Push')),
            ],
          ]),
        ),
        SingleChildScrollView(
          scrollDirection: Axis.horizontal,
          padding: EdgeInsets.fromLTRB(12, 0, 12, 12),
          child: SelectableText(code,
              style: TextStyle(fontFamily: 'monospace', fontSize: 13)),
        ),
      ]),
    );
  }
}

void _toast(BuildContext context, String msg) {
  ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(msg), duration: Duration(seconds: 6)));
}

String _fileName(String lang, String code) {
  const ext = {
    'python': 'py', 'py': 'py', 'dart': 'dart', 'javascript': 'js',
    'js': 'js', 'typescript': 'ts', 'html': 'html', 'css': 'css',
    'java': 'java', 'cpp': 'cpp', 'c': 'c', 'json': 'json', 'kotlin': 'kt',
  };
  final first = code.split('\n').first;
  final m = RegExp(r'^\s*(?:#|//)\s*([\w\-]+\.\w+)\s*$').firstMatch(first);
  return m?.group(1) ??
      'master_${DateTime.now().millisecondsSinceEpoch}.${ext[lang] ?? 'txt'}';
}

Future<void> _save(BuildContext context, String lang, String code) async {
  final name = _fileName(lang, code);
  try {
    final dir = await getExternalStorageDirectory() ??
        await getApplicationDocumentsDirectory();
    final f = File('${dir.path}/$name');
    await f.writeAsString(code);
    _toast(context, 'Saved: ${f.path}');
  } catch (e) {
    _toast(context, 'Save error: $e');
  }
}

Future<void> _githubSettings(BuildContext context) async {
  final p = await SharedPreferences.getInstance();
  final t = TextEditingController(text: p.getString('ghToken') ?? '');
  final r = TextEditingController(
      text: p.getString('ghRepo') ?? 'nitish98981/master-chat');
  final f = TextEditingController(text: p.getString('ghFolder') ?? 'generated');
  await showDialog(
    context: context,
    builder: (_) => AlertDialog(
      title: Text('GitHub Push'),
      content: Column(mainAxisSize: MainAxisSize.min, children: [
        TextField(controller: t, obscureText: true, decoration: InputDecoration(labelText: 'GitHub token')),
        TextField(controller: r, decoration: InputDecoration(labelText: 'Repo (user/repo)')),
        TextField(controller: f, decoration: InputDecoration(labelText: 'Folder')),
      ]),
      actions: [
        TextButton(
          onPressed: () async {
            await p.setString('ghToken', t.text.trim());
            await p.setString('ghRepo', r.text.trim());
            await p.setString('ghFolder', f.text.trim());
            Navigator.pop(context);
          },
          child: Text('Save'),
        ),
      ],
    ),
  );
}

Future<void> _push(BuildContext context, String lang, String code) async {
  final p = await SharedPreferences.getInstance();
  final token = p.getString('ghToken') ?? '';
  if (token.isEmpty) {
    await _githubSettings(context);
    return;
  }
  final repo = p.getString('ghRepo') ?? 'nitish98981/master-chat';
  final folder = (p.getString('ghFolder') ?? 'generated')
      .replaceAll(RegExp(r'^/+|/+$'), '');
  final name = _fileName(lang, code);
  final path = folder.isEmpty ? name : '$folder/$name';
  final url = Uri.parse('https://api.github.com/repos/$repo/contents/$path');
  final headers = {
    'Authorization': 'Bearer $token',
    'Accept': 'application/vnd.github+json',
    'Content-Type': 'application/json',
  };
  try {
    final get = await http.get(url, headers: headers);
    String? sha;
    if (get.statusCode == 200) sha = jsonDecode(get.body)['sha'];
    final res = await http.put(url,
        headers: headers,
        body: jsonEncode({
          'message': 'Add $name from Master Chat',
          'content': base64Encode(utf8.encode(code)),
          if (sha != null) 'sha': sha,
        }));
    if (res.statusCode == 200 || res.statusCode == 201) {
      _toast(context, 'Pushed: $repo/$path');
    } else {
      _toast(context, 'Push error ${res.statusCode}: ${res.body}');
    }
  } catch (e) {
    _toast(context, 'Push error: $e');
  }
}

Map<String, String> _parseFiles(String text) {
  final out = <String, String>{};
  final re = RegExp(
      r'FILE:\s*[`*]*([\w\-./]+)[`*]*[ \t]*\n+```[^\n]*\n([\s\S]*?)```');
  for (final m in re.allMatches(text)) {
    final path = m.group(1)!.replaceFirst(RegExp(r'^\./'), '');
    if (path.startsWith('/') || path.contains('..')) continue;
    out[path] = m.group(2)!.trimRight() + '\n';
  }
  return out;
}

class ProjectBar extends StatelessWidget {
  final String text;
  ProjectBar(this.text);

  @override
  Widget build(BuildContext context) {
    final files = _parseFiles(text);
    if (files.isEmpty) return SizedBox.shrink();
    return Padding(
      padding: EdgeInsets.only(top: 8),
      child: Wrap(spacing: 8, children: [
        FilledButton.icon(
          onPressed: () => _runProject(context, files),
          icon: Icon(Icons.play_arrow),
          label: Text('Run & auto-fix'),
        ),
        OutlinedButton.icon(
          onPressed: () => _pushProject(context, files),
          icon: Icon(Icons.cloud_upload_outlined),
          label: Text('Push ${files.length} files'),
        ),
      ]),
    );
  }
}

Future<String?> _ghPut(
    String repo, String token, String path, String content) async {
  final url = Uri.parse('https://api.github.com/repos/$repo/contents/$path');
  final headers = {
    'Authorization': 'Bearer $token',
    'Accept': 'application/vnd.github+json',
    'Content-Type': 'application/json',
  };
  String last = '';
  for (var i = 0; i < 3; i++) {
    try {
      final get = await http.get(url, headers: headers);
      String? sha;
      if (get.statusCode == 200) sha = jsonDecode(get.body)['sha'];
      final res = await http.put(url,
          headers: headers,
          body: jsonEncode({
            'message': 'Add $path from Master Chat',
            'content': base64Encode(utf8.encode(content)),
            if (sha != null) 'sha': sha,
          }));
      if (res.statusCode == 200 || res.statusCode == 201) return null;
      last = '${res.statusCode} ${res.body}';
      if (res.statusCode != 409) return last;
    } catch (e) {
      last = '$e';
    }
    await Future.delayed(Duration(seconds: 1));
  }
  return last;
}

Future<void> _pushProject(
    BuildContext context, Map<String, String> files) async {
  final p = await SharedPreferences.getInstance();
  final token = p.getString('ghToken') ?? '';
  if (token.isEmpty) {
    await _githubSettings(context);
    return;
  }
  final repo = p.getString('ghRepo') ?? 'nitish98981/master-chat';
  final folder = (p.getString('ghFolder') ?? 'generated')
      .replaceAll(RegExp(r'^/+|/+$'), '');
  final nameCtrl = TextEditingController(
      text: 'project-${DateTime.now().millisecondsSinceEpoch ~/ 1000}');
  final ok = await showDialog<bool>(
    context: context,
    builder: (ctx) => AlertDialog(
      title: Text('Project push karein?'),
      content: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            TextField(
                controller: nameCtrl,
                decoration: InputDecoration(labelText: 'Project folder naam')),
            SizedBox(height: 12),
            Text('Files (${files.length}):'),
            for (final k in files.keys)
              Text('• $k', style: TextStyle(fontSize: 13)),
          ],
        ),
      ),
      actions: [
        TextButton(
            onPressed: () => Navigator.pop(ctx, false), child: Text('Cancel')),
        TextButton(
            onPressed: () => Navigator.pop(ctx, true),
            child: Text('Approve & Push')),
      ],
    ),
  );
  if (ok != true) return;
  final proj = nameCtrl.text.trim().replaceAll(RegExp(r'[^\w\-.]'), '-');
  final base = [if (folder.isNotEmpty) folder, proj].join('/');
  var done = 0;
  for (final e in files.entries) {
    final err = await _ghPut(repo, token, '$base/${e.key}', e.value);
    if (err != null) {
      _toast(context, 'Error (${e.key}): $err');
      return;
    }
    done++;
  }
  _toast(context, 'Pushed $done files: $repo/$base');
}

const fixPrompt =
    'You fix code. You get the files, the command that was run and its error output. '
    'Return ONLY the corrected files. For each changed file write a line FILE: relative/path '
    'followed by a code block with the FULL file content. No other text.';

Future<String> _aiCall(List<Map<String, String>> messages) async {
  final p = await SharedPreferences.getInstance();
  final base = (p.getString('baseUrl') ?? 'https://api.groq.com/openai/v1')
      .replaceAll(RegExp(r'/+$'), '');
  final model = p.getString('model') ?? 'openai/gpt-oss-120b';
  final key = p.getString('apiKey|$base') ??
      p.getString('apiKey|${p.getString('baseUrl')}') ??
      p.getString('apiKey') ??
      '';
  final res = await http.post(
    Uri.parse('$base/chat/completions'),
    headers: {
      'Content-Type': 'application/json',
      'Authorization': 'Bearer $key',
    },
    body: jsonEncode({'model': model, 'messages': messages}),
  );
  if (res.statusCode != 200) {
    throw 'AI error ${res.statusCode}: ${utf8.decode(res.bodyBytes)}';
  }
  final j = jsonDecode(utf8.decode(res.bodyBytes));
  return (j['choices'][0]['message']['content'] ?? '').toString();
}

Future<Map<String, dynamic>> _runRemote(
    String token, Map<String, String> files, String command) async {
  final res = await http
      .post(
        Uri.parse('http://127.0.0.1:8765/run'),
        headers: {
          'Authorization': 'Bearer $token',
          'Content-Type': 'application/json',
        },
        body: jsonEncode({'files': files, 'command': command}),
      )
      .timeout(Duration(seconds: 40));
  final j = jsonDecode(utf8.decode(res.bodyBytes));
  if (res.statusCode != 200) throw '${j['error'] ?? res.statusCode}';
  return Map<String, dynamic>.from(j);
}

Future<void> _runProject(
    BuildContext context, Map<String, String> files) async {
  final p = await SharedPreferences.getInstance();
  var guess = 'python main.py';
  if (!files.containsKey('main.py')) {
    final py = files.keys.where((k) => k.endsWith('.py'));
    final js = files.keys.where((k) => k.endsWith('.js'));
    if (py.isNotEmpty) {
      guess = 'python ${py.first}';
    } else if (js.isNotEmpty) {
      guess = 'node ${js.first}';
    }
  }
  final cmd = TextEditingController(text: guess);
  final tok = TextEditingController(text: p.getString('runToken') ?? '');
  final ok = await showDialog<bool>(
    context: context,
    builder: (ctx) => AlertDialog(
      title: Text('Run karein?'),
      content: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Ye code tumhare Termux me chalega. Pehle code dekh lo.',
                style: TextStyle(fontSize: 13)),
            TextField(
                controller: cmd,
                decoration: InputDecoration(labelText: 'Command')),
            TextField(
                controller: tok,
                obscureText: true,
                decoration: InputDecoration(labelText: 'Runner token')),
          ],
        ),
      ),
      actions: [
        TextButton(
            onPressed: () => Navigator.pop(ctx, false), child: Text('Cancel')),
        TextButton(
            onPressed: () => Navigator.pop(ctx, true), child: Text('Run')),
      ],
    ),
  );
  if (ok != true) return;
  await p.setString('runToken', tok.text.trim());
  await showDialog(
    context: context,
    barrierDismissible: false,
    builder: (_) => RunDialog(files, cmd.text.trim(), tok.text.trim()),
  );
}

class RunDialog extends StatefulWidget {
  final Map<String, String> files;
  final String command;
  final String token;
  RunDialog(this.files, this.command, this.token);
  @override
  State<RunDialog> createState() => _RunDialogState();
}

class _RunDialogState extends State<RunDialog> {
  late Map<String, String> files = Map.of(widget.files);
  String log = '';
  bool running = true;
  bool success = false;

  void _add(String s) {
    if (mounted) setState(() => log += s);
  }

  @override
  void initState() {
    super.initState();
    _start();
  }

  Future<void> _start() async {
    try {
      for (var i = 1; i <= 4; i++) {
        _add('▶ Run $i: ${widget.command}\n');
        final r = await _runRemote(widget.token, files, widget.command);
        final out = '${r['stdout']}${r['stderr']}'.trim();
        _add(out.isEmpty ? '(koi output nahi)\n' : '$out\n');
        if (r['code'] == 0) {
          _add('✅ Chal gaya!\n');
          if (mounted) setState(() => success = true);
          break;
        }
        _add('❌ Error (exit ${r['code']})\n');
        if (i == 4) {
          _add('4 koshish ho gayi, ruk gaya.\n');
          break;
        }
        _add('🛠️ AI fix kar raha hai...\n');
        final dump = files.entries
            .map((e) => 'FILE: ${e.key}\n```\n${e.value}```')
            .join('\n\n');
        final reply = await _aiCall([
          {'role': 'system', 'content': fixPrompt},
          {
            'role': 'user',
            'content':
                'Command: ${widget.command}\n\nFiles:\n$dump\n\nOutput/Error:\n$out'
          },
        ]);
        final nf = _parseFiles(reply);
        if (nf.isEmpty) {
          _add('AI ne fixed files nahi di, ruk gaya.\n');
          break;
        }
        files.addAll(nf);
        _add('Updated: ${nf.keys.join(', ')}\n');
      }
    } catch (e) {
      _add('⚠️ $e\n(Connection error ho to Termux me runner chalu karo: python ~/runner.py)\n');
    }
    if (mounted) setState(() => running = false);
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: Text(running ? 'Chal raha hai... ⏳' : success ? 'Ho gaya ✅' : 'Run & auto-fix'),
      content: ConstrainedBox(
        constraints: BoxConstraints(maxHeight: 320, minWidth: double.maxFinite),
        child: SingleChildScrollView(
          child: SelectableText(log,
              style: TextStyle(fontFamily: 'monospace', fontSize: 12)),
        ),
      ),
      actions: [
        TextButton(
            onPressed: () => Clipboard.setData(ClipboardData(text: log)),
            child: Text('Copy log')),
        if (!running && success)
          TextButton(
              onPressed: () => _pushProject(context, files),
              child: Text('Push')),
        TextButton(
            onPressed: running
                ? null
                : () => Navigator.pop(context, {'success': success, 'files': files}),
            child: Text('Close')),
      ],
    );
  }
}

Future<Map<String, dynamic>?> _runAgent(
    BuildContext context, Map<String, String> files, String? command) async {
  final p = await SharedPreferences.getInstance();
  var guess = command ?? 'python main.py';
  if (command == null && !files.containsKey('main.py')) {
    final py = files.keys.where((k) => k.endsWith('.py'));
    final js = files.keys.where((k) => k.endsWith('.js'));
    if (py.isNotEmpty) {
      guess = 'python ${py.first}';
    } else if (js.isNotEmpty) {
      guess = 'node ${js.first}';
    }
  }
  final cmd = TextEditingController(text: guess);
  final tok = TextEditingController(text: p.getString('runToken') ?? '');
  final ok = await showDialog<bool>(
    context: context,
    builder: (ctx) => AlertDialog(
      title: Text('AI ne code likha. Chalayein?'),
      content: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Files: ${files.keys.join(', ')}\nYe tumhare Termux me chalega.',
                style: TextStyle(fontSize: 13)),
            TextField(
                controller: cmd,
                decoration: InputDecoration(labelText: 'Command')),
            TextField(
                controller: tok,
                obscureText: true,
                decoration: InputDecoration(labelText: 'Runner token')),
          ],
        ),
      ),
      actions: [
        TextButton(
            onPressed: () => Navigator.pop(ctx, false), child: Text('Cancel')),
        TextButton(
            onPressed: () => Navigator.pop(ctx, true), child: Text('Run')),
      ],
    ),
  );
  if (ok != true) return null;
  await p.setString('runToken', tok.text.trim());
  return showDialog<Map<String, dynamic>>(
    context: context,
    barrierDismissible: false,
    builder: (_) => RunDialog(files, cmd.text.trim(), tok.text.trim()),
  );
}

Future<String> _tavily(String q) async {
  final p = await SharedPreferences.getInstance();
  final key = p.getString('tavilyKey') ?? '';
  final res = await http.post(
    Uri.parse('https://api.tavily.com/search'),
    headers: {
      'Content-Type': 'application/json',
      'Authorization': 'Bearer $key',
    },
    body: jsonEncode({'query': q, 'max_results': 5, 'include_answer': true}),
  );
  if (res.statusCode != 200) {
    throw 'Tavily ${res.statusCode}: ${utf8.decode(res.bodyBytes)}';
  }
  final j = jsonDecode(utf8.decode(res.bodyBytes));
  final b = StringBuffer();
  if (j['answer'] != null) b.writeln('Summary: ${j['answer']}\n');
  for (final r in (j['results'] as List)) {
    b.writeln('- ${r['title']} (${r['url']})\n  ${r['content']}');
  }
  return b.toString();
}

Future<void> _tavilyKeyDialog(BuildContext context) async {
  final p = await SharedPreferences.getInstance();
  final c = TextEditingController(text: p.getString('tavilyKey') ?? '');
  await showDialog(
    context: context,
    builder: (ctx) => AlertDialog(
      title: Text('Tavily API key'),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text('app.tavily.com se free key lo (card nahi chahiye).',
              style: TextStyle(fontSize: 13)),
          TextField(
              controller: c,
              obscureText: true,
              decoration: InputDecoration(labelText: 'API key (tvly-...)')),
        ],
      ),
      actions: [
        TextButton(
          onPressed: () async {
            await p.setString('tavilyKey', c.text.trim());
            Navigator.pop(ctx);
          },
          child: Text('Save'),
        ),
      ],
    ),
  );
}
