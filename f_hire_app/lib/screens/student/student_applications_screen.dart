import 'package:flutter/material.dart';
import 'package:open_filex/open_filex.dart';
import 'package:provider/provider.dart';
import '../../providers/auth_provider.dart';
import '../../widgets/glass_widgets.dart';

class StudentApplicationsScreen extends StatefulWidget {
  const StudentApplicationsScreen({super.key});

  @override
  State<StudentApplicationsScreen> createState() => _StudentApplicationsScreenState();
}

class _StudentApplicationsScreenState extends State<StudentApplicationsScreen> {
  List<dynamic> _apps = [];
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final res = await context.read<AuthProvider>().api.get('/api/v1/student/applications/');
      if (mounted) setState(() => _apps = (res as List?) ?? []);
    } catch (e) {
      if (mounted) showSnack(context, e.toString(), error: true);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _downloadOffer(String url, String company) async {
    try {
      final file = await context.read<AuthProvider>().api.downloadAuthenticatedFile(
            url,
            '${company}_offer_letter.pdf',
          );
      await OpenFilex.open(file.path);
    } catch (e) {
      if (mounted) showSnack(context, e.toString(), error: true);
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) return const Center(child: CircularProgressIndicator());
    if (_apps.isEmpty) {
      return const Center(child: Text('No on-campus applications yet.'));
    }
    return RefreshIndicator(
      onRefresh: _load,
      child: ListView.builder(
        padding: const EdgeInsets.all(16),
        itemCount: _apps.length,
        itemBuilder: (_, i) {
          final a = _apps[i] as Map<String, dynamic>;
          final offerUrl = a['offer_letter_url'] as String?;
          return Padding(
            padding: const EdgeInsets.only(bottom: 10),
            child: GlassCard(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      CategoryBadge(category: '${a['category']}'),
                      const SizedBox(width: 8),
                      AppStatusBadge(status: '${a['status']}'),
                      const Spacer(),
                      Text('${a['package_lpa']} LPA', style: const TextStyle(fontWeight: FontWeight.w800)),
                    ],
                  ),
                  const SizedBox(height: 8),
                  Text('${a['company_name']} — ${a['job_role']}',
                      style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700)),
                  if ((a['remarks'] ?? '').toString().isNotEmpty) ...[
                    const SizedBox(height: 4),
                    Text('Remarks: ${a['remarks']}', style: const TextStyle(fontSize: 12)),
                  ],
                  if (a['status'] == 'Placed' && offerUrl != null) ...[
                    const SizedBox(height: 10),
                    FilledButton.icon(
                      onPressed: () => _downloadOffer(offerUrl, '${a['company_name']}'),
                      icon: const Icon(Icons.download),
                      label: const Text('Download Offer Letter'),
                    ),
                  ],
                ],
              ),
            ),
          );
        },
      ),
    );
  }
}
