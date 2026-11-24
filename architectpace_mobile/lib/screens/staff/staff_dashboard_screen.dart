
import 'package:flutter/material.dart';

import '../../widgets/logout_button.dart';
import '../../core/theme/app_colors.dart';

class StaffDashboardScreen extends StatelessWidget {
  const StaffDashboardScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppColors.background,

      appBar: AppBar(
        title: const Text('ArchitectPACE'),
        actions: const [
          LogoutButton(),
        ],
      ),

      body: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Staff Dashboard',
              style: TextStyle(
                fontSize: 26,
                fontWeight: FontWeight.bold,
                color: AppColors.ink,
              ),
            ),

            const SizedBox(height: 8),

            const Text(
              'Welcome to your workspace.',
              style: TextStyle(
                fontSize: 16,
                color: AppColors.textSecondary,
              ),
            ),

            const SizedBox(height: 30),

            const Card(
              child: ListTile(
                leading: Icon(
                  Icons.folder_outlined,
                  color: AppColors.icon,
                ),
                title: Text('My Projects'),
                subtitle: Text('View assigned projects'),
              ),
            ),

            const Card(
              child: ListTile(
                leading: Icon(
                  Icons.task_outlined,
                  color: AppColors.icon,
                ),
                title: Text('Tasks'),
                subtitle: Text('Manage assigned tasks'),
              ),
            ),

            const Card(
              child: ListTile(
                leading: Icon(
                  Icons.photo_library_outlined,
                  color: AppColors.icon,
                ),
                title: Text('Project Media'),
                subtitle: Text('View project photos and videos'),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
