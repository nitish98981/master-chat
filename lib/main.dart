import 'package:flutter/material.dart';

void main() => runApp(const MasterChat());

class MasterChat extends StatelessWidget {
  const MasterChat({super.key});
  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      theme: ThemeData.dark(useMaterial3: true),
      home: const Scaffold(
        body: Center(child: Text('Master Chat chal gaya!')),
      ),
    );
  }
}
