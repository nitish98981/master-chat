import re
p='lib/main.dart'
s=open(p).read()
def rep(s,a,b):
    assert s.count(a)==1,'anchor count!=1: '+a[:60]
    return s.replace(a,b)
def rep_re(s,pat,b,what):
    n=len(re.findall(pat,s))
    assert n==1,'regex anchor count!=1 (%d): %s'%(n,what)
    return re.sub(pat,lambda m:b,s)

s=rep(s,"import 'package:url_launcher/url_launcher.dart';","import 'package:url_launcher/url_launcher.dart';\nimport 'package:image_picker/image_picker.dart';\nimport 'package:file_picker/file_picker.dart';")

s=rep_re(s,r"final text = ctrl\.text\.trim\(\);\s*if \(text\.isEmpty \|\| busy\) return;","final text = ctrl.text.trim();\n    if ((text.isEmpty && _att.isEmpty) || busy) return;","_send start")
s=rep(s,"msgs.add(Msg('user', text));","msgs.add(Msg('user', _withAttach(text)));")

s=rep(s,"final body = <String, dynamic>{'model': c[2], 'stream': true, 'messages': out0};","final body = <String, dynamic>{'model': c[2], 'stream': true, 'messages': _mm(out0)};")

s=rep_re(s,r"child: SelectableText\(m\.text,\s*style: _font\('Figtree', TextStyle\(fontSize: 15\.5, height: 1\.45\)\)\),","child: _userBody(m.text),","user bubble")

s=rep(s,"_modeSwitch(),","_attachButton(),\n                    _modeSwitch(),")

METHODS=r"""final List<String> _att = <String>[];

  String _withAttach(String text) {
    if (_att.isEmpty) return text;
    final a = _att.join('\n');
    _att.clear();
    return text.isEmpty ? a : '$a\n$text';
  }

  List<Map<String, dynamic>> _mm(List<Map<String, String>> ms) {
    final re = RegExp(r'\[\[(img|file):([^\]]+)\]\]');
    return ms.map((m) {
      final t = m['content'] ?? '';
      if (m['role'] != 'user' || !re.hasMatch(t)) return <String, dynamic>{...m};
      final imgs = <Map<String, dynamic>>[];
      final extra = StringBuffer();
      for (final x in re.allMatches(t)) {
        final kind = x.group(1);
        final path = x.group(2)!;
        final nm = path.split('/').last.replaceFirst(RegExp(r'^att_\d+_?'), '');
        try {
          final b = File(path).readAsBytesSync();
          if (kind == 'img') {
            final png = b.length > 3 && b[0] == 0x89 && b[1] == 0x50;
            imgs.add({
              'type': 'image_url',
              'image_url': {'url': 'data:image/${png ? 'png' : 'jpeg'};base64,${base64Encode(b)}'}
            });
          } else {
            var c = utf8.decode(b, allowMalformed: true);
            if (c.length > 60000) c = c.substring(0, 60000) + '\n...(kata hua)';
            extra.writeln('\n[File: $nm]\n$c\n');
          }
        } catch (_) {
          extra.writeln('\n[Attachment nahi mila: $nm]');
        }
      }
      final txt = (t.replaceAll(re, '').trim() + extra.toString()).trim();
      if (imgs.isEmpty) return <String, dynamic>{'role': 'user', 'content': txt};
      return <String, dynamic>{
        'role': 'user',
        'content': [
          {'type': 'text', 'text': txt.isEmpty ? 'Is photo ko dekho.' : txt},
          ...imgs
        ]
      };
    }).toList();
  }

  Widget _userBody(String raw) {
    final re = RegExp(r'\[\[(img|file):([^\]]+)\]\]');
    final ms = re.allMatches(raw).toList();
    final style = _font('Figtree', TextStyle(fontSize: 15.5, height: 1.45));
    if (ms.isEmpty) return SelectableText(raw, style: style);
    final clean = raw.replaceAll(re, '').trim();
    return Column(
      crossAxisAlignment: CrossAxisAlignment.end,
      mainAxisSize: MainAxisSize.min,
      children: [
        Wrap(spacing: 6, runSpacing: 6, children: [
          for (final x in ms)
            x.group(1) == 'img'
                ? ClipRRect(
                    borderRadius: BorderRadius.circular(10),
                    child: Image.file(File(x.group(2)!),
                        width: 120,
                        height: 120,
                        fit: BoxFit.cover,
                        errorBuilder: (c, e, st) => Icon(Icons.broken_image_outlined)))
                : Container(
                    padding: EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                    decoration: BoxDecoration(
                        color: kBg,
                        borderRadius: BorderRadius.circular(10),
                        border: Border.all(color: kLine)),
                    child: Row(mainAxisSize: MainAxisSize.min, children: [
                      Icon(Icons.insert_drive_file_outlined, size: 16),
                      SizedBox(width: 6),
                      Text(
                          x.group(2)!.split('/').last.replaceFirst(RegExp(r'^att_\d+_?'), ''),
                          style: TextStyle(fontSize: 13)),
                    ]),
                  ),
        ]),
        if (clean.isNotEmpty) ...[
          SizedBox(height: 8),
          SelectableText(clean, style: style),
        ],
      ],
    );
  }

  Widget _attachButton() => InkWell(
        borderRadius: BorderRadius.circular(18),
        onTap: _attachMenu,
        child: Padding(
          padding: EdgeInsets.all(8),
          child: Row(mainAxisSize: MainAxisSize.min, children: [
            Icon(Icons.attach_file_rounded,
                size: 22, color: _att.isEmpty ? kFaint : _ac),
            if (_att.isNotEmpty)
              Text('${_att.length}',
                  style: TextStyle(color: _ac, fontWeight: FontWeight.w700)),
          ]),
        ),
      );

  Future<void> _attachMenu() async {
    final v = await showModalBottomSheet<String>(
      context: context,
      builder: (ctx) => SafeArea(
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          ListTile(
              leading: Icon(Icons.photo_outlined),
              title: Text('Photo (gallery)'),
              onTap: () => Navigator.pop(ctx, 'photo')),
          ListTile(
              leading: Icon(Icons.camera_alt_outlined),
              title: Text('Camera'),
              onTap: () => Navigator.pop(ctx, 'cam')),
          ListTile(
              leading: Icon(Icons.insert_drive_file_outlined),
              title: Text('File (text / code)'),
              onTap: () => Navigator.pop(ctx, 'file')),
          if (_att.isNotEmpty)
            ListTile(
                leading: Icon(Icons.clear_all_rounded),
                title: Text('Sab attachments hatao (${_att.length})'),
                onTap: () => Navigator.pop(ctx, 'clear')),
        ]),
      ),
    );
    if (v == 'photo') await _pickPhoto(false);
    if (v == 'cam') await _pickPhoto(true);
    if (v == 'file') await _pickFile();
    if (v == 'clear') setState(() => _att.clear());
  }

  Future<void> _pickPhoto(bool cam) async {
    try {
      final x = await ImagePicker().pickImage(
          source: cam ? ImageSource.camera : ImageSource.gallery,
          maxWidth: 1280,
          imageQuality: 80);
      if (x == null) return;
      final bytes = await x.readAsBytes();
      final dir = await getApplicationDocumentsDirectory();
      final out = File('${dir.path}/att_${DateTime.now().millisecondsSinceEpoch}.jpg');
      await out.writeAsBytes(bytes);
      if (mounted) setState(() => _att.add('[[img:${out.path}]]'));
    } catch (e) {
      if (mounted) _toast(context, 'Photo nahi chuni: $e');
    }
  }

  Future<void> _pickFile() async {
    try {
      final f = await FilePicker.pickFile();
      if (f == null) return;
      final bytes = await f.readAsBytes();
      if (bytes.length > 1000000) {
        if (mounted) _toast(context, 'File badi hai (1MB tak)');
        return;
      }
      String txt;
      try {
        txt = utf8.decode(bytes);
      } catch (_) {
        if (mounted) _toast(context, 'Ye text file nahi hai (PDF/binary abhi nahi chalega)');
        return;
      }
      final dir = await getApplicationDocumentsDirectory();
      final nm = f.name.replaceAll(RegExp(r'[^\w.\-]'), '_');
      final out = File('${dir.path}/att_${DateTime.now().millisecondsSinceEpoch}_$nm');
      await out.writeAsString(txt);
      if (mounted) setState(() => _att.add('[[file:${out.path}]]'));
    } catch (e) {
      if (mounted) _toast(context, 'File nahi chuni: $e');
    }
  }

  Future<void> _toggleAuto() async {"""
s=rep(s,"Future<void> _toggleAuto() async {",METHODS)
open(p,'w').write(s)
print('patch30 OK')
