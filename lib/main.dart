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

class ChatScreen extends StatefulWidget {
  @override
  State<ChatScreen> createState() => _ChatScreenState();
}

class _ChatScreenState extends State<ChatScreen> {
  final msgs = <Msg>[];
  final ctrl = TextEditingController();
  bool busy = false;
  String baseUrl = 'https://api.groq.com/openai/v1';
  String apiKey = '';
  String model = 'llama-3.3-70b-versatile';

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
    try {
      final url = baseUrl.replaceAll(RegExp(r'/+$'), '');
      final req = http.Request('POST', Uri.parse('$url/chat/completions'));
      req.headers.addAll({
        'Content-Type': 'application/json',
        'Authorization': 'Bearer $apiKey',
      });
      req.body = jsonEncode({
        'model': model,
        'stream': true,
        'messages': msgs
            .where((m) => m != reply)
            .map((m) => {'role': m.role, 'content': m.text})
            .toList(),
      });
      final res = await http.Client().send(req);
      if (res.statusCode != 200) {
        reply.text =
            'Error ${res.statusCode}: ${await res.stream.bytesToString()}';
      } else {
        await for (final line in res.stream
            .transform(utf8.decoder)
            .transform(const LineSplitter())) {
          if (!line.startsWith('data: ')) continue;
          final d = line.substring(6).trim();
          if (d == '[DONE]') break;
          final ch = jsonDecode(d)['choices'];
          if (ch == null || ch.isEmpty) continue;
          final t = ch[0]['delta']['content'];
          if (t != null) setState(() => reply.text += t);
        }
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
        title: Text('Master Chat'),
        actions: [IconButton(icon: Icon(Icons.settings), onPressed: _settings)],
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
                      maxWidth: MediaQuery.of(context).size.width * 0.85),
                  decoration: BoxDecoration(
                    color: me ? Color(0xFF2F2F2F) : Colors.transparent,
                    borderRadius: BorderRadius.circular(16),
                  ),
                  child: SelectableText(m.text.isEmpty ? '...' : m.text),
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
                    hintText: 'Kuch bhi poocho...',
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
