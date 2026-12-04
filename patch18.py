p='lib/main.dart'
s=open(p).read()
def rep(s,a,b):
    assert s.count(a)==1,'anchor count!=1: '+a[:50]
    return s.replace(a,b)
s=rep(s,"Chat(this.id,","bool pinned;\n  Chat(this.id,")
s=rep(s,"this.sumCount = 0})","this.sumCount = 0,\n      this.pinned = false})")
s=rep(s,"'sumCount': sumCount,","'sumCount': sumCount,\n        'pinned': pinned,")
s=rep(s,"sumCount: (j['sumCount'] ?? 0) as int,","sumCount: (j['sumCount'] ?? 0) as int,\n        pinned: j['pinned'] == true,")
s=rep(s,"if (v == 'move') _moveChat(c);","if (v == 'move') _moveChat(c);\n                  if (v == 'pin') _togglePin(c);")
s=rep(s,"child: _MenuRow(Icons.folder_open_rounded, 'Project me rakho')),","child: _MenuRow(Icons.folder_open_rounded, 'Project me rakho')),\n                  PopupMenuItem(\n                      value: 'pin',\n                      child: _MenuRow(c.pinned ? Icons.push_pin : Icons.push_pin_outlined, c.pinned ? 'Unpin' : 'Pin karo')),")
s=rep(s,"Widget _chatTile(Chat c, {double indent = 0}) {","void _togglePin(Chat c) {\n    if (!c.pinned && chats.where((x) => x.pinned).length >= 3) {\n      _toast(context, 'Sirf 3 chats pin ho sakti hain');\n      return;\n    }\n    setState(() => c.pinned = !c.pinned);\n    _saveHistory();\n  }\n\n  Widget _chatTile(Chat c, {double indent = 0}) {")
s=rep(s,"_drawerLabel('PROJECTS'),","if (chats.any((x) => x.pinned)) ...[\n                  _drawerLabel('PINNED'),\n                  for (final c in chats.where((x) => x.pinned)) _chatTile(c),\n                ],\n                _drawerLabel('PROJECTS'),")
s=rep(s,"for (final c in free) _chatTile(c),","for (final c in free.where((x) => !x.pinned)) _chatTile(c),")
open(p,'w').write(s)
print('patch18 OK')
