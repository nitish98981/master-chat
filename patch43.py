p='lib/main.dart'
s=open(p).read()
def rep(t,x,y):
    assert t.count(x)==1,'anchor count!=1: '+x[:60]
    return t.replace(x,y)
s=rep(s,"if (bytes.length > 1000000) {","if (bytes.length > 3000000) {")
s=rep(s,"_toast(context, 'File badi hai (1MB tak)');","_toast(context, 'File badi hai (3MB tak, aur sirf text/code file)');")
s=rep(s,"if (c.length > 60000) c = c.substring(0, 60000) + '\\n...(kata hua)';","if (c.length > 150000) c = c.substring(0, 150000) + '\\n...(file ka baaki hissa kata hua, bahut lambi thi)';")
open(p,'w').write(s)
print('patch43 OK')
