import 'dart:convert';
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:http/http.dart' as http;
import 'package:path_provider/path_provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:webview_flutter/webview_flutter.dart';

final ValueNotifier<bool> darkMode = ValueNotifier<bool>(true);

Color kBg = Color(0xFF14161B);
Color kSurface = Color(0xFF1B1E25);
Color kSurface2 = Color(0xFF242833);
Color kLine = Color(0xFF2E333F);
Color kText = Color(0xFFEAECF1);
Color kMuted = Color(0xFF9BA2B0);
Color kFaint = Color(0xFF6B7282);
Color kChat = Color(0xFFA899FF);
Color kCode = Color(0xFF63E6B9);
Color kWarn = Color(0xFFFF9B8A);
Color kCodeBg = Color(0xFF101217);
Color kMono = Color(0xFFD9DCE5);
Color kInline = Color(0xFFE9E2FF);
Color kSynCom = Color(0xFF6C7384);
Color kSynStr = Color(0xFF9BE3B8);
Color kSynNum = Color(0xFFF2B880);
Color kSynKw = Color(0xFFC0B2FF);
Color kSynFn = Color(0xFF7CC4FF);

void _applyPalette(bool dark) {
  if (dark) {
    kBg = Color(0xFF14161B);
    kSurface = Color(0xFF1B1E25);
    kSurface2 = Color(0xFF242833);
    kLine = Color(0xFF2E333F);
    kText = Color(0xFFEAECF1);
    kMuted = Color(0xFF9BA2B0);
    kFaint = Color(0xFF6B7282);
    kChat = Color(0xFFA899FF);
    kCode = Color(0xFF63E6B9);
    kWarn = Color(0xFFFF9B8A);
    kCodeBg = Color(0xFF101217);
    kMono = Color(0xFFD9DCE5);
    kInline = Color(0xFFE9E2FF);
    kSynCom = Color(0xFF6C7384);
    kSynStr = Color(0xFF9BE3B8);
    kSynNum = Color(0xFFF2B880);
    kSynKw = Color(0xFFC0B2FF);
    kSynFn = Color(0xFF7CC4FF);
  } else {
    kBg = Color(0xFFFFFFFF);
    kSurface = Color(0xFFF5F6F9);
    kSurface2 = Color(0xFFECEEF3);
    kLine = Color(0xFFE0E3EA);
    kText = Color(0xFF1A1D23);
    kMuted = Color(0xFF5E6675);
    kFaint = Color(0xFF8A92A0);
    kChat = Color(0xFF6D5BD0);
    kCode = Color(0xFF0E9F74);
    kWarn = Color(0xFFD9503F);
    kCodeBg = Color(0xFFFAFBFC);
    kMono = Color(0xFF24292F);
    kInline = Color(0xFF5B3FC4);
    kSynCom = Color(0xFF8A92A0);
    kSynStr = Color(0xFF1A8F5A);
    kSynNum = Color(0xFFC2610F);
    kSynKw = Color(0xFF6D4AD6);
    kSynFn = Color(0xFF1F6FB8);
  }
}

TextStyle _font(String family, TextStyle base) {
  try {
    return GoogleFonts.getFont(family, textStyle: base);
  } catch (_) {
    return base;
  }
}

TextStyle get _mono => _font('JetBrains Mono',
    TextStyle(fontSize: 13, height: 1.5, color: kMono));

ThemeData _theme(bool dark) {
  final base = dark ? ThemeData.dark(useMaterial3: true) : ThemeData.light(useMaterial3: true);
  return base.copyWith(
    textTheme: base.textTheme.apply(bodyColor: kText, displayColor: kText),
    scaffoldBackgroundColor: kBg,
    colorScheme: dark
        ? ColorScheme.dark(
            primary: kChat,
            secondary: kCode,
            surface: kSurface,
            onSurface: kText,
            surfaceContainerHigh: kSurface2,
          )
        : ColorScheme.light(
            primary: kChat,
            secondary: kCode,
            surface: kSurface,
            onSurface: kText,
            surfaceContainerHigh: kSurface2,
          ),
    appBarTheme: AppBarTheme(
      backgroundColor: kBg,
      foregroundColor: kText,
      surfaceTintColor: Colors.transparent,
      elevation: 0,
      scrolledUnderElevation: 0,
      systemOverlayStyle:
          dark ? SystemUiOverlayStyle.light : SystemUiOverlayStyle.dark,
    ),
    snackBarTheme: SnackBarThemeData(
      behavior: SnackBarBehavior.floating,
      backgroundColor: kSurface2,
      contentTextStyle: TextStyle(color: kText, fontSize: 14),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(14),
        side: BorderSide(color: kLine),
      ),
    ),
  );
}

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  try {
    final p = await SharedPreferences.getInstance();
    darkMode.value = p.getBool('dark') ?? true;
  } catch (_) {}
  runApp(ValueListenableBuilder<bool>(
    valueListenable: darkMode,
    builder: (_, dark, __) {
      _applyPalette(dark);
      return MaterialApp(
        debugShowCheckedModeBanner: false,
        theme: _theme(dark),
        home: ChatScreen(),
      );
    },
  ));
}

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
    'and never waits for keyboard input. '
    'When the user wants a calculator, game, web page, UI or any app that should be seen, '
    'build it as ONE self-contained index.html (CSS and JavaScript inline, no external files) '
    'so it can be opened with the Play button in the app, and do not add a RUN: line for it.';
const reviewPrompt =
    'You are a strict senior code reviewer. Check the code for bugs, syntax errors, '
    'missing imports, wrong logic and edge cases against the request. '
    'If everything is correct, reply exactly in the form: OK: <one short line>. '
    'Otherwise reply in the form: FIX: followed by the full corrected code in a markdown code block '
    'and a one-line list of what you fixed. '
    'If the code uses FILE: lines before code blocks, keep a FILE: line before every corrected file.';

Map<String, List<String>> providers = {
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
  bool _stop = false;
  bool _stick = true;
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

  void _down({bool force = false}) {
    if (force) _stick = true;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_stick && sc.hasClients) sc.jumpTo(sc.position.maxScrollExtent);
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
        .transform(LineSplitter())) {
      if (_stop) throw 'STOP';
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
    _stop = false;
    setState(() {
      msgs.add(Msg('user', text));
      msgs.add(Msg('assistant', ''));
      busy = true;
    });
    _down(force: true);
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
      if ('$e' == 'STOP') {
        reply.text += reply.text.isEmpty ? '⏹ Roka gaya.' : '\n\n⏹ Roka gaya.';
      } else {
        reply.text = 'Error: $e';
      }
    }
    setState(() => busy = false);
    _down();
    _saveHistory();
    if (coding && mounted && !_stop && !reply.text.startsWith('Error:')) {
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

  Future<void> _toggleTheme() async {
    darkMode.value = !darkMode.value;
    try {
      final p = await SharedPreferences.getInstance();
      await p.setBool('dark', darkMode.value);
    } catch (_) {}
  }

  Color get _ac => coding ? kCode : kChat;
  bool _focused = false;

  @override
  Widget build(BuildContext context) {
    final t = Theme.of(context);
    return Theme(
      data: t.copyWith(colorScheme: t.colorScheme.copyWith(primary: _ac)),
      child: Scaffold(
        backgroundColor: kBg,
        appBar: _appBar(),
        body: Column(children: [
          Expanded(
            child: Stack(fit: StackFit.expand, children: [
              msgs.isEmpty
                  ? _welcome()
                  : NotificationListener<ScrollNotification>(
                      onNotification: _onScroll,
                      child: ListView.builder(
                        controller: sc,
                        padding: EdgeInsets.fromLTRB(18, 8, 18, 24),
                        itemCount: msgs.length,
                        itemBuilder: (_, i) => _message(i),
                      ),
                    ),
              if (!_stick && msgs.isNotEmpty)
                Positioned(
                  right: 16,
                  bottom: 12,
                  child: Material(
                    color: kSurface2,
                    shape: CircleBorder(side: BorderSide(color: kLine)),
                    child: InkWell(
                      customBorder: CircleBorder(),
                      onTap: () {
                        _down(force: true);
                        setState(() {});
                      },
                      child: Padding(
                        padding: EdgeInsets.all(10),
                        child: Icon(Icons.keyboard_arrow_down_rounded,
                            size: 22, color: kText),
                      ),
                    ),
                  ),
                ),
            ]),
          ),
          _composer(),
        ]),
      ),
    );
  }

  bool _onScroll(ScrollNotification n) {
    if (n is ScrollUpdateNotification && n.dragDetails == null) return false;
    if (n is ScrollUpdateNotification || n is ScrollEndNotification) {
      final near = n.metrics.maxScrollExtent - n.metrics.pixels < 80;
      if (near != _stick) setState(() => _stick = near);
    }
    return false;
  }

  String _status() {
    if (apiKey.isEmpty) return 'API key abhi nahi daali';
    final prov = providers.entries
        .firstWhere((e) => e.value[0] == baseUrl,
            orElse: () => MapEntry('Custom', ['', '']))
        .key;
    final name = model.split('/').last;
    return prov == 'Custom' ? name : '$name on $prov';
  }

  PreferredSizeWidget _appBar() {
    return AppBar(
      toolbarHeight: 62,
      titleSpacing: 18,
      title: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisSize: MainAxisSize.min,
        children: [
          Row(mainAxisSize: MainAxisSize.min, children: [
            Text('master',
                style: _font(
                    'Bricolage Grotesque',
                    TextStyle(
                        fontSize: 25,
                        fontWeight: FontWeight.w700,
                        letterSpacing: -.8,
                        height: 1.0))),
            SizedBox(width: 7),
            AnimatedContainer(
              duration: Duration(milliseconds: 250),
              width: 8,
              height: 8,
              margin: EdgeInsets.only(top: 6),
              decoration: BoxDecoration(color: _ac, shape: BoxShape.circle),
            ),
          ]),
          SizedBox(height: 4),
          Text(_status(),
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: TextStyle(fontSize: 12, color: kMuted, height: 1.1)),
        ],
      ),
      actions: [
        IconButton(
          tooltip: darkMode.value ? 'Light theme' : 'Dark theme',
          icon: Icon(
              darkMode.value
                  ? Icons.light_mode_outlined
                  : Icons.dark_mode_outlined,
              size: 22),
          onPressed: _toggleTheme,
        ),
        IconButton(
          tooltip: 'Chat saaf karo',
          icon: Icon(Icons.add_comment_outlined, size: 22),
          onPressed: busy ? null : _clear,
        ),
        PopupMenuButton<String>(
          tooltip: 'Menu',
          color: kSurface2,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(16),
            side: BorderSide(color: kLine),
          ),
          icon: Icon(Icons.more_horiz_rounded),
          onSelected: (v) {
            if (v == 'settings') _settings();
            if (v == 'github') _githubSettings(context);
            if (v == 'tavily') _tavilyKeyDialog(context);
          },
          itemBuilder: (_) => [
            PopupMenuItem(
                value: 'settings',
                child: _MenuRow(Icons.tune_rounded, 'AI settings')),
            PopupMenuItem(
                value: 'github',
                child: _MenuRow(Icons.cloud_upload_outlined, 'GitHub push')),
            PopupMenuItem(
                value: 'tavily',
                child: _MenuRow(Icons.travel_explore_rounded, 'Web search key')),
          ],
        ),
        SizedBox(width: 6),
      ],
      bottom: PreferredSize(
        preferredSize: Size.fromHeight(1),
        child: Container(height: 1, color: kLine),
      ),
    );
  }

  Widget _message(int i) {
    final m = msgs[i];
    final me = m.role == 'user';
    final last = i == msgs.length - 1;
    final streaming = busy && last && !me;
    if (me) {
      return Padding(
        padding: EdgeInsets.only(top: 14, bottom: 6),
        child: Align(
          alignment: Alignment.centerRight,
          child: Container(
            constraints: BoxConstraints(
                maxWidth: MediaQuery.of(context).size.width * .8),
            padding: EdgeInsets.symmetric(horizontal: 15, vertical: 11),
            decoration: BoxDecoration(
              color: kSurface2,
              border: Border.all(color: kLine),
              borderRadius: BorderRadius.only(
                topLeft: Radius.circular(18),
                topRight: Radius.circular(18),
                bottomLeft: Radius.circular(18),
                bottomRight: Radius.circular(5),
              ),
            ),
            child: SelectableText(m.text,
                style: _font('Figtree', TextStyle(fontSize: 15.5, height: 1.45))),
          ),
        ),
      );
    }
    return Padding(
      padding: EdgeInsets.only(top: 10, bottom: 14),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        if (m.text.isEmpty)
          (busy && last ? _Dots() : SizedBox.shrink())
        else
          MsgView(m.text, streaming: streaming, accent: _ac),
        if (m.text.isNotEmpty && !streaming) ...[
          ProjectBar(m.text),
          Row(children: [
            _iconBtn(Icons.copy_rounded, 'Copy', () {
              Clipboard.setData(ClipboardData(text: m.text));
              _toast(context, 'Copy ho gaya');
            }, size: 16),
            if (last) _iconBtn(Icons.refresh_rounded, 'Dobara banao', _regen, size: 16),
          ]),
        ],
      ]),
    );
  }

  void _regen() {
    if (busy) return;
    final i = msgs.lastIndexWhere((m) => m.role == 'user');
    if (i < 0) return;
    final t = msgs[i].text;
    setState(() => msgs.removeRange(i, msgs.length));
    ctrl.text = t;
    _send();
  }

  Widget _welcome() {
    return SingleChildScrollView(
      padding: EdgeInsets.fromLTRB(22, 34, 22, 24),
      child: Center(
        child: ConstrainedBox(
          constraints: BoxConstraints(maxWidth: 560),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text('Aaj kya\nbanayein?',
                style: _font(
                    'Bricolage Grotesque',
                    TextStyle(
                        fontSize: 46,
                        height: 1.02,
                        fontWeight: FontWeight.w700,
                        letterSpacing: -1.8))),
            SizedBox(height: 14),
            Text('Poochho, code likhwao, ya poora project chalwa ke dekho.',
                style: TextStyle(fontSize: 16, height: 1.5, color: kMuted)),
            if (apiKey.isEmpty) ...[
              SizedBox(height: 18),
              InkWell(
                onTap: _settings,
                borderRadius: BorderRadius.circular(12),
                child: Container(
                  padding: EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    border: Border.all(color: kWarn),
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: Row(children: [
                    Icon(Icons.key_rounded, size: 18, color: kWarn),
                    SizedBox(width: 10),
                    Expanded(
                      child: Text('Pehle AI ki API key daalo. Yahan dabao.',
                          style: TextStyle(fontSize: 14, color: kWarn)),
                    ),
                  ]),
                ),
              ),
            ],
            SizedBox(height: 32),
            _section('Code likhwao', kCode),
            _prompt('Calculator banao aur chalake dikhao', true),
            _prompt('Todo app ka project banao, 3 files me', true),
            SizedBox(height: 26),
            _section('Seekho aur poochho', kChat),
            _prompt('Python me decorators simple samjhao', false),
            _prompt('Mere liye 7 din ka study plan banao', false),
          ]),
        ),
      ),
    );
  }

  Widget _section(String label, Color c) => Padding(
        padding: EdgeInsets.only(bottom: 4),
        child: Row(children: [
          Container(
              width: 8,
              height: 8,
              decoration: BoxDecoration(color: c, shape: BoxShape.circle)),
          SizedBox(width: 8),
          Text(label,
              style: TextStyle(
                  fontSize: 13.5, fontWeight: FontWeight.w600, color: kMuted)),
        ]),
      );

  Widget _prompt(String text, bool forCode) => InkWell(
        onTap: () => setState(() {
          coding = forCode;
          ctrl.text = text;
          ctrl.selection = TextSelection.collapsed(offset: text.length);
        }),
        child: Container(
          padding: EdgeInsets.symmetric(vertical: 14),
          decoration: BoxDecoration(
              border: Border(bottom: BorderSide(color: kLine))),
          child: Row(children: [
            Expanded(
                child: Text(text,
                    style: TextStyle(fontSize: 15.5, height: 1.35))),
            SizedBox(width: 10),
            Icon(Icons.north_east_rounded, size: 17, color: kFaint),
          ]),
        ),
      );

  Widget _composer() {
    return Container(
      decoration: BoxDecoration(
          color: kBg, border: Border(top: BorderSide(color: kLine))),
      child: SafeArea(
        top: false,
        child: Padding(
          padding: EdgeInsets.fromLTRB(14, 10, 14, 10),
          child: Center(
            child: ConstrainedBox(
              constraints: BoxConstraints(maxWidth: 760),
              child: AnimatedContainer(
                duration: Duration(milliseconds: 160),
                padding: EdgeInsets.fromLTRB(14, 4, 8, 8),
                decoration: BoxDecoration(
                  color: kSurface,
                  borderRadius: BorderRadius.circular(20),
                  border: Border.all(
                      color: _focused ? _ac : kLine,
                      width: _focused ? 1.4 : 1),
                ),
                child: Column(mainAxisSize: MainAxisSize.min, children: [
                  Focus(
                    onFocusChange: (f) => setState(() => _focused = f),
                    child: TextField(
                      controller: ctrl,
                      minLines: 1,
                      maxLines: 6,
                      cursorColor: _ac,
                      textCapitalization: TextCapitalization.sentences,
                      style: _font('Figtree', TextStyle(fontSize: 16, height: 1.4)),
                      decoration: InputDecoration(
                        hintText: coding ? 'Kya banana hai?' : 'Kuch bhi poocho',
                        hintStyle:
                            TextStyle(color: kFaint, fontSize: 15.5),
                        border: InputBorder.none,
                        enabledBorder: InputBorder.none,
                        focusedBorder: InputBorder.none,
                        filled: false,
                        isDense: true,
                        contentPadding:
                            EdgeInsets.fromLTRB(2, 12, 2, 10),
                      ),
                    ),
                  ),
                  Row(children: [
                    _modeSwitch(),
                    if (!coding) ...[
                      SizedBox(width: 8),
                      _seg('Web', Icons.travel_explore_rounded, web, kChat,
                          _toggleWebSearch),
                    ],
                    Spacer(),
                    _sendButton(),
                  ]),
                ]),
              ),
            ),
          ),
        ),
      ),
    );
  }

  Widget _modeSwitch() => Container(
        padding: EdgeInsets.all(3),
        decoration: BoxDecoration(
          color: kBg,
          borderRadius: BorderRadius.circular(17),
          border: Border.all(color: kLine),
        ),
        child: Row(mainAxisSize: MainAxisSize.min, children: [
          _seg('Chat', Icons.chat_bubble_outline_rounded, !coding, kChat,
              busy ? null : () => setState(() => coding = false)),
          _seg('Coding', Icons.terminal_rounded, coding, kCode,
              busy ? null : () => setState(() => coding = true)),
        ]),
      );

  Widget _seg(String label, IconData icon, bool on, Color color,
          VoidCallback? tap) =>
      GestureDetector(
        behavior: HitTestBehavior.opaque,
        onTap: tap,
        child: AnimatedContainer(
          duration: Duration(milliseconds: 200),
          padding: EdgeInsets.symmetric(horizontal: 12, vertical: 8),
          decoration: BoxDecoration(
            color: on ? color.withAlpha(36) : Colors.transparent,
            borderRadius: BorderRadius.circular(14),
          ),
          child: Row(mainAxisSize: MainAxisSize.min, children: [
            Icon(icon, size: 16, color: on ? color : kMuted),
            SizedBox(width: 6),
            Text(label,
                style: TextStyle(
                    fontSize: 13,
                    fontWeight: FontWeight.w600,
                    color: on ? color : kMuted)),
          ]),
        ),
      );

  Widget _sendButton() => GestureDetector(
        onTap: () {
          if (busy) {
            setState(() => _stop = true);
          } else {
            _send();
          }
        },
        child: AnimatedContainer(
          duration: Duration(milliseconds: 200),
          width: 44,
          height: 44,
          decoration: BoxDecoration(
            color: busy ? kSurface2 : _ac,
            borderRadius: BorderRadius.circular(15),
            border: Border.all(color: busy ? kWarn : Colors.transparent),
          ),
          child: Icon(busy ? Icons.stop_rounded : Icons.arrow_upward_rounded,
              size: 23, color: busy ? kWarn : kBg),
        ),
      );

  Future<void> _toggleWebSearch() async {
    var key = (await SharedPreferences.getInstance()).getString('tavilyKey') ?? '';
    if (key.isEmpty) {
      await _tavilyKeyDialog(context);
      key = (await SharedPreferences.getInstance()).getString('tavilyKey') ?? '';
    }
    if (key.isNotEmpty && mounted) setState(() => web = !web);
  }
}

class _MenuRow extends StatelessWidget {
  final IconData icon;
  final String label;
  const _MenuRow(this.icon, this.label);

  @override
  Widget build(BuildContext context) => Row(children: [
        Icon(icon, size: 19, color: kMuted),
        SizedBox(width: 12),
        Text(label, style: TextStyle(fontSize: 14.5)),
      ]);
}

class _Cursor extends StatefulWidget {
  final Color color;
  const _Cursor({required this.color});
  @override
  State<_Cursor> createState() => _CursorState();
}

class _CursorState extends State<_Cursor> with SingleTickerProviderStateMixin {
  late final AnimationController _c = AnimationController(
      vsync: this, duration: Duration(milliseconds: 700))
    ..repeat(reverse: true);

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => FadeTransition(
        opacity: _c,
        child: Container(
          width: 9,
          height: 17,
          decoration: BoxDecoration(
              color: widget.color, borderRadius: BorderRadius.circular(3)),
        ),
      );
}

class _Dots extends StatefulWidget {
  const _Dots();
  @override
  State<_Dots> createState() => _DotsState();
}

class _DotsState extends State<_Dots> with SingleTickerProviderStateMixin {
  late final AnimationController _c = AnimationController(
      vsync: this, duration: Duration(milliseconds: 1100))
    ..repeat();

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  double _wave(double t) => t < .5 ? t * 2 : (1 - t) * 2;

  @override
  Widget build(BuildContext context) => AnimatedBuilder(
        animation: _c,
        builder: (_, __) => Row(mainAxisSize: MainAxisSize.min, children: [
          for (var i = 0; i < 3; i++)
            Container(
              margin: EdgeInsets.only(right: 6, top: 10, bottom: 10),
              width: 8,
              height: 8,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                color: kMuted
                    .withAlpha((70 + 185 * _wave((_c.value - i * .18) % 1.0)).round()),
              ),
            ),
        ]),
      );
}

Widget _iconBtn(IconData i, String tip, VoidCallback onTap,
        {VoidCallback? onLong, double size = 18, Color? color}) =>
    Tooltip(
      message: tip,
      child: InkWell(
        borderRadius: BorderRadius.circular(10),
        onTap: onTap,
        onLongPress: onLong,
        child: Padding(
          padding: EdgeInsets.all(9),
          child: Icon(i, size: size, color: color ?? kMuted),
        ),
      ),
    );

List<InlineSpan> _md(String text) {
  final spans = <InlineSpan>[];
  final re = RegExp(r'\*\*(.+?)\*\*|`([^`\n]+)`|\[([^\]\n]+)\]\(https?://[^)\s]+\)');
  final lines = text.split('\n');
  for (var i = 0; i < lines.length; i++) {
    var line = lines[i];
    var base = TextStyle();
    final h = RegExp(r'^(#{1,6})\s+(.*)$').firstMatch(line);
    if (h != null) {
      line = h.group(2)!;
      final lvl = h.group(1)!.length;
      base = TextStyle(
          fontWeight: FontWeight.w700,
          fontSize: lvl == 1 ? 21 : (lvl == 2 ? 18 : 16.5),
          height: 1.6);
    } else {
      final b = RegExp(r'^(\s*)[-*•]\s+(.*)$').firstMatch(line);
      if (b != null) line = '${b.group(1)}•  ${b.group(2)}';
    }
    var pos = 0;
    for (final m in re.allMatches(line)) {
      if (m.start > pos) {
        spans.add(TextSpan(text: line.substring(pos, m.start), style: base));
      }
      if (m.group(1) != null) {
        spans.add(TextSpan(
            text: m.group(1),
            style: base.copyWith(fontWeight: FontWeight.w700)));
      } else if (m.group(2) != null) {
        spans.add(TextSpan(
            text: m.group(2),
            style: _mono.copyWith(
                fontSize: 13.5,
                backgroundColor: kSurface2,
                color: kInline)));
      } else {
        spans.add(TextSpan(
            text: m.group(3),
            style: base.copyWith(
                color: kChat,
                decoration: TextDecoration.underline,
                decorationColor: kChat)));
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

const _kw = {
  'def', 'class', 'return', 'if', 'elif', 'else', 'for', 'while', 'in',
  'import', 'from', 'as', 'try', 'except', 'finally', 'with', 'lambda',
  'pass', 'break', 'continue', 'raise', 'yield', 'None', 'True', 'False',
  'and', 'or', 'not', 'is', 'async', 'await', 'function', 'const', 'let',
  'var', 'new', 'this', 'null', 'true', 'false', 'undefined', 'export',
  'default', 'switch', 'case', 'void', 'final', 'static', 'extends',
  'implements', 'throw', 'catch', 'late', 'required', 'override', 'typeof',
  'int', 'double', 'String', 'bool', 'print',
};

List<InlineSpan> _highlight(String code, String lang) {
  const skip = {'markdown', 'md', 'text', 'txt', 'plaintext', 'output', 'console', 'json'};
  if (skip.contains(lang) || code.length > 6000) return [TextSpan(text: code)];
  final re = RegExp(
      r'''(#[^\n]*|//[^\n]*)|("(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')|(\b\d+(?:\.\d+)?\b)|(\b[A-Za-z_]\w*\b)''');
  final spans = <InlineSpan>[];
  var pos = 0;
  for (final m in re.allMatches(code)) {
    if (m.start > pos) spans.add(TextSpan(text: code.substring(pos, m.start)));
    final t = m.group(0)!;
    Color? c;
    FontStyle? fs;
    if (m.group(1) != null) {
      c = kSynCom;
      fs = FontStyle.italic;
    } else if (m.group(2) != null) {
      c = kSynStr;
    } else if (m.group(3) != null) {
      c = kSynNum;
    } else if (_kw.contains(t)) {
      c = kSynKw;
    } else if (m.end < code.length && code[m.end] == '(') {
      c = kSynFn;
    }
    spans.add(TextSpan(
        text: t, style: c == null ? null : TextStyle(color: c, fontStyle: fs)));
    pos = m.end;
  }
  if (pos < code.length) spans.add(TextSpan(text: code.substring(pos)));
  return spans;
}

class MsgView extends StatelessWidget {
  final String text;
  final bool streaming;
  final Color accent;
  MsgView(this.text, {this.streaming = false, Color? accent}) : accent = accent ?? kChat;

  @override
  Widget build(BuildContext context) {
    final parts = text.split('```');
    final canPlay = !streaming && (parts.length - 1) ~/ 2 <= 1;
    final out = <Widget>[];
    String? file;
    for (var i = 0; i < parts.length; i++) {
      if (i.isEven) {
        var t = parts[i];
        String? next;
        if (i + 1 < parts.length) {
          final fm = RegExp(r'FILE:\s*[`*]*([\w\-./]+)[`*]*\s*$').firstMatch(t);
          if (fm != null) {
            next = fm.group(1);
            t = t.substring(0, fm.start);
          }
        }
        String? run;
        final runRe =
            RegExp(r'^[ \t]*[`*]*RUN:[ \t]*(.+?)[`*]*[ \t]*$', multiLine: true);
        final rm = runRe.allMatches(t).toList();
        if (rm.isNotEmpty) {
          run = rm.last.group(1)!.trim();
          t = t.replaceAll(runRe, '');
        }
        t = t.trim();
        if (t.isNotEmpty) {
          out.add(Padding(
            padding: EdgeInsets.symmetric(vertical: 4),
            child: SelectableText.rich(TextSpan(
                children: _md(t),
                style: _font('Figtree', TextStyle(fontSize: 15.5, height: 1.55)))),
          ));
        }
        if (run != null) out.add(_RunChip(run));
        file = next;
      } else {
        out.add(CodeBlock(parts[i], file: file, canPlay: canPlay));
        file = null;
      }
    }
    if (streaming) {
      out.add(Padding(
          padding: EdgeInsets.only(top: 6), child: _Cursor(color: accent)));
    }
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: out);
  }
}

class _RunChip extends StatelessWidget {
  final String cmd;
  const _RunChip(this.cmd);

  @override
  Widget build(BuildContext context) => Padding(
        padding: EdgeInsets.symmetric(vertical: 4),
        child: Container(
          padding: EdgeInsets.symmetric(horizontal: 12, vertical: 8),
          decoration: BoxDecoration(
            color: kSurface,
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: kLine),
          ),
          child: Row(mainAxisSize: MainAxisSize.min, children: [
            Icon(Icons.play_arrow_rounded, size: 17, color: kCode),
            SizedBox(width: 6),
            Flexible(
                child: Text(cmd,
                    overflow: TextOverflow.ellipsis,
                    style: _mono.copyWith(fontSize: 13))),
          ]),
        ),
      );
}

class CodeBlock extends StatelessWidget {
  final String raw;
  final String? file;
  final bool canPlay;
  CodeBlock(this.raw, {this.file, this.canPlay = false});

  @override
  Widget build(BuildContext context) {
    const plain = {'', 'text', 'txt', 'plaintext', 'output', 'console', 'bash', 'sh', 'shell', 'code'};
    final nl = raw.indexOf('\n');
    final lang = nl == -1 ? '' : raw.substring(0, nl).trim().toLowerCase();
    final code = nl == -1 ? raw : raw.substring(nl + 1).trimRight();
    final isFile = file != null || !plain.contains(lang);
    final kind = canPlay ? _playKind(lang, file) : null;
    final lines = '\n'.allMatches(code).length + 1;
    final gutter = List.generate(lines, (i) => '${i + 1}').join('\n');
    return Container(
      margin: EdgeInsets.symmetric(vertical: 8),
      clipBehavior: Clip.antiAlias,
      decoration: BoxDecoration(
        color: kCodeBg,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: kLine),
      ),
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        Container(
          decoration: BoxDecoration(
            color: kSurface,
            border: Border(bottom: BorderSide(color: kLine)),
          ),
          padding: EdgeInsets.fromLTRB(14, 2, 4, 2),
          child: Row(children: [
            Expanded(
              child: Text(file ?? (lang.isEmpty ? 'code' : lang),
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(
                      fontSize: 13, color: kMuted, fontWeight: FontWeight.w600)),
            ),
            if (kind != null)
              _playBtn(kind == 'html' ? 'Play' : 'Run', () {
                if (kind == 'html') {
                  _openPreview(context, {'index.html': code}, 'index.html');
                } else {
                  final isPy = kind == 'py';
                  final name = (file ?? (isPy ? 'main.py' : 'main.js')).split('/').last;
                  _runProject(context, {name: code + '\n'});
                }
              }),
            _iconBtn(Icons.copy_rounded, 'Copy', () {
              Clipboard.setData(ClipboardData(text: code));
              _toast(context, 'Copy ho gaya');
            }),
            if (isFile) ...[
              _iconBtn(Icons.download_rounded, 'Save file', () {
                _nextFileName = file;
                _save(context, lang, code);
              }),
              _iconBtn(Icons.cloud_upload_outlined, 'GitHub pe push', () {
                _nextFileName = file;
                _push(context, lang, code);
              }, onLong: () => _githubSettings(context)),
            ],
          ]),
        ),
        SingleChildScrollView(
          scrollDirection: Axis.horizontal,
          padding: EdgeInsets.fromLTRB(12, 12, 16, 12),
          child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(gutter,
                textAlign: TextAlign.right,
                style: _mono.copyWith(color: kFaint)),
            SizedBox(width: 14),
            SelectableText.rich(
                TextSpan(children: _highlight(code, lang), style: _mono)),
          ]),
        ),
      ]),
    );
  }
}

void _toast(BuildContext context, String msg) {
  ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(msg), duration: Duration(seconds: 6)));
}

String? _nextFileName;

String _fileName(String lang, String code) {
  final forced = _nextFileName;
  _nextFileName = null;
  if (forced != null && forced.isNotEmpty) return forced.split('/').last;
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
    final htmls = files.keys.where((k) => k.toLowerCase().endsWith('.html')).toList();
    final htmlMain = htmls.isEmpty
        ? null
        : (htmls.contains('index.html') ? 'index.html' : htmls.first);
    final hasRunnable = files.keys.any((k) => RegExp(r'\.(py|js)$').hasMatch(k));
    return Padding(
      padding: EdgeInsets.only(top: 8),
      child: Wrap(spacing: 8, children: [
        if (htmlMain != null)
          FilledButton.icon(
            onPressed: () => _openPreview(context, files, htmlMain),
            icon: Icon(Icons.play_arrow_rounded),
            label: Text('Play'),
          ),
        if (htmlMain == null || hasRunnable)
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


String? _playKind(String lang, String? file) {
  final f = (file ?? '').toLowerCase();
  if (lang == 'html' || lang == 'htm' || f.endsWith('.html')) return 'html';
  if (lang == 'python' || lang == 'py' || f.endsWith('.py')) return 'py';
  if (lang == 'javascript' || lang == 'js' || lang == 'node' || f.endsWith('.js')) return 'js';
  return null;
}

Widget _playBtn(String label, VoidCallback onTap) => Padding(
      padding: EdgeInsets.only(right: 4),
      child: InkWell(
        borderRadius: BorderRadius.circular(10),
        onTap: onTap,
        child: Container(
          padding: EdgeInsets.symmetric(horizontal: 10, vertical: 6),
          decoration: BoxDecoration(
            color: kCode.withAlpha(34),
            borderRadius: BorderRadius.circular(10),
          ),
          child: Row(mainAxisSize: MainAxisSize.min, children: [
            Icon(Icons.play_arrow_rounded, size: 18, color: kCode),
            SizedBox(width: 3),
            Text(label,
                style: TextStyle(
                    fontSize: 13, fontWeight: FontWeight.w700, color: kCode)),
          ]),
        ),
      ),
    );

String _inlineHtml(Map<String, String> files, String main) {
  var html = files[main] ?? '';
  String? find(String ref) {
    final n = ref.replaceFirst(RegExp(r'^\./'), '');
    return files[n] ?? files[n.split('/').last];
  }

  html = html.replaceAllMapped(
      RegExp(r'''<link[^>]*href=["']([^"']+)["'][^>]*>''', caseSensitive: false),
      (m) {
    final tag = m.group(0)!;
    if (!tag.toLowerCase().contains('stylesheet')) return tag;
    final css = find(m.group(1)!);
    return css == null ? tag : '<style>\n' + css + '\n</style>';
  });
  html = html.replaceAllMapped(
      RegExp(r'''<script([^>]*)src=["']([^"']+)["']([^>]*)>\s*</script>''', caseSensitive: false),
      (m) {
    final js = find(m.group(2)!);
    return js == null ? m.group(0)! : '<script>\n' + js + '\n</script>';
  });
  if (!html.toLowerCase().contains('viewport')) {
    html = html.replaceFirstMapped(RegExp(r'<head[^>]*>', caseSensitive: false),
        (m) => m.group(0)! + '<meta name="viewport" content="width=device-width, initial-scale=1">');
  }
  return html;
}

void _openPreview(BuildContext context, Map<String, String> files, String main) {
  Navigator.of(context).push(MaterialPageRoute(
      builder: (_) => PreviewScreen(main, _inlineHtml(files, main))));
}

class PreviewScreen extends StatefulWidget {
  final String title;
  final String html;
  PreviewScreen(this.title, this.html);
  @override
  State<PreviewScreen> createState() => _PreviewScreenState();
}

class _PreviewScreenState extends State<PreviewScreen> {
  late final WebViewController _c = WebViewController()
    ..setJavaScriptMode(JavaScriptMode.unrestricted)
    ..setBackgroundColor(Colors.white)
    ..loadHtmlString(widget.html);
  bool _showCode = false;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: kBg,
      appBar: AppBar(
        title: Text(widget.title, style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600)),
        actions: [
          IconButton(
            tooltip: _showCode ? 'Preview' : 'Code dekho',
            icon: Icon(_showCode ? Icons.play_arrow_rounded : Icons.code_rounded),
            onPressed: () => setState(() => _showCode = !_showCode),
          ),
          IconButton(
            tooltip: 'Reload',
            icon: Icon(Icons.refresh_rounded),
            onPressed: () {
              setState(() => _showCode = false);
              _c.loadHtmlString(widget.html);
            },
          ),
        ],
        bottom: PreferredSize(
          preferredSize: Size.fromHeight(1),
          child: Container(height: 1, color: kLine),
        ),
      ),
      body: SafeArea(
        child: _showCode
            ? SingleChildScrollView(
                padding: EdgeInsets.all(14),
                child: SelectableText(widget.html, style: _mono),
              )
            : WebViewWidget(controller: _c),
      ),
    );
  }
}
