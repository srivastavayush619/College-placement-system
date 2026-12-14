import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../core/theme.dart';
import '../../providers/auth_provider.dart';
import '../../widgets/glass_widgets.dart';
import '../shared/drive_detail_screen.dart';

class StudentDashboardScreen extends StatefulWidget {
  const StudentDashboardScreen({super.key});

  @override
  State<StudentDashboardScreen> createState() => _StudentDashboardScreenState();
}

class _StudentDashboardScreenState extends State<StudentDashboardScreen> {
  Map<String, dynamic>? _data;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final res = await context.read<AuthProvider>().api.get('/api/v1/student/dashboard/');
      if (mounted) setState(() => _data = res as Map<String, dynamic>);
    } catch (e) {
      if (mounted) showSnack(context, e.toString(), error: true);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _apply(int driveId) async {
    try {
      final res = await context
          .read<AuthProvider>()
          .api
          .post('/api/v1/student/drives/$driveId/apply/');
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
    if (_loading) return const Center(child: CircularProgressIndicator());
    final profile = (_data?['profile'] as Map<String, dynamic>?) ?? {};
    final stats = (_data?['stats'] as Map<String, dynamic>?) ?? {};
    final drives = (_data?['ongoing_drives'] as List?) ?? [];
    final offers = (profile['offer_count'] as int?) ?? 0;
    final highest = profile['highest_placed_category'];

    return RefreshIndicator(
      onRefresh: _load,
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          if (offers >= 2)
            GlassCard(
              child: Row(
                children: const [
                  Icon(Icons.workspace_premium, color: AppTheme.warningAmber),
                  SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      'Maximum 2-Offer Cap Reached! Further on-campus applications are blocked.',
                      style: TextStyle(fontWeight: FontWeight.w600),
                    ),
                  ),
                ],
              ),
            )
          else if (offers == 1 && highest != null)
            GlassCard(
              child: Row(
                children: [
                  const Icon(Icons.info_outline, color: AppTheme.primaryBlue),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      'Placed in $highest (1/2 Offers). Upgrade rules apply automatically.',
                      style: const TextStyle(fontWeight: FontWeight.w600),
                    ),
                  ),
                ],
              ),
            ),
          const SizedBox(height: 12),
          GridView.count(
            crossAxisCount: 2,
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            mainAxisSpacing: 10,
            crossAxisSpacing: 10,
            childAspectRatio: 1.55,
            children: [
              _StatCard('CGPA', '${profile['cgpa'] ?? '0'}', '${profile['course']} • ${profile['branch']}'),
              _StatCard('Offers Held', '$offers / 2', '${highest ?? "Unplaced"}'),
              _StatCard('Ongoing Drives', '${stats['ongoing_drives'] ?? 0}', '${stats['eligible_drives'] ?? 0} eligible'),
              _StatCard('Applications', '${stats['oncampus_applications'] ?? 0}', 'Off-Campus: ${stats['offcampus_applications'] ?? 0}'),
            ],
          ),
          const SizedBox(height: 16),
          const Text('Ongoing Campus Drives', style: TextStyle(fontSize: 17, fontWeight: FontWeight.w800)),
          const SizedBox(height: 8),
          if (drives.isEmpty)
            const GlassCard(child: Text('No ongoing drives available.')),
          ...drives.map((d) {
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
                    Text('Deadline: ${d['application_deadline']}  •  Min CGPA: ${d['min_cgpa']}',
                        style: const TextStyle(fontSize: 12)),
                    if (elig['can_apply'] == true) ...[
                      const SizedBox(height: 10),
                      Align(
                        alignment: Alignment.centerRight,
                        child: FilledButton.tonalIcon(
                          onPressed: () => _apply(d['id'] as int),
                          icon: const Icon(Icons.send, size: 16),
                          label: const Text('1-Click Apply'),
                        ),
                      ),
                    ],
                  ],
                ),
              ),
            );
          }),
        ],
      ),
    );
  }
}

class _StatCard extends StatelessWidget {
  final String label;
  final String value;
  final String sub;

  const _StatCard(this.label, this.value, this.sub);

  @override
  Widget build(BuildContext context) {
    return GlassCard(
      padding: const EdgeInsets.all(12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(label, style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
          Text(value, style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w800)),
          Text(sub, style: const TextStyle(fontSize: 11), overflow: TextOverflow.ellipsis),
        ],
      ),
    );
  }
}
