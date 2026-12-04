p='lib/main.dart'
s=open(p).read()
i=s.index("Future<Map<String, dynamic>?> _runAgent(")
a="final cmd = TextEditingController(text: guess);"
j=s.index(a,i)
blk=r"""if ((p.getBool('autoRun') ?? false) &&
      (p.getString('runToken') ?? '').isNotEmpty &&
      RegExp(r'^(python|node) [\w./-]+( [\w./=-]+)*$').hasMatch(guess)) {
    return showDialog<Map<String, dynamic>>(
      context: context,
      barrierDismissible: false,
      builder: (_) => RunDialog(files, guess, p.getString('runToken') ?? ''),
    );
  }
  """
s=s[:j]+blk+s[j:]
open(p,'w').write(s)
print('patch21b OK')
