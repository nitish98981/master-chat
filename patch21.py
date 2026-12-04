p='lib/main.dart'
s=open(p).read()
def rep(s,a,b):
    assert s.count(a)==1,'anchor count!=1: '+a[:50]
    return s.replace(a,b)
s=rep(s,"Future<void> _toggleAuto() async {",r"""Future<void> _toggleAutoRun() async {
    final p = await SharedPreferences.getInstance();
    final cur = p.getBool('autoRun') ?? false;
    if (!cur) {
      final ok = await _confirm('Auto-run ON karein?',
          'AI ka likha python/node code bina poochhe tumhare Termux me chalega. Wo files badal ya delete kar sakta hai. Sirf tab ON karo jab tum bharosa karte ho.');
      if (!ok) return;
    }
    await p.setBool('autoRun', !cur);
    if (mounted) _toast(context, !cur ? 'Auto-run ON' : 'Auto-run OFF');
  }

  Future<void> _toggleAuto() async {""")
s=rep(s,"if (v == 'auto') _toggleAuto();","if (v == 'auto') _toggleAuto();\n            if (v == 'autorun') _toggleAutoRun();\n            if (v == 'img') Navigator.push(context, MaterialPageRoute(builder: (_) => ImageStudioScreen()));")
s=rep(s,"child: _MenuRow(Icons.auto_awesome_rounded, 'Auto model ON/OFF')),","child: _MenuRow(Icons.auto_awesome_rounded, 'Auto model ON/OFF')),\n            PopupMenuItem(\n                value: 'autorun',\n                child: _MenuRow(Icons.play_circle_outline_rounded, 'Auto-run ON/OFF')),\n            PopupMenuItem(\n                value: 'img',\n                child: _MenuRow(Icons.image_outlined, 'Image banao')),")

s+=r"""

class ImageStudioScreen extends StatefulWidget {
  @override
  State<ImageStudioScreen> createState() => _ImageStudioScreenState();
}

class _ImageStudioScreenState extends State<ImageStudioScreen> {
  final pc = TextEditingController();
  String? url;
  int size = 1024;

  void _gen() {
    final t = pc.text.trim();
    if (t.isEmpty) return;
    final seed = DateTime.now().millisecondsSinceEpoch % 1000000;
    setState(() => url =
        'https://image.pollinations.ai/prompt/${Uri.encodeComponent(t)}?width=$size&height=$size&nologo=true&model=flux&seed=$seed');
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: kBg,
      appBar: AppBar(backgroundColor: kBg, title: Text('Image banao')),
      body: ListView(padding: EdgeInsets.all(16), children: [
        TextField(
            controller: pc,
            minLines: 2,
            maxLines: 5,
            decoration: InputDecoration(
                hintText: 'Kya banana hai? (English me likho to behtar)')),
        SizedBox(height: 10),
        Wrap(spacing: 8, children: [
          for (final v in [512, 768, 1024])
            ChoiceChip(
                label: Text('$v'),
                selected: size == v,
                onSelected: (_) => setState(() => size = v)),
        ]),
        SizedBox(height: 10),
        FilledButton.icon(
            onPressed: _gen,
            icon: Icon(Icons.auto_awesome_rounded),
            label: Text('Banao')),
        SizedBox(height: 6),
        Text('Free hai: 15 second me ek hi image. Jaldi dobara dabaoge to error aa sakta hai.',
            style: TextStyle(fontSize: 12, color: kFaint)),
        if (url != null) ...[
          SizedBox(height: 12),
          ClipRRect(
            borderRadius: BorderRadius.circular(14),
            child: Image.network(url!,
                key: ValueKey(url),
                loadingBuilder: (c, child, pr) => pr == null
                    ? child
                    : Padding(
                        padding: EdgeInsets.all(40),
                        child: Center(child: CircularProgressIndicator())),
                errorBuilder: (c, e, st) => Padding(
                    padding: EdgeInsets.all(16),
                    child: Text('Image nahi bani. 15 second ruk ke dobara try karo.',
                        style: TextStyle(color: kWarn)))),
          ),
          Wrap(children: [
            TextButton.icon(
                onPressed: () => Clipboard.setData(ClipboardData(text: url!)),
                icon: Icon(Icons.link_rounded),
                label: Text('Link copy')),
            TextButton.icon(
                onPressed: () => launchUrl(Uri.parse(url!),
                    mode: LaunchMode.externalApplication),
                icon: Icon(Icons.open_in_browser_rounded),
                label: Text('Chrome me kholo (save ke liye)')),
          ]),
        ],
      ]),
    );
  }
}
"""
open(p,'w').write(s)
print('patch21 OK')
