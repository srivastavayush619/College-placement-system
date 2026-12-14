import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../providers/auth_provider.dart';
import '../../widgets/glass_widgets.dart';
import '../auth/password_change_screen.dart';
import '../shared/policy_screen.dart';
import 'student_applications_screen.dart';
import 'student_dashboard_screen.dart';
import 'student_drives_screen.dart';
import 'student_offcampus_screen.dart';
import 'student_profile_screen.dart';

class StudentShell extends StatefulWidget {
  const StudentShell({super.key});

  @override
  State<StudentShell> createState() => _StudentShellState();
}

class _StudentShellState extends State<StudentShell> {
  int _index = 0;

  static const _titles = [
    'F-HIRE • Student Dashboard',
    'On-Campus Drives',
    'My Applications',
    'Off-Campus Tracker',
    'My Profile & Resume',
    'Placement Policy',
  ];

  final _pages = const [
    StudentDashboardScreen(),
    StudentDrivesScreen(),
    StudentApplicationsScreen(),
    StudentOffCampusScreen(),
    StudentProfileScreen(),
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
              if (v == 'policy') setState(() => _index = 5);
              if (v == 'password') {
                Navigator.push(context, MaterialPageRoute(builder: (_) => const PasswordChangeScreen()));
              }
              if (v == 'logout') auth.logout();
            },
            itemBuilder: (_) => [
              PopupMenuItem(enabled: false, child: Text('@${user['username']} (Student)')),
              const PopupMenuDivider(),
              const PopupMenuItem(value: 'policy', child: Text('Placement Policy')),
              const PopupMenuItem(value: 'password', child: Text('Change Password')),
              const PopupMenuItem(value: 'logout', child: Text('Logout')),
            ],
          ),
        ],
      ),
      body: GlassBackground(child: _pages[_index]),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index > 4 ? 0 : _index,
        onDestinationSelected: (i) => setState(() => _index = i),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.dashboard_outlined), label: 'Home'),
          NavigationDestination(icon: Icon(Icons.work_outline), label: 'Drives'),
          NavigationDestination(icon: Icon(Icons.assignment_turned_in_outlined), label: 'Applied'),
          NavigationDestination(icon: Icon(Icons.public), label: 'Off-Campus'),
          NavigationDestination(icon: Icon(Icons.person_outline), label: 'Profile'),
        ],
      ),
    );
  }
}
