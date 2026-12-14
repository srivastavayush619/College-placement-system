import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../providers/auth_provider.dart';
import '../../widgets/glass_widgets.dart';

class AdminOffCampusScreen extends StatefulWidget {
  final bool readOnly;

  const AdminOffCampusScreen({super.key, this.readOnly = false});

  @override
  State<AdminOffCampusScreen> createState() => _AdminOffCampusScreenState();
}

class _AdminOffCampusScreenState extends State<AdminOffCampusScreen> {
  String _status = '';
  final _searchCtrl = TextEditingController();
  List<dynamic> _records = [];
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    if (widget.readOnly) _status = 'Placed';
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
      final path = widget.readOnly ? '/api/v1/management/offcampus/' : '/api/v1/admin/offcampus/';
      final res = await context.read<AuthProvider>().api.get(
        path,
        query: {'status': _status, 'username': _searchCtrl.text.trim()},
      );
      if (mounted) setState(() => _records = (res as List?) ?? []);
    } catch (e) {
      if (mounted) showSnack(context, e.toString(), error: true);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _updateStatus(int id, String current) async {
    String next = current;
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDlg) => AlertDialog(
          title: const Text('Update Off-Campus Status'),
          content: DropdownButtonFormField<String>(
            value: next,
            items: const ['Applied', 'Shortlisted', 'Interviewed', 'Placed', 'Rejected']
                .map((s) => DropdownMenuItem(value: s, child: Text(s)))
                .toList(),
            onChanged: (v) => setDlg(() => next = v ?? current),
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancel')),
            FilledButton(
              onPressed: () async {
                await context.read<AuthProvider>().api.patch('/api/v1/admin/offcampus/$id/', body: {'status': next});
                if (ctx.mounted) Navigator.pop(ctx, true);
              },
              child: const Text('Save'),
            ),
          ],
        ),
      ),
    );
    if (ok == true) {
      if (mounted) showSnack(context, 'Off-campus status updated.');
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
                    items: const ['', 'Placed', 'Applied', 'Shortlisted', 'Interviewed', 'Rejected']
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
                    itemCount: _records.length,
                    itemBuilder: (_, i) {
                      final r = _records[i] as Map<String, dynamic>;
                      return Padding(
                        padding: const EdgeInsets.only(bottom: 8),
                        child: GlassCard(
                          onTap: widget.readOnly
                              ? null
                              : () => _updateStatus(r['id'] as int, '${r['status']}'),
                          child: Row(
                            children: [
                              Expanded(
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text('${r['student_roll_no']} — ${r['student_name']}',
                                        style: const TextStyle(fontWeight: FontWeight.w700)),
                                    Text('${r['company_name']} (${r['role']}) • ${r['package_lpa']} LPA',
                                        style: const TextStyle(fontSize: 12)),
                                  ],
                                ),
                              ),
                              AppStatusBadge(status: '${r['status']}'),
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
