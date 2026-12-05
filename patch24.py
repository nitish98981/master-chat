p='lib/main.dart'
s=open(p).read()
a="['deepseek-v4.1-flash', 'deepseek-v4-flash', 'deepseek-v4'],"
assert s.count(a)==1,'anchor count!=1'
s=s.replace(a,"['claude-fable', 'claude-mythos', 'claude-opus'],\n        "+a)
open(p,'w').write(s)
print('patch24 OK')
