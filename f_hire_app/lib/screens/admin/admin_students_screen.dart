import 'package:flutter/material.dart';
import 'package:open_filex/open_filex.dart';
import 'package:provider/provider.dart';
import 'package:share_plus/share_plus.dart';
import '../../providers/auth_provider.dart';
import '../../widgets/glass_widgets.dart';

class AdminStudentsScreen extends StatefulWidget {
  final bool readOnly;

  const AdminStudentsScreen({super.key, this.readOnly = false});

  @override
  State<AdminStudentsScreen> createState() => _AdminStudentsScreenState();
}

class _AdminStudentsScreenState extends State<AdminStudentsScreen> {
  String _course = '';
  String _branch = '';
  String _placementStatus = '';
  final _searchCtrl = TextEditingController();
  List<dynamic> _students = [];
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

  Map<String, String> get _query => {
        'course': _course,
        'branch': _branch,
        'placement_status': _placementStatus,
        'username': _searchCtrl.text.trim(),
      };

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final path = widget.readOnly ? '/api/v1/management/students/' : '/api/v1/admin/students/';
      final res = await context.read<AuthProvider>().api.get(path, query: _query);
      if (mounted) setState(() => _students = (res as List?) ?? []);
    } catch (e) {
      if (mounted) showSnack(context, e.toString(), error: true);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _exportCsv() async {
    try {
      final params = _query.entries.where((e) => e.value.isNotEmpty).map((e) => '${e.key}=${Uri.encodeComponent(e.value)}').join('&');
      final url = '/api/v1/admin/students/export-csv/${params.isEmpty ? '' : '?$params'}';
      final file = await context.read<AuthProvider>().api.downloadAuthenticatedFile(url, 'fhire_students.csv');
      await Share.shareXFiles([XFile(file.path)], text: 'F-HIRE Filtered Student Placements CSV');
    } catch (e) {
      if (mounted) showSnack(context, e.toString(), error: true);
    }
  }

  Future<void> _inspectStudent(int id) async {
    try {
      final base = widget.readOnly ? '/api/v1/management/students/$id/' : '/api/v1/admin/students/$id/';
      final detail = await context.read<AuthProvider>().api.get(base) as Map<String, dynamic>;
      if (!mounted) return;
      final profile = detail['profile'] as Map<String, dynamic>;
      final apps = (detail['applications'] as List?) ?? [];
      final off = (detail['offcampus_records'] as List?) ?? [];
      final resumeUrl = profile['resume_url'] as String?;

      showModalBottomSheet(
        context: context,
        isScrollControlled: true,
        builder: (ctx) => DraggableScrollableSheet(
          expand: false,
          initialChildSize: 0.78,
          builder: (_, sc) => ListView(
            controller: sc,
            padding: const EdgeInsets.all(16),
            children: [
              Text('${profile['roll_no']} — ${profile['full_name']}',
                  style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
              Text('@${profile['username']} • ${profile['course']} / ${profile['branch']} (${profile['section']})'),
              const SizedBox(height: 6),
              Text('CGPA: ${profile['cgpa']}  |  Backlogs: ${profile['active_backlogs']}  |  Offers: ${profile['offer_count']}/2'),
              if (resumeUrl != null) ...[
                const SizedBox(height: 10),
                OutlinedButton.icon(
                  onPressed: () async {
                    final f = await context.read<AuthProvider>().api.downloadAuthenticatedFile(resumeUrl, '${profile['roll_no']}_resume.pdf');
                    await OpenFilex.open(f.path);
                  },
                  icon: const Icon(Icons.picture_as_pdf),
                  label: const Text('Download Resume PDF'),
                ),
              ],
              const Divider(height: 24),
              Text('On-Campus Applications (${apps.length})', style: const TextStyle(fontWeight: FontWeight.bold)),
              ...apps.map((a) => ListTile(
                    contentPadding: EdgeInsets.zero,
                    title: Text('${a['company_name']} (${a['category']})'),
                    subtitle: Text('${a['job_role']} • ${a['package_lpa']} LPA'),
                    trailing: AppStatusBadge(status: '${a['status']}'),
                  )),
              const Divider(height: 24),
              Text('Off-Campus Records (${off.length})', style: const TextStyle(fontWeight: FontWeight.bold)),
              ...off.map((o) => ListTile(
                    contentPadding: EdgeInsets.zero,
                    title: Text('${o['company_name']} — ${o['role']}'),
                    subtitle: Text('${o['package_lpa']} LPA'),
                    trailing: AppStatusBadge(status: '${o['status']}'),
                  )),
            ],
          ),
        ),
      );
    } catch (e) {
      if (mounted) showSnack(context, e.toString(), error: true);
    }
  }

  @override
  Widget build(BuildContext context) {
    final choices = context.watch<AuthProvider>().choices;
    final courses = (choices?['courses'] as List?) ?? [];
    final branches = (choices?['branches'] as List?) ?? [];

    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 12, 16, 8),
          child: GlassCard(
            padding: const EdgeInsets.all(12),
            child: Column(
              children: [
                Row(
                  children: [
                    Expanded(
                      child: TextField(
                        controller: _searchCtrl,
                        decoration: const InputDecoration(
                          hintText: 'Username, Name, Roll No',
                          prefixIcon: Icon(Icons.search),
                          isDense: true,
                        ),
                        onSubmitted: (_) => _load(),
                      ),
                    ),
                    if (!widget.readOnly) ...[
                      const SizedBox(width: 8),
                      FilledButton.tonalIcon(
                        onPressed: _exportCsv,
                        icon: const Icon(Icons.download, size: 18),
                        label: const Text('CSV'),
                      ),
                    ],
                  ],
                ),
                const SizedBox(height: 8),
                Row(
                  children: [
                    Expanded(
                      child: DropdownButtonFormField<String>(
                        value: _course,
                        decoration: const InputDecoration(labelText: 'Course', isDense: true),
                        items: [
                          const DropdownMenuItem(value: '', child: Text('All')),
                          ...courses.map((c) => DropdownMenuItem(value: c['code'] as String, child: Text('${c['code']}'))),
                        ],
                        onChanged: (v) {
                          _course = v ?? '';
                          _load();
                        },
                      ),
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: DropdownButtonFormField<String>(
                        value: _branch,
                        decoration: const InputDecoration(labelText: 'Branch', isDense: true),
                        items: [
                          const DropdownMenuItem(value: '', child: Text('All')),
                          ...branches.map((b) => DropdownMenuItem(value: b['code'] as String, child: Text('${b['code']}'))),
                        ],
                        onChanged: (v) {
                          _branch = v ?? '';
                          _load();
                        },
                      ),
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: DropdownButtonFormField<String>(
                        value: _placementStatus,
                        decoration: const InputDecoration(labelText: 'Status', isDense: true),
                        items: const [
                          DropdownMenuItem(value: '', child: Text('All')),
                          DropdownMenuItem(value: 'placed', child: Text('Placed')),
                          DropdownMenuItem(value: 'unplaced', child: Text('Unplaced')),
                          DropdownMenuItem(value: 'Dream', child: Text('Dream')),
                          DropdownMenuItem(value: 'Core', child: Text('Core')),
                          DropdownMenuItem(value: 'Mass', child: Text('Mass')),
                        ],
                        onChanged: (v) {
                          _placementStatus = v ?? '';
                          _load();
                        },
                      ),
                    ),
                  ],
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
                    itemCount: _students.length,
                    itemBuilder: (_, i) {
                      final s = _students[i] as Map<String, dynamic>;
                      final offers = (s['offer_count'] as int?) ?? 0;
                      return Padding(
                        padding: const EdgeInsets.only(bottom: 8),
                        child: GlassCard(
                          onTap: () => _inspectStudent(s['id'] as int),
                          child: Row(
                            children: [
                              Expanded(
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text('${s['roll_no']} — ${s['full_name']}',
                                        style: const TextStyle(fontWeight: FontWeight.w700)),
                                    Text('${s['course']} / ${s['branch']} (${s['section']}) • CGPA ${s['cgpa']}',
                                        style: const TextStyle(fontSize: 12)),
                                  ],
                                ),
                              ),
                              if (offers > 0)
                                CategoryBadge(category: '${s['highest_placed_category'] ?? "Placed"}')
                              else
                                const Text('Unplaced', style: TextStyle(fontSize: 12)),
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
