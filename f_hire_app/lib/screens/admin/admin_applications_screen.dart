import 'dart:io';
import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../providers/auth_provider.dart';
import '../../widgets/glass_widgets.dart';

class AdminApplicationsScreen extends StatefulWidget {
  const AdminApplicationsScreen({super.key});

  @override
  State<AdminApplicationsScreen> createState() => _AdminApplicationsScreenState();
}

class _AdminApplicationsScreenState extends State<AdminApplicationsScreen> {
  String _status = '';
  final _searchCtrl = TextEditingController();
  List<dynamic> _apps = [];
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _searchCtrl.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final res = await context.read<AuthProvider>().api.get(
        '/api/v1/admin/applications/',
        query: {'status': _status, 'q': _searchCtrl.text.trim()},
      );
      if (mounted) setState(() => _apps = (res as List?) ?? []);
    } catch (e) {
      if (mounted) showSnack(context, e.toString(), error: true);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _updateApp(Map<String, dynamic> app) async {
    String selectedStatus = '${app['status']}';
    final remarksCtrl = TextEditingController(text: '${app['remarks'] ?? ''}');
    File? offerFile;

    final updated = await showModalBottomSheet<bool>(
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
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text('${app['student_roll_no']} — ${app['company_name']}',
                  style: const TextStyle(fontSize: 17, fontWeight: FontWeight.bold)),
              const SizedBox(height: 12),
              DropdownButtonFormField<String>(
                value: selectedStatus,
                decoration: const InputDecoration(labelText: 'Application Status'),
                items: const ['Applied', 'Shortlisted', 'Interviewed', 'Placed', 'Rejected']
                    .map((s) => DropdownMenuItem(value: s, child: Text(s)))
                    .toList(),
                onChanged: (v) => setSheet(() => selectedStatus = v ?? selectedStatus),
              ),
              const SizedBox(height: 10),
              TextField(controller: remarksCtrl, decoration: const InputDecoration(labelText: 'Remarks')),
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
                label: Text(offerFile == null ? 'Upload Offer Letter (PDF/DOC)' : 'Offer Letter Selected'),
              ),
              const SizedBox(height: 14),
              FilledButton(
                onPressed: () async {
                  try {
                    await context.read<AuthProvider>().api.multipart(
                      'PATCH',
                      '/api/v1/admin/applications/${app['id']}/',
                      fields: {'status': selectedStatus, 'remarks': remarksCtrl.text.trim()},
                      file: offerFile,
                      fileField: 'offer_letter',
                    );
                    if (ctx.mounted) Navigator.pop(ctx, true);
                  } catch (e) {
                    if (ctx.mounted) showSnack(ctx, e.toString(), error: true);
                  }
                },
                child: const Text('Save Update'),
              ),
            ],
          ),
        ),
      ),
    );
    if (updated == true) {
      if (mounted) showSnack(context, 'Application updated & offer count synced.');
      await _load();
    }
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 12, 16, 8),
          child: GlassCard(
            padding: const EdgeInsets.all(12),
            child: Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: _searchCtrl,
                    decoration: const InputDecoration(hintText: 'Student or Company', isDense: true),
                    onSubmitted: (_) => _load(),
                  ),
                ),
                const SizedBox(width: 10),
                SizedBox(
                  width: 140,
                  child: DropdownButtonFormField<String>(
                    value: _status,
                    decoration: const InputDecoration(labelText: 'Status', isDense: true),
                    items: const ['', 'Applied', 'Shortlisted', 'Interviewed', 'Placed', 'Rejected']
                        .map((s) => DropdownMenuItem(value: s, child: Text(s.isEmpty ? 'All' : s)))
                        .toList(),
                    onChanged: (v) {
                      _status = v ?? '';
                      _load();
                    },
                  ),
                ),
              ],
            ),
          ),
        ),
        Expanded(
          child: _loading
              ? const Center(child: CircularProgressIndicator())
              : RefreshIndicator(
                  onRefresh: _load,
                  child: ListView.builder(
                    padding: const EdgeInsets.fromLTRB(16, 4, 16, 16),
                    itemCount: _apps.length,
                    itemBuilder: (_, i) {
                      final a = _apps[i] as Map<String, dynamic>;
                      return Padding(
                        padding: const EdgeInsets.only(bottom: 8),
                        child: GlassCard(
                          onTap: () => _updateApp(a),
                          child: Row(
                            children: [
                              Expanded(
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text('${a['student_roll_no']} — ${a['student_name']}',
                                        style: const TextStyle(fontWeight: FontWeight.w700)),
                                    Text('${a['company_name']} (${a['category']}) • ${a['package_lpa']} LPA',
                                        style: const TextStyle(fontSize: 12)),
                                  ],
                                ),
                              ),
                              AppStatusBadge(status: '${a['status']}'),
                            ],
                          ),
                        ),
                      );
                    },
                  ),
                ),
        ),
      ],
    );
  }
}
