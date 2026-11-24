
import 'package:flutter/material.dart';

import '../../services/auth_service.dart';
import '../../services/token_storage.dart';
import '../../core/theme/app_colors.dart';

import '../onboarding/onboarding_screen.dart';
import '../admin/admin_dashboard_screen.dart';
import '../staff/staff_dashboard_screen.dart';
import '../client/client_dashboard_screen.dart';

class SplashScreen extends StatefulWidget {
  const SplashScreen({super.key});

  @override
  State<SplashScreen> createState() => _SplashScreenState();
}

class _SplashScreenState extends State<SplashScreen> {
  final AuthService authService = AuthService();

  @override
  void initState() {
    super.initState();
    checkLogin();
  }

  Future<void> checkLogin() async {
    await Future.delayed(const Duration(seconds: 3));

    if (!mounted) return;

    try {
      final token = await TokenStorage.getAccessToken();

      if (token == null || token.isEmpty) {
        openOnboarding();
        return;
      }

      final profile = await authService.getProfile();
      final roleData = await authService.getRolesPermissions();

      if (!mounted) return;

      final List<dynamic> roles =
          (profile['roles'] ?? roleData['roles'] ?? [])
              as List<dynamic>;

      if (roles.contains('Admin')) {
        openDashboard(const AdminDashboardScreen());
      } else if (roles.contains('Client')) {
        openDashboard(const ClientDashboardScreen());
      } else if (roles.isNotEmpty) {
        openDashboard(const StaffDashboardScreen());
      } else {
        await TokenStorage.clearTokens();
        if (!mounted) return;
        openOnboarding();
      }
    } catch (error) {
      await TokenStorage.clearTokens();

      if (!mounted) return;

      openOnboarding();
    }
  }

  void openOnboarding() {
    Navigator.pushReplacement(
      context,
      MaterialPageRoute(
        builder: (context) => const OnboardingScreen(),
      ),
    );
  }

  void openDashboard(Widget dashboard) {
    Navigator.pushReplacement(
      context,
      MaterialPageRoute(
        builder: (context) => dashboard,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppColors.background,
      body: Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Container(
              width: 100,
              height: 100,
              decoration: BoxDecoration(
                color: AppColors.olive,
                borderRadius: BorderRadius.circular(22),
              ),
              child: const Icon(
                Icons.business,
                size: 55,
                color: AppColors.textWhite,
              ),
            ),
            const SizedBox(height: 24),
            const Text(
              'ArchitectPACE',
              style: TextStyle(
                fontSize: 30,
                fontWeight: FontWeight.bold,
                color: AppColors.ink,
                letterSpacing: 0.5,
              ),
            ),
            const SizedBox(height: 10),
            const Text(
              'ARCHITECTURE & PROJECT MANAGEMENT',
              textAlign: TextAlign.center,
              style: TextStyle(
                fontSize: 11,
                letterSpacing: 1.5,
                color: AppColors.textSecondary,
              ),
            ),
            const SizedBox(height: 50),
            const SizedBox(
              width: 25,
              height: 25,
              child: CircularProgressIndicator(
                strokeWidth: 2,
                color: AppColors.olive,
              ),
            ),
          ],
        ),
      ),
    );
  }
}
