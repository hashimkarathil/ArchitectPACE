
import 'package:flutter/material.dart';

import '../../../core/theme/app_colors.dart';
import 'project_detail_screen.dart';

class ClientProjectHistoryScreen extends StatelessWidget {
  final List<Map<String, dynamic>> projects;

  const ClientProjectHistoryScreen({
    super.key,
    required this.projects,
  });

  // STATUS NORMALIZATION
  String _getStatus(Map<String, dynamic> project) {
    return (project['status']?.toString() ?? '')
        .trim()
        .toLowerCase();
  }

  // PREVIOUS PROJECTS
  // Excludes Planning, Ongoing and Completed.
  List<Map<String, dynamic>> get previousProjects {
    return projects.where((project) {
      final status = _getStatus(project);

      return status != 'planning' &&
          status != 'ongoing' &&
          status != 'completed';
    }).toList();
  }

  // COMPLETED PROJECTS
  List<Map<String, dynamic>> get completedProjects {
    return projects.where((project) {
      return _getStatus(project) == 'completed';
    }).toList();
  }

  @override
  Widget build(BuildContext context) {
    return DefaultTabController(
      length: 2,
      child: Scaffold(
        backgroundColor: AppColors.background,
        appBar: AppBar(
          title: const Text('Project History'),
          bottom: const TabBar(
            indicatorColor: AppColors.olive,
            labelColor: AppColors.olive,
            unselectedLabelColor: AppColors.textSecondary,
            indicatorWeight: 3,
            tabs: [
              Tab(
                icon: Icon(Icons.history_rounded),
                text: 'Previous Projects',
              ),
              Tab(
                icon: Icon(Icons.check_circle_outline_rounded),
                text: 'Completed Projects',
              ),
            ],
          ),
        ),
        body: TabBarView(
          children: [
            _buildProjectList(
              previousProjects,
              isCompleted: false,
            ),
            _buildProjectList(
              completedProjects,
              isCompleted: true,
            ),
          ],
        ),
      ),
    );
  }

  // PROJECT LIST
  Widget _buildProjectList(
    List<Map<String, dynamic>> projectList, {
    required bool isCompleted,
  }) {
    if (projectList.isEmpty) {
      return _buildEmptyState(isCompleted: isCompleted);
    }

    return ListView.builder(
      padding: const EdgeInsets.all(20),
      itemCount: projectList.length,
      itemBuilder: (context, index) {
        final project = projectList[index];

        return _buildProjectCard(
          context,
          project,
          isCompleted: isCompleted,
        );
      },
    );
  }

  // PROJECT CARD
  Widget _buildProjectCard(
    BuildContext context,
    Map<String, dynamic> project, {
    required bool isCompleted,
  }) {
    final status = _getStatus(project);

    final statusColor = isCompleted
        ? AppColors.success
        : status == 'cancelled'
            ? AppColors.error
            : AppColors.terracotta;

    final statusText = status.isEmpty
        ? 'Previous Project'
        : status.replaceAll('_', ' ').toUpperCase();

    return Card(
      color: AppColors.surface,
      elevation: 0,
      margin: const EdgeInsets.only(bottom: 12),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
        side: const BorderSide(color: AppColors.border),
      ),
      child: InkWell(
        borderRadius: BorderRadius.circular(12),
        onTap: () {
          Navigator.push(
            context,
            MaterialPageRoute(
              builder: (_) => ClientProjectDetailScreen(
                project: project,
              ),
            ),
          );
        },
        child: Padding(
          padding: const EdgeInsets.all(15),
          child: Row(
            children: [
              Container(
                width: 48,
                height: 48,
                decoration: BoxDecoration(
                  color: statusColor.withValues(alpha: 0.10),
                  borderRadius: BorderRadius.circular(10),
                ),
                child: Icon(
                  isCompleted
                      ? Icons.check_circle_outline
                      : Icons.history_rounded,
                  color: statusColor,
                  size: 25,
                ),
              ),
              const SizedBox(width: 13),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      project['name']?.toString() ?? 'Project',
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(
                        fontSize: 15,
                        fontWeight: FontWeight.w700,
                        color: AppColors.ink,
                      ),
                    ),
                    const SizedBox(height: 5),
                    Text(
                      project['project_code']?.toString() ?? '',
                      style: const TextStyle(
                        fontSize: 12,
                        color: AppColors.textSecondary,
                      ),
                    ),
                    const SizedBox(height: 7),
                    Text(
                      statusText,
                      style: TextStyle(
                        fontSize: 11,
                        fontWeight: FontWeight.w700,
                        color: statusColor,
                      ),
                    ),
                  ],
                ),
              ),
              const Icon(
                Icons.chevron_right,
                color: AppColors.textSecondary,
              ),
            ],
          ),
        ),
      ),
    );
  }

  // EMPTY STATE
  Widget _buildEmptyState({
    required bool isCompleted,
  }) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(25),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(
              isCompleted
                  ? Icons.check_circle_outline_rounded
                  : Icons.history_rounded,
              size: 48,
              color: AppColors.textSecondary,
            ),
            const SizedBox(height: 14),
            Text(
              isCompleted
                  ? 'No Completed Projects'
                  : 'No Previous Projects',
              style: const TextStyle(
                fontSize: 18,
                fontWeight: FontWeight.w700,
                color: AppColors.ink,
              ),
            ),
            const SizedBox(height: 7),
            Text(
              isCompleted
                  ? 'Your completed projects will appear here.'
                  : 'Your previous projects will appear here.',
              textAlign: TextAlign.center,
              style: const TextStyle(
                fontSize: 13,
                color: AppColors.textSecondary,
              ),
            ),
          ],
        ),
      ),
    );
  }
}
