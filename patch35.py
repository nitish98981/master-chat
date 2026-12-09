import re
p='lib/main.dart'
s=open(p).read()
def rep(s,a,b):
    assert s.count(a)==1,'anchor count!=1: '+a[:60]
    return s.replace(a,b)

pat=r"if \(_imgMode && text\.isNotEmpty\) \{\s*ctrl\.clear\(\);\s*await _chatImage\(text\);\s*return;\s*\}"
assert len(re.findall(pat,s))==1,'image mode anchor count!=1 (patch31 laga hai?)'
new=("if (_imgMode && text.isNotEmpty) {\n      ctrl.clear();\n      await _chatImage(text);\n      return;\n    }\n"
     "    if (!_imgMode && !coding && _att.isEmpty && _looksLikeImage(text)) {\n"
     "      final yes = await _confirm('Image banau?', 'Ye image ki request lag rahi hai. Pollinations se image banau?\\n(Nahi = AI text me jawab dega)');\n"
     "      if (yes) {\n        ctrl.clear();\n        await _chatImage(text);\n        return;\n      }\n    }")
s=re.sub(pat,lambda m:new,s)

s=rep(s,"Future<void> _toggleAuto() async {",r"""bool _looksLikeImage(String t) {
    final l = t.toLowerCase();
    if (l.length > 200) return false;
    final noun = RegExp(r'\b(image|images|photo|pic|picture|tasveer|wallpaper|logo|poster|painting)\b');
    final verb = RegExp(r'\b(banao|bana do|bana de|banaiye|generate|generator|create|draw|dikhao|karo)\b');
    final howto = RegExp(r'\b(kaise|how|code|app|api|python|script|program|tool|website)\b');
    return noun.hasMatch(l) && verb.hasMatch(l) && !howto.hasMatch(l);
  }

  Future<void> _toggleAuto() async {""")
open(p,'w').write(s)
print('patch35 OK')
