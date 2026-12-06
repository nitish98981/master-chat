import re
p='lib/main.dart'
s=open(p).read()
def rep(s,a,b):
    assert s.count(a)==1,'anchor count!=1: '+a[:60]
    return s.replace(a,b)

i=s.index("class _VoiceScreenState")
j=s.index("Future<void> _gotText(String t) async {",i)
k=s.index("Future<void> _tap() async {",j)
blk=s[j:k]
assert "if (empties >= 3) {" in blk,'empties anchor nahi mila'
blk=blk.replace("if (empties >= 3) {","if (empties >= 1) {")
pat=r"await Speaker\.say\(reply\);\s*if \(closed \|\| !mounted\) return;\s*_listen\(\);"
assert len(re.findall(pat,blk))==1,'speak anchor count!=1'
blk=re.sub(pat,lambda m:"await Speaker.say(reply);\n    if (closed || !mounted) return;\n    await Future.delayed(Duration(milliseconds: 700));\n    if (closed || !mounted) return;\n    _listen();",blk)
s=s[:j]+blk+s[k:]

s=rep(s,"'Voice', 'Boy ya Girl awaaz', () => showVoiceSettings(ctx)),","'Voice', 'Boy ya Girl awaaz', () => Navigator.push(ctx, MaterialPageRoute(builder: (_) => VoiceSettingsScreen()))),")

s+=r"""

class VoiceSettingsScreen extends StatefulWidget {
  @override
  State<VoiceSettingsScreen> createState() => _VoiceSettingsScreenState();
}

class _VoiceSettingsScreenState extends State<VoiceSettingsScreen> {
  String gender = 'girl';

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    Speaker.stop();
    super.dispose();
  }

  Future<void> _load() async {
    final p = await SharedPreferences.getInstance();
    final v = p.getString('gemVoice') ?? 'Kore';
    if (mounted) setState(() => gender = (v == 'Puck' || v == 'Charon') ? 'boy' : 'girl');
  }

  Future<void> _pick(String g) async {
    final p = await SharedPreferences.getInstance();
    await p.setString('ttsEngine', 'gemini');
    await p.setString('gemVoice', g == 'boy' ? 'Puck' : 'Kore');
    await Speaker.stop();
    if (mounted) setState(() => gender = g);
  }

  Widget _opt(String g, String label, IconData ic) {
    final on = gender == g;
    return Expanded(
      child: InkWell(
        borderRadius: BorderRadius.circular(16),
        onTap: () => _pick(g),
        child: Container(
          padding: EdgeInsets.symmetric(vertical: 24),
          decoration: BoxDecoration(
            color: on ? kCode.withOpacity(.12) : kSurface,
            borderRadius: BorderRadius.circular(16),
            border: Border.all(color: on ? kCode : kLine, width: on ? 1.6 : 1),
          ),
          child: Column(children: [
            Icon(ic, size: 34, color: on ? kCode : kMuted),
            SizedBox(height: 8),
            Text(label,
                style: TextStyle(
                    fontSize: 16, fontWeight: FontWeight.w700, color: on ? kCode : kText)),
          ]),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    const sample = 'Namaste! Main aapki awaaz hoon. Kaisi lag rahi hai?';
    return Scaffold(
      backgroundColor: kBg,
      appBar: AppBar(backgroundColor: kBg, title: Text('Voice')),
      body: ListView(padding: EdgeInsets.all(18), children: [
        Row(children: [
          _opt('boy', 'Boy', Icons.face_6_rounded),
          SizedBox(width: 12),
          _opt('girl', 'Girl', Icons.face_3_rounded),
        ]),
        Container(
          margin: EdgeInsets.only(top: 18),
          padding: EdgeInsets.all(16),
          decoration: BoxDecoration(
              color: kSurface,
              borderRadius: BorderRadius.circular(16),
              border: Border.all(color: kLine)),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text('Awaaz test', style: TextStyle(fontWeight: FontWeight.w700)),
            SizedBox(height: 6),
            Text(sample, style: TextStyle(color: kMuted, height: 1.4)),
            SizedBox(height: 12),
            FilledButton.icon(
                onPressed: () => Speaker.toggle(sample),
                icon: Icon(Icons.volume_up_rounded),
                label: Text('Sunao / Ruko')),
          ]),
        ),
        SizedBox(height: 14),
        Text('Gemini key chahiye (AI settings me Gemini ki key daalo) aur net zaroori hai.',
            style: TextStyle(fontSize: 12.5, color: kFaint, height: 1.4)),
      ]),
    );
  }
}
"""
open(p,'w').write(s)
print('patch34 OK')
