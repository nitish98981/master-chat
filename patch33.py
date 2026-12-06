p='lib/main.dart'
s=open(p).read()
i=s.index("class _VoiceScreenState")
for a,b in [("pauseFor: Duration(seconds: 1),","pauseFor: Duration(milliseconds: 3000),"),
            ("listenFor: Duration(seconds: 30),","listenFor: Duration(seconds: 60),")]:
    assert s.count(a)>=1,'anchor nahi mila: '+a
    j=s.index(a,i)
    s=s[:j]+b+s[j+len(a):]
open(p,'w').write(s)
print('patch33 OK')
