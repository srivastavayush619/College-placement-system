import 'dart:io';
import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:open_filex/open_filex.dart';
import 'package:provider/provider.dart';
import '../../providers/auth_provider.dart';
import '../../widgets/glass_widgets.dart';

class StudentProfileScreen extends StatefulWidget {
  const StudentProfileScreen({super.key});

  @override
  State<StudentProfileScreen> createState() => _StudentProfileScreenState();
}

class _StudentProfileScreenState extends State<StudentProfileScreen> {
  final _first = TextEditingController();
  final _last = TextEditingController();
  final _email = TextEditingController();
  final _roll = TextEditingController();
  final _cgpa = TextEditingController();
  final _backlogs = TextEditingController();
  final _phone = TextEditingController();

  String _course = 'B.Tech';
  String _branch = 'CSE';
  String _section = 'A';
  String? _resumeUrl;
  File? _newResume;
  bool _loading = true;
  bool _saving = false;

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _first.dispose();
    _last.dispose();
    _email.dispose();
    _roll.dispose();
    _cgpa.dispose();
    _backlogs.dispose();
    _phone.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final p = await context.read<AuthProvider>().api.get('/api/v1/student/profile/') as Map<String, dynamic>;
      _first.text = '${p['first_name'] ?? ''}';
      _last.text = '${p['last_name'] ?? ''}';
      _email.text = '${p['email'] ?? ''}';
      _roll.text = '${p['roll_no'] ?? ''}';
      _cgpa.text = '${p['cgpa'] ?? '0.00'}';
      _backlogs.text = '${p['active_backlogs'] ?? 0}';
      _phone.text = '${p['phone'] ?? ''}';
      _course = '${p['course'] ?? 'B.Tech'}';
      _branch = '${p['branch'] ?? 'CSE'}';
      _section = '${p['section'] ?? 'A'}';
      _resumeUrl = p['resume_url'] as String?;
    } catch (e) {
      if (mounted) showSnack(context, e.toString(), error: true);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _save() async {
    setState(() => _saving = true);
    try {
      await context.read<AuthProvider>().api.multipart(
        'PATCH',
        '/api/v1/student/profile/',
        fields: {
          'first_name': _first.text.trim(),
          'last_name': _last.text.trim(),
          'email': _email.text.trim(),
          'roll_no': _roll.text.trim().toUpperCase(),
          'course': _course,
          'branch': _branch,
          'section': _section,
          'cgpa': _cgpa.text.trim(),
          'active_backlogs': _backlogs.text.trim(),
          'phone': _phone.text.trim(),
        },
        file: _newResume,
        fileField: 'resume',
      );
      await context.read<AuthProvider>().refreshCurrentUser();
      _newResume = null;
      await _load();
      if (mounted) showSnack(context, 'Profile updated successfully!');
    } catch (e) {
      if (mounted) showSnack(context, e.toString(), error: true);
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) return const Center(child: CircularProgressIndicator());
    final choices = context.watch<AuthProvider>().choices;
    final courses = (choices?['courses'] as List?) ?? [];
    final branches = (choices?['branches'] as List?) ?? [];
    final sections = (choices?['sections'] as List?) ?? [];

    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        GlassCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Row(
                children: [
                  Expanded(child: TextField(controller: _first, decoration: const InputDecoration(labelText: 'First Name'))),
                  const SizedBox(width: 10),
                  Expanded(child: TextField(controller: _last, decoration: const InputDecoration(labelText: 'Last Name'))),
                ],
              ),
              const SizedBox(height: 12),
              TextField(controller: _email, decoration: const InputDecoration(labelText: 'Email')),
              const SizedBox(height: 12),
              TextField(controller: _roll, decoration: const InputDecoration(labelText: 'Roll Number')),
              const SizedBox(height: 12),
              if (courses.isNotEmpty)
                DropdownButtonFormField<String>(
                  value: courses.any((c) => c['code'] == _course) ? _course : courses.first['code'] as String,
                  decoration: const InputDecoration(labelText: 'Course'),
                  items: courses
                      .map((c) => DropdownMenuItem<String>(value: c['code'] as String, child: Text('${c['label']}')))
                      .toList(),
                  onChanged: (v) => setState(() => _course = v ?? _course),
                ),
              const SizedBox(height: 12),
              if (branches.isNotEmpty)
                DropdownButtonFormField<String>(
                  value: branches.any((b) => b['code'] == _branch) ? _branch : branches.first['code'] as String,
                  decoration: const InputDecoration(labelText: 'Branch'),
                  items: branches
                      .map((b) => DropdownMenuItem<String>(
                            value: b['code'] as String,
                            child: Text('${b['label']}', overflow: TextOverflow.ellipsis),
                          ))
                      .toList(),
                  onChanged: (v) => setState(() => _branch = v ?? _branch),
                ),
              const SizedBox(height: 12),
              Row(
                children: [
                  Expanded(
                    child: DropdownButtonFormField<String>(
                      value: sections.any((s) => s['code'] == _section) ? _section : 'A',
                      decoration: const InputDecoration(labelText: 'Section'),
                      items: (sections.isNotEmpty
                              ? sections
                              : [
                                  {'code': 'A', 'label': 'A'},
                                  {'code': 'B', 'label': 'B'},
                                  {'code': 'C', 'label': 'C'},
                                  {'code': 'D', 'label': 'D'},
                                ])
                          .map((s) => DropdownMenuItem<String>(value: s['code'] as String, child: Text('${s['label']}')))
                          .toList(),
                      onChanged: (v) => setState(() => _section = v ?? 'A'),
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(child: TextField(controller: _cgpa, decoration: const InputDecoration(labelText: 'CGPA'))),
                  const SizedBox(width: 10),
                  Expanded(child: TextField(controller: _backlogs, decoration: const InputDecoration(labelText: 'Backlogs'))),
                ],
              ),
              const SizedBox(height: 12),
              TextField(controller: _phone, decoration: const InputDecoration(labelText: 'Phone')),
              const SizedBox(height: 14),
              if (_resumeUrl != null)
                OutlinedButton.icon(
                  onPressed: () async {
                    final f = await context
                        .read<AuthProvider>()
                        .api
                        .downloadAuthenticatedFile(_resumeUrl!, 'my_resume.pdf');
                    await OpenFilex.open(f.path);
                  },
                  icon: const Icon(Icons.picture_as_pdf),
                  label: const Text('View Current Resume PDF'),
                ),
              const SizedBox(height: 8),
              OutlinedButton.icon(
                onPressed: () async {
                  final res = await FilePicker.platform.pickFiles(
                    type: FileType.custom,
                    allowedExtensions: ['pdf'],
                  );
                  if (res != null && res.files.single.path != null) {
                    setState(() => _newResume = File(res.files.single.path!));
                  }
                },
                icon: const Icon(Icons.upload_file),
                label: Text(_newResume == null
                    ? 'Replace Resume (PDF)'
                    : 'Picked: ${_newResume!.path.split(Platform.pathSeparator).last}'),
              ),
              const SizedBox(height: 16),
              SizedBox(
                height: 48,
                child: FilledButton(
                  onPressed: _saving ? null : _save,
                  child: Text(_saving ? 'Saving...' : 'Save Profile Changes'),
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }
}
