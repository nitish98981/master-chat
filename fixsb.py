import os, re, json, base64
raw=os.environ.get('SB_URL','').strip()
k=os.environ.get('SB_KEY','').strip()
u=''
if raw:
    m=re.match(r'^(https://[A-Za-z0-9.\-]+)(/.*)?$',raw)
    assert m,'URL galat (https://xxxx.supabase.co jaisa hona chahiye)'
    u=m.group(1)
    assert 'TUMHARA' not in u,'Ye placeholder hai, asli project URL daalo'
if k:
    assert not k.startswith('sb_secret_'),'Ye SECRET key hai. Sirf publishable (ya anon) key use karo'
    assert re.fullmatch(r'[A-Za-z0-9._\-]+',k),'Key me galat akshar hain'
    assert 'TUMHARI' not in k,'Ye placeholder hai, asli key daalo'
    if k.startswith('eyJ'):
        try:
            pl=k.split('.')[1]; pl+='='*(-len(pl)%4)
            role=json.loads(base64.urlsafe_b64decode(pl)).get('role')
        except Exception:
            role=None
        assert role!='service_role','Ye service_role key hai. Sirf anon/publishable key use karo'
assert bool(u)==bool(k),'URL aur key dono daalo, ya dono khaali chhodo (Enter)'
p='lib/main.dart'
s=open(p).read()
s,n1=re.subn(r"^const kSbUrl = '.*';$","const kSbUrl = '%s';"%u,s,flags=re.M)
s,n2=re.subn(r"^const kSbKey = '.*';$","const kSbKey = '%s';"%k,s,flags=re.M)
assert n1==1 and n2==1,'const kSbUrl/kSbKey line nahi mili (patch40 laga hai?)'
open(p,'w').write(s)
print('theek kiya:', 'URL (%s) aur key app me bake'%u if (u and k) else 'khaali rakha, app me daalna padega')
