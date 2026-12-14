import 'dart:io';
import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:open_filex/open_filex.dart';
import 'package:provider/provider.dart';
import '../../providers/auth_provider.dart';
import '../../widgets/glass_widgets.dart';

class StudentOffCampusScreen extends StatefulWidget {
  const StudentOffCampusScreen({super.key});

  @override
  State<StudentOffCampusScreen> createState() => _StudentOffCampusScreenState();
}

class _StudentOffCampusScreenState extends State<StudentOffCampusScreen> {
  List<dynamic> _records = [];
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final res = await context.read<AuthProvider>().api.get('/api/v1/student/offcampus/');
      if (mounted) setState(() => _records = (res as List?) ?? []);
    } catch (e) {
      if (mounted) showSnack(context, e.toString(), error: true);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _openForm([Map<String, dynamic>? existing]) async {
    final company = TextEditingController(text: existing?['company_name'] ?? '');
    final role = TextEditingController(text: existing?['role'] ?? '');
    final pkg = TextEditingController(text: '${existing?['package_lpa'] ?? ''}');
    final date = TextEditingController(
      text: existing?['applied_date'] ?? DateTime.now().toIso8601String().substring(0, 10),
    );
    final notes = TextEditingController(text: existing?['notes'] ?? '');
    String status = existing?['status'] ?? 'Applied';
    File? offerFile;

    final saved = await showModalBottomSheet<bool>(
      context: context,
      isScrollControlled: true,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setSheet) => Padding(
          padding: EdgeInsets.only(
            left: 16,
            right: 16,
            top: 16,
            bottom: MediaQuery.of(ctx).viewInsets.bottom + 16,
          ),
          child: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Text(existing == null ? 'Add Off-Campus Job' : 'Edit Off-Campus Job',
                    style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
                const SizedBox(height: 12),
                TextField(controller: company, decoration: const InputDecoration(labelText: 'Company Name *')),
                const SizedBox(height: 10),
                TextField(controller: role, decoration: const InputDecoration(labelText: 'Role *')),
                const SizedBox(height: 10),
                Row(
                  children: [
                    Expanded(
                      child: TextField(
                        controller: pkg,
                        keyboardType: const TextInputType.numberWithOptions(decimal: true),
                        decoration: const InputDecoration(labelText: 'Package (LPA) *'),
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: TextField(controller: date, decoration: const InputDecoration(labelText: 'Date (YYYY-MM-DD)')),
                    ),
                  ],
                ),
                const SizedBox(height: 10),
                DropdownButtonFormField<String>(
                  value: status,
                  decoration: const InputDecoration(labelText: 'Status'),
                  items: const ['Applied', 'Shortlisted', 'Interviewed', 'Placed', 'Rejected']
                      .map((s) => DropdownMenuItem(value: s, child: Text(s)))
                      .toList(),
                  onChanged: (v) => setSheet(() => status = v ?? 'Applied'),
                ),
                const SizedBox(height: 10),
                TextField(controller: notes, decoration: const InputDecoration(labelText: 'Notes')),
                const SizedBox(height: 10),
                OutlinedButton.icon(
                  onPressed: () async {
                    final res = await FilePicker.platform.pickFiles(
                      type: FileType.custom,
                      allowedExtensions: ['pdf', 'doc', 'docx'],
                    );
                    if (res != null && res.files.single.path != null) {
                      setSheet(() => offerFile = File(res.files.single.path!));
                    }
                  },
                  icon: const Icon(Icons.upload_file),
                  label: Text(offerFile == null ? 'Upload Offer Letter' : 'Picked File'),
                ),
                const SizedBox(height: 14),
                FilledButton(
                  onPressed: () async {
                    try {
                      final api = context.read<AuthProvider>().api;
                      final fields = {
                        'company_name': company.text.trim(),
                        'role': role.text.trim(),
                        'package_lpa': pkg.text.trim(),
                        'applied_date': date.text.trim(),
                        'status': status,
                        'notes': notes.text.trim(),
                      };
                      if (existing == null) {
                        await api.multipart('POST', '/api/v1/student/offcampus/',
                            fields: fields, file: offerFile, fileField: 'offer_letter');
                      } else {
                        await api.multipart('PATCH', '/api/v1/student/offcampus/${existing['id']}/',
                            fields: fields, file: offerFile, fileField: 'offer_letter');
                      }
                      if (ctx.mounted) Navigator.pop(ctx, true);
                    } catch (e) {
                      if (ctx.mounted) showSnack(ctx, e.toString(), error: true);
                    }
                  },
                  child: const Text('Save'),
                ),
              ],
            ),
          ),
        ),
      ),
    );
    if (saved == true) {
      if (mounted) showSnack(context, 'Off-campus record saved.');
      await _load();
    }
  }

  Future<void> _delete(int id) async {
    try {
      await context.read<AuthProvider>().api.delete('/api/v1/student/offcampus/$id/');
      if (mounted) {
        showSnack(context, 'Deleted off-campus record.');
        await _load();
      }
    } catch (e) {
      if (mounted) showSnack(context, e.toString(), error: true);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.transparent,
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => _openForm(),
        icon: const Icon(Icons.add),
        label: const Text('Add Off-Campus'),
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: _load,
              child: _records.isEmpty
                  ? ListView(
                      children: const [
                        SizedBox(height: 140),
                        Center(child: Text('No off-campus applications yet.')),
                      ],
                    )
                  : ListView.builder(
                      padding: const EdgeInsets.fromLTRB(16, 16, 16, 84),
                      itemCount: _records.length,
                      itemBuilder: (_, i) {
                        final r = _records[i] as Map<String, dynamic>;
                        final offerUrl = r['offer_letter_url'] as String?;
                        return Padding(
                          padding: const EdgeInsets.only(bottom: 10),
                          child: GlassCard(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Row(
                                  children: [
                                    AppStatusBadge(status: '${r['status']}'),
                                    const Spacer(),
                                    Text('${r['package_lpa']} LPA', style: const TextStyle(fontWeight: FontWeight.w800)),
                                  ],
                                ),
                                const SizedBox(height: 8),
                                Text('${r['company_name']} — ${r['role']}',
                                    style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700)),
                                Text('Applied: ${r['applied_date']}', style: const TextStyle(fontSize: 12)),
                                const SizedBox(height: 8),
                                Row(
                                  mainAxisAlignment: MainAxisAlignment.end,
                                  children: [
                                    if (offerUrl != null)
                                      TextButton.icon(
                                        onPressed: () async {
                                          final f = await context
                                              .read<AuthProvider>()
                                              .api
                                              .downloadAuthenticatedFile(offerUrl, '${r['company_name']}_offer.pdf');
                                          await OpenFilex.open(f.path);
                                        },
                                        icon: const Icon(Icons.download, size: 18),
                                        label: const Text('Offer'),
                                      ),
                                    IconButton(onPressed: () => _openForm(r), icon: const Icon(Icons.edit_outlined)),
                                    IconButton(onPressed: () => _delete(r['id'] as int), icon: const Icon(Icons.delete_outline)),
                                  ],
                                ),
                              ],
                            ),
                          ),
                        );
                      },
                    ),
            ),
    );
  }
}
