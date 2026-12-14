import 'dart:io';
import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../providers/auth_provider.dart';
import '../../widgets/glass_widgets.dart';

class RegisterScreen extends StatefulWidget {
  const RegisterScreen({super.key});

  @override
  State<RegisterScreen> createState() => _RegisterScreenState();
}

class _RegisterScreenState extends State<RegisterScreen> {
  final _formKey = GlobalKey<FormState>();
  final _username = TextEditingController();
  final _firstName = TextEditingController();
  final _lastName = TextEditingController();
  final _email = TextEditingController();
  final _password = TextEditingController();
  final _rollNo = TextEditingController();
  final _cgpa = TextEditingController(text: '8.00');
  final _backlogs = TextEditingController(text: '0');
  final _phone = TextEditingController();

  String _course = 'B.Tech';
  String _branch = 'CSE';
  String _section = 'A';
  File? _resumeFile;

  @override
  void dispose() {
    _username.dispose();
    _firstName.dispose();
    _lastName.dispose();
    _email.dispose();
    _password.dispose();
    _rollNo.dispose();
    _cgpa.dispose();
    _backlogs.dispose();
    _phone.dispose();
    super.dispose();
  }

  Future<void> _pickResume() async {
    final result = await FilePicker.platform.pickFiles(
      type: FileType.custom,
      allowedExtensions: ['pdf'],
    );
    if (result != null && result.files.single.path != null) {
      setState(() => _resumeFile = File(result.files.single.path!));
    }
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;
    final auth = context.read<AuthProvider>();
    try {
      await auth.registerStudent(
        fields: {
          'username': _username.text.trim(),
          'first_name': _firstName.text.trim(),
          'last_name': _lastName.text.trim(),
          'email': _email.text.trim(),
          'password': _password.text,
          'roll_no': _rollNo.text.trim().toUpperCase(),
          'course': _course,
          'branch': _branch,
          'section': _section,
          'cgpa': _cgpa.text.trim(),
          'active_backlogs': _backlogs.text.trim(),
          'phone': _phone.text.trim(),
        },
        resumeFile: _resumeFile,
      );
      if (mounted) {
        showSnack(context, 'Registration successful! Welcome to F-HIRE.');
        Navigator.pop(context);
      }
    } catch (e) {
      if (mounted) showSnack(context, e.toString(), error: true);
    }
  }

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    final choices = auth.choices;
    final courses = (choices?['courses'] as List?) ??
        [
          {'code': 'B.Tech', 'label': 'B.Tech'},
          {'code': 'M.Tech', 'label': 'M.Tech'},
          {'code': 'BCA', 'label': 'BCA'},
          {'code': 'MCA', 'label': 'MCA'},
          {'code': 'BBA', 'label': 'BBA'},
          {'code': 'MBA', 'label': 'MBA'},
          {'code': 'B.Sc', 'label': 'B.Sc'},
          {'code': 'B.Com', 'label': 'B.Com'},
        ];
    final branches = (choices?['branches'] as List?) ??
        [
          {'code': 'CSE', 'label': 'CSE - Computer Science & Engineering'},
          {'code': 'IT', 'label': 'IT - Information Technology'},
          {'code': 'BCA', 'label': 'BCA - Bachelor of Computer Applications'},
          {'code': 'MCA', 'label': 'MCA - Master of Computer Applications'},
          {'code': 'ECE', 'label': 'ECE - Electronics & Communication'},
          {'code': 'General', 'label': 'General / Management'},
        ];
    final sections = (choices?['sections'] as List?) ??
        [
          {'code': 'A', 'label': 'Section A'},
          {'code': 'B', 'label': 'Section B'},
          {'code': 'C', 'label': 'Section C'},
          {'code': 'D', 'label': 'Section D'},
        ];

    return Scaffold(
      extendBodyBehindAppBar: true,
      appBar: AppBar(
        title: const Text('Student Registration', style: TextStyle(color: Colors.white)),
        iconTheme: const IconThemeData(color: Colors.white),
      ),
      body: GlassBackground(
        authGradient: true,
        child: SafeArea(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(16),
            child: GlassCard(
              padding: const EdgeInsets.all(20),
              child: Form(
                key: _formKey,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    TextFormField(
                      controller: _username,
                      decoration: const InputDecoration(labelText: 'Username *'),
                      validator: (v) => (v == null || v.trim().isEmpty) ? 'Required' : null,
                    ),
                    const SizedBox(height: 12),
                    Row(
                      children: [
                        Expanded(
                          child: TextFormField(
                            controller: _firstName,
                            decoration: const InputDecoration(labelText: 'First Name *'),
                            validator: (v) => (v == null || v.trim().isEmpty) ? 'Required' : null,
                          ),
                        ),
                        const SizedBox(width: 10),
                        Expanded(
                          child: TextFormField(
                            controller: _lastName,
                            decoration: const InputDecoration(labelText: 'Last Name *'),
                            validator: (v) => (v == null || v.trim().isEmpty) ? 'Required' : null,
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 12),
                    TextFormField(
                      controller: _email,
                      keyboardType: TextInputType.emailAddress,
                      decoration: const InputDecoration(labelText: 'Email *'),
                      validator: (v) => (v == null || !v.contains('@')) ? 'Valid email required' : null,
                    ),
                    const SizedBox(height: 12),
                    TextFormField(
                      controller: _password,
                      obscureText: true,
                      decoration: const InputDecoration(labelText: 'Password *'),
                      validator: (v) => (v == null || v.length < 8) ? 'Min 8 characters' : null,
                    ),
                    const SizedBox(height: 12),
                    TextFormField(
                      controller: _rollNo,
                      decoration: const InputDecoration(labelText: 'Roll Number *'),
                      validator: (v) => (v == null || v.trim().isEmpty) ? 'Required' : null,
                    ),
                    const SizedBox(height: 12),
                    DropdownButtonFormField<String>(
                      value: _course,
                      decoration: const InputDecoration(labelText: 'Course *'),
                      items: courses
                          .map((c) => DropdownMenuItem<String>(
                                value: c['code'] as String,
                                child: Text(c['label'] as String),
                              ))
                          .toList(),
                      onChanged: (v) => setState(() => _course = v ?? 'B.Tech'),
                    ),
                    const SizedBox(height: 12),
                    DropdownButtonFormField<String>(
                      value: _branch,
                      decoration: const InputDecoration(labelText: 'Branch *'),
                      items: branches
                          .map((b) => DropdownMenuItem<String>(
                                value: b['code'] as String,
                                child: Text(b['label'] as String, overflow: TextOverflow.ellipsis),
                              ))
                          .toList(),
                      onChanged: (v) => setState(() => _branch = v ?? 'CSE'),
                    ),
                    const SizedBox(height: 12),
                    Row(
                      children: [
                        Expanded(
                          child: DropdownButtonFormField<String>(
                            value: _section,
                            decoration: const InputDecoration(labelText: 'Section *'),
                            items: sections
                                .map((s) => DropdownMenuItem<String>(
                                      value: s['code'] as String,
                                      child: Text(s['label'] as String),
                                    ))
                                .toList(),
                            onChanged: (v) => setState(() => _section = v ?? 'A'),
                          ),
                        ),
                        const SizedBox(width: 10),
                        Expanded(
                          child: TextFormField(
                            controller: _cgpa,
                            keyboardType: const TextInputType.numberWithOptions(decimal: true),
                            decoration: const InputDecoration(labelText: 'CGPA *'),
                          ),
                        ),
                        const SizedBox(width: 10),
                        Expanded(
                          child: TextFormField(
                            controller: _backlogs,
                            keyboardType: TextInputType.number,
                            decoration: const InputDecoration(labelText: 'Backlogs *'),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 12),
                    TextFormField(
                      controller: _phone,
                      keyboardType: TextInputType.phone,
                      decoration: const InputDecoration(labelText: 'Phone *'),
                      validator: (v) => (v == null || v.trim().isEmpty) ? 'Required' : null,
                    ),
                    const SizedBox(height: 12),
                    OutlinedButton.icon(
                      onPressed: _pickResume,
                      icon: const Icon(Icons.picture_as_pdf),
                      label: Text(
                        _resumeFile == null
                            ? 'Upload Resume PDF (Optional)'
                            : 'Selected: ${_resumeFile!.path.split(Platform.pathSeparator).last}',
                      ),
                    ),
                    const SizedBox(height: 18),
                    SizedBox(
                      height: 48,
                      child: FilledButton(
                        onPressed: auth.loading ? null : _submit,
                        child: Text(auth.loading ? 'Creating account...' : 'Complete Registration'),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
