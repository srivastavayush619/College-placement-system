import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../providers/auth_provider.dart';
import '../../widgets/glass_widgets.dart';
import '../admin/admin_dashboard_screen.dart';
import '../admin/admin_drives_screen.dart';
import '../admin/admin_offcampus_screen.dart';
import '../admin/admin_students_screen.dart';
import '../auth/password_change_screen.dart';
import '../shared/policy_screen.dart';

class ManagementShell extends StatefulWidget {
  const ManagementShell({super.key});

  @override
  State<ManagementShell> createState() => _ManagementShellState();
}

class _ManagementShellState extends State<ManagementShell> {
  int _index = 0;

  static const _titles = [
    'F-HIRE • Management Oversight',
    'Drives Overview (Read-Only)',
    'Student Directory (Read-Only)',
    'Off-Campus Placed (Read-Only)',
    'Placement Policy',
  ];

  final _pages = const [
    AdminDashboardScreen(),
    AdminDrivesScreen(readOnly: true),
    AdminStudentsScreen(readOnly: true),
    AdminOffCampusScreen(readOnly: true),
    PolicyScreen(),
  ];

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    final user = auth.user ?? {};
    return Scaffold(
      appBar: AppBar(
        title: Text(_titles[_index], style: const TextStyle(fontWeight: FontWeight.w700)),
        actions: [
          const DarkLightToggleButton(),
          PopupMenuButton<String>(
            onSelected: (v) {
              if (v == 'password') {
                Navigator.push(context, MaterialPageRoute(builder: (_) => const PasswordChangeScreen()));
              }
              if (v == 'logout') auth.logout();
            },
            itemBuilder: (_) => [
              PopupMenuItem(enabled: false, child: Text('${user['full_name']} (Management)')),
              const PopupMenuDivider(),
              const PopupMenuItem(value: 'password', child: Text('Change Password')),
              const PopupMenuItem(value: 'logout', child: Text('Logout')),
            ],
          ),
        ],
      ),
      body: GlassBackground(child: _pages[_index]),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index,
        onDestinationSelected: (i) => setState(() => _index = i),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.analytics_outlined), label: 'Analytics'),
          NavigationDestination(icon: Icon(Icons.business_outlined), label: 'Drives'),
          NavigationDestination(icon: Icon(Icons.people_outline), label: 'Students'),
          NavigationDestination(icon: Icon(Icons.public), label: 'Off-Camp'),
          NavigationDestination(icon: Icon(Icons.policy_outlined), label: 'Policy'),
        ],
      ),
    );
  }
}
