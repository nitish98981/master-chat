import 'dart:io';
import 'package:flutter/services.dart';
import 'package:path_provider/path_provider.dart';
import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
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
    'well-structured code. Put code in markdown code blocks and keep explanations short.';
const reviewPrompt =
    'You are a strict senior code reviewer. Check the code for bugs, syntax errors, '
    'missing imports, wrong logic and edge cases against the request. '
    'If everything is correct, reply exactly in the form: OK: <one short line>. '
    'Otherwise reply in the form: FIX: followed by the full corrected code in a markdown code block '
    'and a one-line list of what you fixed.';

class ChatScreen extends StatefulWidget {
  @override
  State<ChatScreen> createState() => _ChatScreenState();
}

class _ChatScreenState extends State<ChatScreen> {
  final msgs = <Msg>[];
  final ctrl = TextEditingController();
  bool busy = false;
  bool coding = false;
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
      apiKey = p.getString('apiKey') ?? '';
      model = p.getString('model') ?? model;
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
    final reply = msgs.last;
    final history = msgs
        .where((m) => m != reply)
        .map((m) => {'role': m.role, 'content': m.text})
        .toList();
    try {
      if (!coding) {
        await _call(history, onToken: (t) => setState(() => reply.text += t));
      } else {
        final code = await _call(
          [
            {'role': 'system', 'content': codingPrompt},
            ...history
          ],
          onToken: (t) => setState(() => reply.text += t),
        );
        const status = '\n\n🔍 Check kar raha hoon...';
        setState(() => reply.text += status);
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
  }

  void _settings() {
    final b = TextEditingController(text: baseUrl);
    final k = TextEditingController(text: apiKey);
    final m = TextEditingController(text: model);
    showDialog(
      context: context,
      builder: (_) => AlertDialog(
        title: Text('Settings'),
        content: Column(mainAxisSize: MainAxisSize.min, children: [
          TextField(controller: b, decoration: InputDecoration(labelText: 'Base URL')),
          TextField(controller: k, obscureText: true, decoration: InputDecoration(labelText: 'API key')),
          TextField(controller: m, decoration: InputDecoration(labelText: 'Model')),
        ]),
        actions: [
          TextButton(
            onPressed: () async {
              final p = await SharedPreferences.getInstance();
              await p.setString('baseUrl', b.text.trim());
              await p.setString('apiKey', k.text.trim());
              await p.setString('model', m.text.trim());
              setState(() {
                baseUrl = b.text.trim();
                apiKey = k.text.trim();
                model = m.text.trim();
              });
              Navigator.pop(context);
            },
            child: Text('Save'),
          ),
        ],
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
          IconButton(icon: Icon(Icons.settings), onPressed: _settings),
        ],
      ),
      body: Column(children: [
        Expanded(
          child: ListView.builder(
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
                  child: MsgView(m.text.isEmpty ? '...' : m.text),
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
                    child: SelectableText(parts[i].trim())))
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
    final nl = raw.indexOf('\n');
    final lang = nl == -1 ? '' : raw.substring(0, nl).trim().toLowerCase();
    final code = nl == -1 ? raw : raw.substring(nl + 1).trimRight();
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
            TextButton(
                onPressed: () => _save(context, lang, code),
                child: Text('Save file')),
            TextButton(
                onPressed: () => _push(context, lang, code),
                onLongPress: () => _githubSettings(context),
                child: Text('Push')),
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

Future<void> _save(BuildContext context, String lang, String code) async {
  const ext = {
    'python': 'py', 'py': 'py', 'dart': 'dart', 'javascript': 'js',
    'js': 'js', 'typescript': 'ts', 'html': 'html', 'css': 'css',
    'bash': 'sh', 'sh': 'sh', 'java': 'java', 'cpp': 'cpp', 'c': 'c',
    'json': 'json', 'kotlin': 'kt',
  };
  final first = code.split('\n').first;
  final m = RegExp(r'^\s*(?:#|//)\s*([\w\-]+\.\w+)\s*$').firstMatch(first);
  final name = m?.group(1) ??
      'master_${DateTime.now().millisecondsSinceEpoch}.${ext[lang] ?? 'txt'}';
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

String _fileName(String lang, String code) {
  const ext = {
    'python': 'py', 'py': 'py', 'dart': 'dart', 'javascript': 'js',
    'js': 'js', 'typescript': 'ts', 'html': 'html', 'css': 'css',
    'bash': 'sh', 'sh': 'sh', 'java': 'java', 'cpp': 'cpp', 'c': 'c',
    'json': 'json', 'kotlin': 'kt',
  };
  final first = code.split('\n').first;
  final m = RegExp(r'^\s*(?:#|//)\s*([\w\-]+\.\w+)\s*$').firstMatch(first);
  return m?.group(1) ??
      'master_${DateTime.now().millisecondsSinceEpoch}.${ext[lang] ?? 'txt'}';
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
