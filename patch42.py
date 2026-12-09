p='lib/main.dart'
s=open(p).read()
def rep(t,x,y):
    assert t.count(x)==1,'anchor count!=1: '+x[:60]
    return t.replace(x,y)
s=rep(s,"final snap = _syncSnapshot(p);",r"""final snap = _syncSnapshot(p);
      final localN = snap.length;
      final oldEnv = await SbApi.load();
      if (oldEnv != null) {
        Map<String, dynamic> old;
        try {
          old = Map<String, dynamic>.from(jsonDecode(await _syncDec(oldEnv, ph)));
        } catch (_) {
          throw 'Cloud me pehle se doosri passphrase ka backup hai. Sahi passphrase daalo, ya "Cloud backup delete" karke naya banao';
        }
        for (final e in old.entries) {
          if (!snap.containsKey(e.key) && _syncKeyOk(e.key)) snap[e.key] = e.value;
        }
      }""")
s=rep(s,"setState(() => note = 'Backup ho gaya (${snap.length} cheezein, encrypted).');","setState(() => note = 'Backup ho gaya: phone ki $localN cheezein, cloud me kul ${snap.length} (cloud ki purani cheezein bachi rahi).');")
open(p,'w').write(s)
print('patch42 OK')
