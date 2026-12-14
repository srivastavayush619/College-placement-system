import 'package:flutter/material.dart';
import '../../core/theme.dart';
import '../../widgets/glass_widgets.dart';

class PolicyScreen extends StatelessWidget {
  const PolicyScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        const GlassCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'F-HIRE Placement Policy',
                style: TextStyle(fontSize: 18, fontWeight: FontWeight.w800),
              ),
              SizedBox(height: 6),
              Text(
                'All on-campus recruitment drives enforce the Dream > Core > Mass upgrade hierarchy and a strict 2-offer maximum cap.',
              ),
            ],
          ),
        ),
        const SizedBox(height: 12),
        _TierCard('Dream (Tier 1)', 'Highest category. Once placed in Dream, Core & Mass drives are blocked.', AppTheme.dreamPurple),
        const SizedBox(height: 10),
        _TierCard('Core (Tier 2)', 'Domain/core tech firms. Once placed in Core, Mass drives are blocked; Core & Dream allowed.', AppTheme.coreTeal),
        const SizedBox(height: 10),
        _TierCard('Mass (Tier 3)', 'Large recruiters. Placed students may still apply to Mass, Core, or Dream until 2 offers.', AppTheme.massSlate),
        const SizedBox(height: 14),
        GlassCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('Category Upgrade Matrix', style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
              const SizedBox(height: 10),
              SingleChildScrollView(
                scrollDirection: Axis.horizontal,
                child: DataTable(
                  columns: const [
                    DataColumn(label: Text('Current Status')),
                    DataColumn(label: Text('Mass')),
                    DataColumn(label: Text('Core')),
                    DataColumn(label: Text('Dream')),
                  ],
                  rows: const [
                    DataRow(cells: [DataCell(Text('Unplaced')), DataCell(Text('Allowed')), DataCell(Text('Allowed')), DataCell(Text('Allowed'))]),
                    DataRow(cells: [DataCell(Text('1x Mass')), DataCell(Text('Allowed')), DataCell(Text('Allowed')), DataCell(Text('Allowed'))]),
                    DataRow(cells: [DataCell(Text('1x Core')), DataCell(Text('Blocked')), DataCell(Text('Allowed')), DataCell(Text('Allowed'))]),
                    DataRow(cells: [DataCell(Text('1x Dream')), DataCell(Text('Blocked')), DataCell(Text('Blocked')), DataCell(Text('Allowed'))]),
                    DataRow(cells: [DataCell(Text('2 Offers (Cap)')), DataCell(Text('Blocked')), DataCell(Text('Blocked')), DataCell(Text('Blocked'))]),
                  ],
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }
}

class _TierCard extends StatelessWidget {
  final String title;
  final String body;
  final Color color;

  const _TierCard(this.title, this.body, this.color);

  @override
  Widget build(BuildContext context) {
    return GlassCard(
      child: Row(
        children: [
          Container(
            width: 10,
            height: 54,
            decoration: BoxDecoration(color: color, borderRadius: BorderRadius.circular(8)),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(title, style: TextStyle(fontWeight: FontWeight.bold, color: color, fontSize: 15)),
                const SizedBox(height: 4),
                Text(body, style: const TextStyle(fontSize: 13)),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
