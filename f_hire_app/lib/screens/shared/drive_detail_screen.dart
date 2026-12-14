import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../providers/auth_provider.dart';
import '../../widgets/glass_widgets.dart';

class DriveDetailScreen extends StatefulWidget {
  final int driveId;
  final bool isStudent;

  const DriveDetailScreen({super.key, required this.driveId, required this.isStudent});

  @override
  State<DriveDetailScreen> createState() => _DriveDetailScreenState();
}

class _DriveDetailScreenState extends State<DriveDetailScreen> {
  Map<String, dynamic>? _drive;
  bool _loading = true;
  bool _applying = false;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    final auth = context.read<AuthProvider>();
    final path = auth.isStudent
        ? '/api/v1/student/drives/${widget.driveId}/'
        : (auth.isPlacementAdmin
            ? '/api/v1/admin/drives/${widget.driveId}/'
            : '/api/v1/management/drives/${widget.driveId}/');
    try {
      final res = await auth.api.get(path);
      if (mounted) setState(() => _drive = res as Map<String, dynamic>);
    } catch (e) {
      if (mounted) showSnack(context, e.toString(), error: true);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _apply() async {
    setState(() => _applying = true);
    try {
      final res = await context
          .read<AuthProvider>()
          .api
          .post('/api/v1/student/drives/${widget.driveId}/apply/');
      if (mounted) {
        showSnack(context, res['detail'] ?? 'Applied successfully!');
        await _load();
      }
    } catch (e) {
      if (mounted) showSnack(context, e.toString(), error: true);
    } finally {
      if (mounted) setState(() => _applying = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final d = _drive;
    return Scaffold(
      appBar: AppBar(title: Text(d?['company_name'] ?? 'Drive Details')),
      body: GlassBackground(
        child: _loading
            ? const Center(child: CircularProgressIndicator())
            : d == null
                ? const Center(child: Text('Drive not found.'))
                : RefreshIndicator(
                    onRefresh: _load,
                    child: ListView(
                      padding: const EdgeInsets.all(16),
                      children: [
                        GlassCard(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Row(
                                children: [
                                  CategoryBadge(category: '${d['category']}'),
                                  const SizedBox(width: 8),
                                  if (d['eligibility'] != null)
                                    EligibilityBadge(status: '${d['eligibility']['status_badge']}'),
                                ],
                              ),
                              const SizedBox(height: 10),
                              Text('${d['company_name']} — ${d['job_role']}',
                                  style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w800)),
                              const SizedBox(height: 4),
                              Text('${d['package_lpa']} LPA  •  ${d['location']}',
                                  style: const TextStyle(fontWeight: FontWeight.w600)),
                              const Divider(height: 24),
                              const Text('Job Description', style: TextStyle(fontWeight: FontWeight.bold)),
                              const SizedBox(height: 6),
                              Text('${d['job_description']}'),
                              const Divider(height: 24),
                              Text('Min CGPA: ${d['min_cgpa']}  |  Max Backlogs: ${d['max_backlogs']}'),
                              const SizedBox(height: 4),
                              Text('Courses: ${(d['eligible_courses'] as List).join(", ")}'),
                              const SizedBox(height: 4),
                              Text('Branches: ${(d['eligible_branches'] as List).join(", ")}'),
                              const SizedBox(height: 4),
                              Text('Apply By: ${d['application_deadline']}  |  Drive Date: ${d['drive_date']}'),
                            ],
                          ),
                        ),
                        if (widget.isStudent && d['eligibility'] != null) ...[
                          const SizedBox(height: 12),
                          GlassCard(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.stretch,
                              children: [
                                Text('${d['eligibility']['reason']}'),
                                const SizedBox(height: 12),
                                if (d['eligibility']['can_apply'] == true)
                                  FilledButton.icon(
                                    onPressed: _applying ? null : _apply,
                                    icon: const Icon(Icons.send),
                                    label: Text(_applying ? 'Applying...' : 'Apply Now (1-Click)'),
                                  ),
                              ],
                            ),
                          ),
                        ],
                        if (!widget.isStudent && d['applications'] is List) ...[
                          const SizedBox(height: 12),
                          GlassCard(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text('Applicants (${(d['applications'] as List).length})',
                                    style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
                                const SizedBox(height: 8),
                                ...(d['applications'] as List).map((a) => ListTile(
                                      contentPadding: EdgeInsets.zero,
                                      title: Text('${a['student_roll_no']} — ${a['student_name']}'),
                                      subtitle: Text('${a['student_course']} / ${a['student_branch']} • CGPA ${a['student_cgpa']}'),
                                      trailing: AppStatusBadge(status: '${a['status']}'),
                                    )),
                              ],
                            ),
                          ),
                        ],
                      ],
                    ),
                  ),
      ),
    );
  }
}
