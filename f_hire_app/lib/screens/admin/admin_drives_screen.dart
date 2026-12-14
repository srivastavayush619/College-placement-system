import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../providers/auth_provider.dart';
import '../../widgets/glass_widgets.dart';
import '../shared/drive_detail_screen.dart';

class AdminDrivesScreen extends StatefulWidget {
  final bool readOnly;

  const AdminDrivesScreen({super.key, this.readOnly = false});

  @override
  State<AdminDrivesScreen> createState() => _AdminDrivesScreenState();
}

class _AdminDrivesScreenState extends State<AdminDrivesScreen> {
  List<dynamic> _drives = [];
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final path = widget.readOnly ? '/api/v1/management/drives/' : '/api/v1/admin/drives/';
      final res = await context.read<AuthProvider>().api.get(path);
      if (mounted) setState(() => _drives = (res as List?) ?? []);
    } catch (e) {
      if (mounted) showSnack(context, e.toString(), error: true);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _openDriveForm([Map<String, dynamic>? existing]) async {
    final auth = context.read<AuthProvider>();
    final choices = auth.choices;
    final allCourses = ((choices?['courses'] as List?) ?? []).map((e) => e['code'] as String).toList();
    final allBranches = ((choices?['branches'] as List?) ?? []).map((e) => e['code'] as String).toList();

    final cname = TextEditingController(text: existing?['company_name'] ?? '');
    final role = TextEditingController(text: existing?['job_role'] ?? '');
    final pkg = TextEditingController(text: '${existing?['package_lpa'] ?? ''}');
    final minCgpa = TextEditingController(text: '${existing?['min_cgpa'] ?? '6.50'}');
    final maxBl = TextEditingController(text: '${existing?['max_backlogs'] ?? 0}');
    final loc = TextEditingController(text: existing?['location'] ?? 'On-Campus');
    final jd = TextEditingController(text: existing?['job_description'] ?? '');
    final deadline = TextEditingController(
      text: existing?['application_deadline'] ?? DateTime.now().add(const Duration(days: 10)).toIso8601String().substring(0, 10),
    );
    final driveDate = TextEditingController(
      text: existing?['drive_date'] ?? DateTime.now().add(const Duration(days: 15)).toIso8601String().substring(0, 10),
    );
    String category = existing?['category'] ?? 'Core';
    bool isActive = existing?['is_active'] ?? true;
    final selectedCourses = Set<String>.from((existing?['eligible_courses'] as List?) ?? ['B.Tech', 'MCA', 'BCA']);
    final selectedBranches = Set<String>.from((existing?['eligible_branches'] as List?) ?? ['CSE', 'IT', 'MCA', 'BCA']);

    final saved = await showModalBottomSheet<bool>(
      context: context,
      isScrollControlled: true,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setSheet) => DraggableScrollableSheet(
          expand: false,
          initialChildSize: 0.9,
          builder: (_, scrollCtrl) => ListView(
            controller: scrollCtrl,
            padding: EdgeInsets.only(
              left: 16,
              right: 16,
              top: 16,
              bottom: MediaQuery.of(ctx).viewInsets.bottom + 24,
            ),
            children: [
              Text(existing == null ? 'Create Company Drive' : 'Edit Company Drive',
                  style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
              const SizedBox(height: 12),
              TextField(controller: cname, decoration: const InputDecoration(labelText: 'Company Name *')),
              const SizedBox(height: 10),
              TextField(controller: role, decoration: const InputDecoration(labelText: 'Job Role *')),
              const SizedBox(height: 10),
              Row(
                children: [
                  Expanded(
                    child: DropdownButtonFormField<String>(
                      value: category,
                      decoration: const InputDecoration(labelText: 'Category'),
                      items: const ['Mass', 'Core', 'Dream']
                          .map((c) => DropdownMenuItem(value: c, child: Text(c)))
                          .toList(),
                      onChanged: (v) => setSheet(() => category = v ?? 'Core'),
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(child: TextField(controller: pkg, decoration: const InputDecoration(labelText: 'Package (LPA) *'))),
                ],
              ),
              const SizedBox(height: 10),
              Row(
                children: [
                  Expanded(child: TextField(controller: minCgpa, decoration: const InputDecoration(labelText: 'Min CGPA *'))),
                  const SizedBox(width: 10),
                  Expanded(child: TextField(controller: maxBl, decoration: const InputDecoration(labelText: 'Max Backlogs *'))),
                ],
              ),
              const SizedBox(height: 10),
              Row(
                children: [
                  Expanded(child: TextField(controller: deadline, decoration: const InputDecoration(labelText: 'Deadline (YYYY-MM-DD)'))),
                  const SizedBox(width: 10),
                  Expanded(child: TextField(controller: driveDate, decoration: const InputDecoration(labelText: 'Drive Date (YYYY-MM-DD)'))),
                ],
              ),
              const SizedBox(height: 10),
              TextField(controller: loc, decoration: const InputDecoration(labelText: 'Location')),
              const SizedBox(height: 10),
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  const Text('Eligible Courses', style: TextStyle(fontWeight: FontWeight.bold)),
                  TextButton(
                    onPressed: () => setSheet(() => selectedCourses.addAll(allCourses)),
                    child: const Text('Select All'),
                  ),
                ],
              ),
              Wrap(
                spacing: 6,
                children: allCourses.map((c) => FilterChip(
                      label: Text(c),
                      selected: selectedCourses.contains(c),
                      onSelected: (sel) => setSheet(() => sel ? selectedCourses.add(c) : selectedCourses.remove(c)),
                    )).toList(),
              ),
              const SizedBox(height: 8),
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  const Text('Eligible Branches', style: TextStyle(fontWeight: FontWeight.bold)),
                  TextButton(
                    onPressed: () => setSheet(() => selectedBranches.addAll(allBranches)),
                    child: const Text('Select All'),
                  ),
                ],
              ),
              Wrap(
                spacing: 6,
                children: allBranches.map((b) => FilterChip(
                      label: Text(b),
                      selected: selectedBranches.contains(b),
                      onSelected: (sel) => setSheet(() => sel ? selectedBranches.add(b) : selectedBranches.remove(b)),
                    )).toList(),
              ),
              const SizedBox(height: 10),
              TextField(controller: jd, maxLines: 3, decoration: const InputDecoration(labelText: 'Job Description *')),
              SwitchListTile(
                value: isActive,
                title: const Text('Drive Active'),
                onChanged: (v) => setSheet(() => isActive = v),
              ),
              const SizedBox(height: 10),
              FilledButton(
                onPressed: () async {
                  try {
                    final payload = {
                      'company_name': cname.text.trim(),
                      'job_role': role.text.trim(),
                      'category': category,
                      'package_lpa': pkg.text.trim(),
                      'min_cgpa': minCgpa.text.trim(),
                      'max_backlogs': int.tryParse(maxBl.text.trim()) ?? 0,
                      'location': loc.text.trim(),
                      'application_deadline': deadline.text.trim(),
                      'drive_date': driveDate.text.trim(),
                      'eligible_courses': selectedCourses.toList(),
                      'eligible_branches': selectedBranches.toList(),
                      'job_description': jd.text.trim(),
                      'is_active': isActive,
                    };
                    if (existing == null) {
                      await auth.api.post('/api/v1/admin/drives/', body: payload);
                    } else {
                      await auth.api.patch('/api/v1/admin/drives/${existing['id']}/', body: payload);
                    }
                    if (ctx.mounted) Navigator.pop(ctx, true);
                  } catch (e) {
                    if (ctx.mounted) showSnack(ctx, e.toString(), error: true);
                  }
                },
                child: Text(existing == null ? 'Create Drive' : 'Update Drive'),
              ),
            ],
          ),
        ),
      ),
    );
    if (saved == true) {
      if (mounted) showSnack(context, 'Company drive saved!');
      await _load();
    }
  }

  Future<void> _deleteDrive(int id) async {
    try {
      await context.read<AuthProvider>().api.delete('/api/v1/admin/drives/$id/');
      if (mounted) {
        showSnack(context, 'Drive deleted.');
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
      floatingActionButton: widget.readOnly
          ? null
          : FloatingActionButton.extended(
              onPressed: () => _openDriveForm(),
              icon: const Icon(Icons.add),
              label: const Text('New Drive'),
            ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: _load,
              child: ListView.builder(
                padding: const EdgeInsets.fromLTRB(16, 16, 16, 84),
                itemCount: _drives.length,
                itemBuilder: (_, i) {
                  final d = _drives[i] as Map<String, dynamic>;
                  return Padding(
                    padding: const EdgeInsets.only(bottom: 10),
                    child: GlassCard(
                      onTap: () => Navigator.push(
                        context,
                        MaterialPageRoute(
                          builder: (_) => DriveDetailScreen(driveId: d['id'] as int, isStudent: false),
                        ),
                      ).then((_) => _load()),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            children: [
                              CategoryBadge(category: '${d['category']}'),
                              const Spacer(),
                              Text('${d['package_lpa']} LPA', style: const TextStyle(fontWeight: FontWeight.w800)),
                            ],
                          ),
                          const SizedBox(height: 8),
                          Text('${d['company_name']} — ${d['job_role']}',
                              style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700)),
                          Text('Applied: ${d['applicant_count']}  •  Placed: ${d['placed_count']}',
                              style: const TextStyle(fontSize: 12)),
                          if (!widget.readOnly)
                            Row(
                              mainAxisAlignment: MainAxisAlignment.end,
                              children: [
                                IconButton(onPressed: () => _openDriveForm(d), icon: const Icon(Icons.edit_outlined)),
                                IconButton(onPressed: () => _deleteDrive(d['id'] as int), icon: const Icon(Icons.delete_outline)),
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
