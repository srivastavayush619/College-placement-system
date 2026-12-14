import 'dart:math' as math;
import 'dart:ui';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../core/theme.dart';
import '../providers/theme_provider.dart';

/// Animated floating translucent glass shapes background matching F-HIRE web UI.
class GlassBackground extends StatefulWidget {
  final Widget child;
  final bool authGradient;

  const GlassBackground({
    super.key,
    required this.child,
    this.authGradient = false,
  });

  @override
  State<GlassBackground> createState() => _GlassBackgroundState();
}

class _GlassBackgroundState extends State<GlassBackground>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      vsync: this,
      duration: const Duration(seconds: 12),
    )..repeat(reverse: true);
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final isDark = Theme.of(context).brightness == Brightness.dark;
    final bgGradient = widget.authGradient
        ? const LinearGradient(
            begin: Alignment.topLeft,
            end: Alignment.bottomRight,
            colors: [Color(0xFF0F172A), Color(0xFF1E3A8A), Color(0xFF2563EB)],
          )
        : LinearGradient(
            begin: Alignment.topLeft,
            end: Alignment.bottomRight,
            colors: isDark
                ? const [Color(0xFF070D1A), Color(0xFF0F172A), Color(0xFF131F38)]
                : const [Color(0xFFEEF2FF), Color(0xFFF1F5F9), Color(0xFFE0F2FE)],
          );

    return Container(
      decoration: BoxDecoration(gradient: bgGradient),
      child: Stack(
        children: [
          AnimatedBuilder(
            animation: _controller,
            builder: (context, _) {
              final t = _controller.value;
              final dy1 = math.sin(t * math.pi * 2) * 18;
              final dy2 = math.cos(t * math.pi * 2) * 20;
              return IgnorePointer(
                child: Stack(
                  children: [
                    Positioned(
                      top: 40 + dy1,
                      left: -35,
                      child: _GlassOrb(size: 180, isDark: isDark || widget.authGradient),
                    ),
                    Positioned(
                      top: 110 - dy2,
                      right: -25,
                      child: Transform.rotate(
                        angle: 0.35 + t * 0.25,
                        child: _GlassDiamond(size: 130, isDark: isDark || widget.authGradient),
                      ),
                    ),
                    Positioned(
                      bottom: 90 + dy2,
                      left: 30,
                      child: _GlassOrb(size: 95, isDark: isDark || widget.authGradient),
                    ),
                    Positioned(
                      bottom: 40 - dy1,
                      right: 25,
                      child: Transform.rotate(
                        angle: -0.25 + t * 0.15,
                        child: _GlassDiamond(size: 110, isDark: isDark || widget.authGradient),
                      ),
                    ),
                  ],
                ),
              );
            },
          ),
          widget.child,
        ],
      ),
    );
  }
}

class _GlassOrb extends StatelessWidget {
  final double size;
  final bool isDark;

  const _GlassOrb({required this.size, required this.isDark});

  @override
  Widget build(BuildContext context) {
    return ClipOval(
      child: BackdropFilter(
        filter: ImageFilter.blur(sigmaX: 12, sigmaY: 12),
        child: Container(
          width: size,
          height: size,
          decoration: BoxDecoration(
            shape: BoxShape.circle,
            gradient: LinearGradient(
              begin: Alignment.topLeft,
              end: Alignment.bottomRight,
              colors: [
                Colors.white.withOpacity(isDark ? 0.16 : 0.48),
                Colors.white.withOpacity(isDark ? 0.04 : 0.14),
              ],
            ),
            border: Border.all(
              color: Colors.white.withOpacity(isDark ? 0.22 : 0.65),
              width: 1.2,
            ),
          ),
        ),
      ),
    );
  }
}

class _GlassDiamond extends StatelessWidget {
  final double size;
  final bool isDark;

  const _GlassDiamond({required this.size, required this.isDark});

  @override
  Widget build(BuildContext context) {
    return ClipRRect(
      borderRadius: BorderRadius.circular(28),
      child: BackdropFilter(
        filter: ImageFilter.blur(sigmaX: 12, sigmaY: 12),
        child: Container(
          width: size,
          height: size,
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(28),
            gradient: LinearGradient(
              begin: Alignment.topLeft,
              end: Alignment.bottomRight,
              colors: [
                Colors.white.withOpacity(isDark ? 0.14 : 0.44),
                Colors.white.withOpacity(isDark ? 0.03 : 0.12),
              ],
            ),
            border: Border.all(
              color: Colors.white.withOpacity(isDark ? 0.2 : 0.6),
              width: 1.2,
            ),
          ),
        ),
      ),
    );
  }
}

class GlassCard extends StatelessWidget {
  final Widget child;
  final EdgeInsetsGeometry padding;
  final VoidCallback? onTap;

  const GlassCard({
    super.key,
    required this.child,
    this.padding = const EdgeInsets.all(16),
    this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    final isDark = Theme.of(context).brightness == Brightness.dark;
    final box = ClipRRect(
      borderRadius: BorderRadius.circular(18),
      child: BackdropFilter(
        filter: ImageFilter.blur(sigmaX: 14, sigmaY: 14),
        child: Container(
          padding: padding,
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(18),
            color: (isDark ? const Color(0xFF111827) : Colors.white).withOpacity(isDark ? 0.72 : 0.8),
            border: Border.all(
              color: Colors.white.withOpacity(isDark ? 0.12 : 0.7),
              width: 1.1,
            ),
            boxShadow: [
              BoxShadow(
                color: Colors.black.withOpacity(isDark ? 0.28 : 0.06),
                blurRadius: 18,
                offset: const Offset(0, 8),
              ),
            ],
          ),
          child: child,
        ),
      ),
    );
    if (onTap != null) {
      return InkWell(
        borderRadius: BorderRadius.circular(18),
        onTap: onTap,
        child: box,
      );
    }
    return box;
  }
}

class CategoryBadge extends StatelessWidget {
  final String category;

  const CategoryBadge({super.key, required this.category});

  @override
  Widget build(BuildContext context) {
    Color bg = AppTheme.massSlate;
    if (category == 'Dream') bg = AppTheme.dreamPurple;
    if (category == 'Core') bg = AppTheme.coreTeal;
    return _PillBadge(label: category, color: bg);
  }
}

class EligibilityBadge extends StatelessWidget {
  final String status;

  const EligibilityBadge({super.key, required this.status});

  @override
  Widget build(BuildContext context) {
    Color bg = AppTheme.massSlate;
    if (status == 'Eligible') bg = AppTheme.successGreen;
    if (status == 'Applied') bg = AppTheme.primaryBlue;
    if (status == 'Ineligible (Criteria)') bg = AppTheme.dangerRed;
    if (status == 'Blocked (Placement Policy)') bg = AppTheme.warningAmber;
    return _PillBadge(label: status, color: bg);
  }
}

class AppStatusBadge extends StatelessWidget {
  final String status;

  const AppStatusBadge({super.key, required this.status});

  @override
  Widget build(BuildContext context) {
    Color bg = AppTheme.primaryBlue;
    if (status == 'Shortlisted') bg = AppTheme.coreTeal;
    if (status == 'Interviewed') bg = AppTheme.warningAmber;
    if (status == 'Placed') bg = AppTheme.successGreen;
    if (status == 'Rejected') bg = AppTheme.dangerRed;
    return _PillBadge(label: status, color: bg);
  }
}

class _PillBadge extends StatelessWidget {
  final String label;
  final Color color;

  const _PillBadge({required this.label, required this.color});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
      decoration: BoxDecoration(
        color: color,
        borderRadius: BorderRadius.circular(999),
      ),
      child: Text(
        label,
        style: const TextStyle(
          color: Colors.white,
          fontSize: 11,
          fontWeight: FontWeight.w700,
        ),
      ),
    );
  }
}

class DarkLightToggleButton extends StatelessWidget {
  const DarkLightToggleButton({super.key});

  @override
  Widget build(BuildContext context) {
    final themeProv = context.watch<ThemeProvider>();
    return IconButton(
      tooltip: themeProv.isDark ? 'Switch to Light Mode' : 'Switch to Dark Mode',
      onPressed: () => themeProv.toggle(),
      icon: Icon(themeProv.isDark ? Icons.light_mode : Icons.dark_mode),
    );
  }
}

void showSnack(BuildContext context, String message, {bool error = false}) {
  ScaffoldMessenger.of(context).showSnackBar(
    SnackBar(
      content: Text(message),
      backgroundColor: error ? AppTheme.dangerRed : AppTheme.successGreen,
      behavior: SnackBarBehavior.floating,
    ),
  );
}
