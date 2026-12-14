import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../providers/auth_provider.dart';
import '../../widgets/glass_widgets.dart';
import '../shared/drive_detail_screen.dart';

class StudentDrivesScreen extends StatefulWidget {
  const StudentDrivesScreen({super.key});

  @override
  State<StudentDrivesScreen> createState() => _StudentDrivesScreenState();
}

class _StudentDrivesScreenState extends State<StudentDrivesScreen> {
  String _scope = 'ongoing';
  String _category = '';
  final _searchCtrl = TextEditingController();
  List<dynamic> _drives = [];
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
        '/api/v1/student/drives/',
        query: {'scope': _scope, 'category': _category, 'q': _searchCtrl.text},
      );
      if (mounted) setState(() => _drives = (res as List?) ?? []);
    } catch (e) {
      if (mounted) showSnack(context, e.toString(), error: true);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _apply(int id) async {
    try {
      final res = await context.read<AuthProvider>().api.post('/api/v1/student/drives/$id/apply/');
      if (mounted) {
        showSnack(context, res['detail'] ?? 'Applied!');
        await _load();
      }
    } catch (e) {
      if (mounted) showSnack(context, e.toString(), error: true);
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
            child: Column(
              children: [
                TextField(
                  controller: _searchCtrl,
                  decoration: InputDecoration(
                    hintText: 'Search company or role...',
                    prefixIcon: const Icon(Icons.search),
                    suffixIcon: IconButton(icon: const Icon(Icons.arrow_forward), onPressed: _load),
                  ),
                  onSubmitted: (_) => _load(),
                ),
                const SizedBox(height: 8),
                Row(
                  children: [
                    Expanded(
                      child: DropdownButtonFormField<String>(
                        value: _scope,
                        decoration: const InputDecoration(labelText: 'Scope', isDense: true),
                        items: const [
                          DropdownMenuItem(value: 'ongoing', child: Text('Ongoing')),
                          DropdownMenuItem(value: 'all', child: Text('All Drives')),
                        ],
                        onChanged: (v) {
                          _scope = v ?? 'ongoing';
                          _load();
                        },
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: DropdownButtonFormField<String>(
                        value: _category,
                        decoration: const InputDecoration(labelText: 'Category', isDense: true),
                        items: const [
                          DropdownMenuItem(value: '', child: Text('All')),
                          DropdownMenuItem(value: 'Mass', child: Text('Mass')),
                          DropdownMenuItem(value: 'Core', child: Text('Core')),
                          DropdownMenuItem(value: 'Dream', child: Text('Dream')),
                        ],
                        onChanged: (v) {
                          _category = v ?? '';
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
                    itemCount: _drives.length,
                    itemBuilder: (_, i) {
                      final d = _drives[i] as Map<String, dynamic>;
                      final elig = (d['eligibility'] as Map<String, dynamic>?) ?? {};
                      return Padding(
                        padding: const EdgeInsets.only(bottom: 10),
                        child: GlassCard(
                          onTap: () => Navigator.push(
                            context,
                            MaterialPageRoute(
                              builder: (_) => DriveDetailScreen(driveId: d['id'] as int, isStudent: true),
                            ),
                          ).then((_) => _load()),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Row(
                                children: [
                                  CategoryBadge(category: '${d['category']}'),
                                  const SizedBox(width: 6),
                                  Expanded(
                                    child: Align(
                                      alignment: Alignment.centerLeft,
                                      child: EligibilityBadge(status: '${elig['status_badge']}'),
                                    ),
                                  ),
                                  Text('${d['package_lpa']} LPA', style: const TextStyle(fontWeight: FontWeight.w800)),
                                ],
                              ),
                              const SizedBox(height: 8),
                              Text('${d['company_name']} — ${d['job_role']}',
                                  style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700)),
                              const SizedBox(height: 4),
                              Text('${elig['reason']}', style: const TextStyle(fontSize: 12)),
                              const SizedBox(height: 8),
                              Row(
                                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                children: [
                                  Text('Deadline: ${d['application_deadline']}', style: const TextStyle(fontSize: 12)),
                                  if (elig['can_apply'] == true)
                                    FilledButton(
                                      onPressed: () => _apply(d['id'] as int),
                                      child: const Text('Apply'),
                                    ),
                                ],
                              ),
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
