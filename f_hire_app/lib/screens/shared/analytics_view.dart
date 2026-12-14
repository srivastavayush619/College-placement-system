import 'package:fl_chart/fl_chart.dart';
import 'package:flutter/material.dart';
import '../../core/theme.dart';
import '../../widgets/glass_widgets.dart';

class AnalyticsView extends StatelessWidget {
  final Map<String, dynamic> data;

  const AnalyticsView({super.key, required this.data});

  @override
  Widget build(BuildContext context) {
    final kpis = (data['kpis'] as Map<String, dynamic>?) ?? {};
    final charts = (data['chart_payload'] as Map<String, dynamic>?) ?? {};
    final branchRows = (data['branch_rows'] as List?) ?? [];
    final courseRows = (data['course_rows'] as List?) ?? [];

    final placedData = ((charts['placed_vs_unplaced']?['data']) as List?) ?? [0, 0];
    final placedVal = (placedData[0] as num).toDouble();
    final unplacedVal = (placedData[1] as num).toDouble();

    final jobsData = ((charts['jobs_offered']?['data']) as List?) ?? [0, 0, 0];
    final catOffers = ((charts['category_breakdown']?['offers']) as List?) ?? [0, 0, 0];

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        GridView.count(
          crossAxisCount: 2,
          shrinkWrap: true,
          physics: const NeverScrollableScrollPhysics(),
          mainAxisSpacing: 10,
          crossAxisSpacing: 10,
          childAspectRatio: 1.55,
          children: [
            _KpiTile('Total Students', '${kpis['total_students'] ?? 0}', 'Placed: ${kpis['placed_students'] ?? 0}', Icons.people, AppTheme.primaryBlue),
            _KpiTile('Placement Rate', '${kpis['placement_rate'] ?? 0}%', 'Offers: ${kpis['total_offers'] ?? 0}', Icons.trending_up, AppTheme.successGreen),
            _KpiTile('Highest CTC', '${kpis['highest_package'] ?? 0} LPA', 'Avg: ${kpis['average_package'] ?? 0} LPA', Icons.currency_rupee, AppTheme.warningAmber),
            _KpiTile('Campus Drives', '${kpis['total_drives'] ?? 0}', 'Ongoing: ${kpis['ongoing_drives'] ?? 0}', Icons.business, AppTheme.dreamPurple),
          ],
        ),
        const SizedBox(height: 14),
        GlassCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('Placed vs. Unplaced Students', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 15)),
              const SizedBox(height: 14),
              SizedBox(
                height: 180,
                child: (placedVal + unplacedVal) == 0
                    ? const Center(child: Text('No student records yet'))
                    : PieChart(
                        PieChartData(
                          sectionsSpace: 3,
                          centerSpaceRadius: 38,
                          sections: [
                            PieChartSectionData(
                              value: placedVal,
                              title: 'Placed\n${placedVal.toInt()}',
                              color: AppTheme.successGreen,
                              radius: 52,
                              titleStyle: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold, fontSize: 11),
                            ),
                            PieChartSectionData(
                              value: unplacedVal,
                              title: 'Unplaced\n${unplacedVal.toInt()}',
                              color: AppTheme.massSlate,
                              radius: 48,
                              titleStyle: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold, fontSize: 11),
                            ),
                          ],
                        ),
                      ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 12),
        GlassCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('Students vs. Jobs Offered (0 / 1 / 2)', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 15)),
              const SizedBox(height: 16),
              SizedBox(
                height: 180,
                child: BarChart(
                  BarChartData(
                    barGroups: [
                      _barGroup(0, (jobsData[0] as num).toDouble(), AppTheme.massSlate),
                      _barGroup(1, (jobsData[1] as num).toDouble(), AppTheme.primaryBlue),
                      _barGroup(2, (jobsData[2] as num).toDouble(), AppTheme.successGreen),
                    ],
                    titlesData: FlTitlesData(
                      topTitles: const AxisTitles(sideTitles: SideTitles(showTitles: false)),
                      rightTitles: const AxisTitles(sideTitles: SideTitles(showTitles: false)),
                      bottomTitles: AxisTitles(
                        sideTitles: SideTitles(
                          showTitles: true,
                          getTitlesWidget: (v, _) => Text(
                            v == 0 ? '0 Offers' : (v == 1 ? '1 Offer' : '2 Offers'),
                            style: const TextStyle(fontSize: 11),
                          ),
                        ),
                      ),
                    ),
                    borderData: FlBorderData(show: false),
                  ),
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 12),
        GlassCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('Category-Wise Offers (Mass / Core / Dream)', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 15)),
              const SizedBox(height: 16),
              SizedBox(
                height: 180,
                child: BarChart(
                  BarChartData(
                    barGroups: [
                      _barGroup(0, (catOffers[0] as num).toDouble(), AppTheme.massSlate),
                      _barGroup(1, (catOffers[1] as num).toDouble(), AppTheme.coreTeal),
                      _barGroup(2, (catOffers[2] as num).toDouble(), AppTheme.dreamPurple),
                    ],
                    titlesData: FlTitlesData(
                      topTitles: const AxisTitles(sideTitles: SideTitles(showTitles: false)),
                      rightTitles: const AxisTitles(sideTitles: SideTitles(showTitles: false)),
                      bottomTitles: AxisTitles(
                        sideTitles: SideTitles(
                          showTitles: true,
                          getTitlesWidget: (v, _) => Text(
                            v == 0 ? 'Mass' : (v == 1 ? 'Core' : 'Dream'),
                            style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w600),
                          ),
                        ),
                      ),
                    ),
                    borderData: FlBorderData(show: false),
                  ),
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 12),
        GlassCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('Branch-Wise Placement Statistics', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 15)),
              const SizedBox(height: 8),
              SingleChildScrollView(
                scrollDirection: Axis.horizontal,
                child: DataTable(
                  columns: const [
                    DataColumn(label: Text('Branch')),
                    DataColumn(label: Text('Total')),
                    DataColumn(label: Text('Placed')),
                    DataColumn(label: Text('Rate')),
                    DataColumn(label: Text('Offers')),
                    DataColumn(label: Text('M / C / D')),
                  ],
                  rows: branchRows
                      .map((r) => DataRow(cells: [
                            DataCell(Text('${r['branch']}')),
                            DataCell(Text('${r['total']}')),
                            DataCell(Text('${r['placed']}')),
                            DataCell(Text('${r['placement_rate']}%')),
                            DataCell(Text('${r['total_offers']}')),
                            DataCell(Text('${r['mass_offers']} / ${r['core_offers']} / ${r['dream_offers']}')),
                          ]))
                      .toList(),
                ),
              ),
            ],
          ),
        ),
        if (courseRows.isNotEmpty) ...[
          const SizedBox(height: 12),
          GlassCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('Course-Wise Statistics', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 15)),
                const SizedBox(height: 8),
                SingleChildScrollView(
                  scrollDirection: Axis.horizontal,
                  child: DataTable(
                    columns: const [
                      DataColumn(label: Text('Course')),
                      DataColumn(label: Text('Total')),
                      DataColumn(label: Text('Placed')),
                      DataColumn(label: Text('Rate')),
                      DataColumn(label: Text('Offers')),
                    ],
                    rows: courseRows
                        .map((r) => DataRow(cells: [
                              DataCell(Text('${r['course']}')),
                              DataCell(Text('${r['total']}')),
                              DataCell(Text('${r['placed']}')),
                              DataCell(Text('${r['placement_rate']}%')),
                              DataCell(Text('${r['total_offers']}')),
                            ]))
                        .toList(),
                  ),
                ),
              ],
            ),
          ),
        ],
      ],
    );
  }

  BarChartGroupData _barGroup(int x, double y, Color color) {
    return BarChartGroupData(
      x: x,
      barRods: [
        BarChartRodData(toY: y, color: color, width: 24, borderRadius: BorderRadius.circular(6)),
      ],
    );
  }
}

class _KpiTile extends StatelessWidget {
  final String title;
  final String value;
  final String sub;
  final IconData icon;
  final Color color;

  const _KpiTile(this.title, this.value, this.sub, this.icon, this.color);

  @override
  Widget build(BuildContext context) {
    return GlassCard(
      padding: const EdgeInsets.all(12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Expanded(child: Text(title, style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600))),
              Icon(icon, color: color, size: 20),
            ],
          ),
          Text(value, style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w800)),
          Text(sub, style: const TextStyle(fontSize: 11)),
        ],
      ),
    );
  }
}
