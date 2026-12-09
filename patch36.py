import re
p='lib/main.dart'
s=open(p).read()
a=s.index("Future<void> _chatImage(String prompt) async {")
b=s.index("Widget _asstBody(String text, bool streaming) {",a)
blk=s[a:b]
def rep(t,x,y):
    assert t.count(x)==1,'anchor count!=1: '+x[:60]
    return t.replace(x,y)

blk=rep(blk,"final eng = p.getString('imgEngine') ?? 'pollinations';",r"""final eng = p.getString('imgEngine') ?? 'pollinations';
      var finalPrompt = prompt;
      try {
        final recent = msgs.where((m) => m != reply).toList();
        final tail = recent.length > 6 ? recent.sublist(recent.length - 6) : recent;
        final ctxText = tail.map((m) {
          final x = m.text.replaceAll(RegExp(r'\[\[(gen|img|file):[^\]]+\]\]'), '');
          return '${m.role}: ${x.length > 500 ? x.substring(0, 500) : x}';
        }).join('\n');
        final w = await _call([
          {
            'role': 'system',
            'content':
                'You write prompts for an AI image generator. From the user request and the recent chat, write ONE English image prompt (max 60 words) that describes exactly what the user wants (keep style words like anime if asked). Keep it safe for work: fully clothed, no nudity, no gore. Output only the prompt, nothing else.'
          },
          {'role': 'user', 'content': 'Recent chat:\n$ctxText\n\nUser request: $prompt'},
        ], ctx: false, respectStop: false);
        final t = w.trim().replaceAll(RegExp(r'^["`]+|["`]+$'), '');
        if (t.isNotEmpty && t.length < 600) finalPrompt = t;
      } catch (_) {}""")
blk=rep(blk,"{'text': prompt}","{'text': finalPrompt}")
blk=rep(blk,"Uri.encodeComponent(prompt)}?width=1024&height=1024&nologo=true&model=flux&seed=$seed","Uri.encodeComponent(finalPrompt)}?width=1024&height=1024&nologo=true&model=flux&seed=$seed&safe=true&private=true")
blk=rep(blk,"reply.text = '[[gen:${f.path}]]'","reply.text = '[[gen:${f.path}]]\\n\\n🖼️ Prompt: $finalPrompt'")
s=s[:a]+blk+s[b:]
open(p,'w').write(s)
print('patch36 OK')
