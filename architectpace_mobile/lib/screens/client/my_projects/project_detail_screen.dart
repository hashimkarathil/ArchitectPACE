
import 'package:flutter/material.dart';

import '../messages/project_chat_screen.dart';
import '../../../core/theme/app_colors.dart';
import '../../../services/auth_service.dart';

import 'project_stages_screen.dart';
import 'progress_updates_screen.dart';
import 'three_d_experience_screen.dart';
import 'documents_screen.dart';
import 'site_media_screen.dart';
import 'billing_screen.dart';

class ClientProjectDetailScreen extends StatefulWidget {
  final Map<String, dynamic> project;
  final List<Map<String, dynamic>> projects;

  const ClientProjectDetailScreen({
    super.key,
    required this.project,
    this.projects = const [],
  });

  @override
  State<ClientProjectDetailScreen> createState() =>
      _ClientProjectDetailScreenState();
}

class _ClientProjectDetailScreenState
    extends State<ClientProjectDetailScreen> {
  final AuthService _authService = AuthService();

  late Map<String, dynamic> _projectData;

  bool _isLoading = true;
  String? _errorMessage;

  @override
  void initState() {
    super.initState();

    _projectData = Map<String, dynamic>.from(widget.project);

    _loadProjectDetails();
  }

  // LOAD PROJECT DETAIL FROM API
  Future<void> _loadProjectDetails() async {
    final projectId = int.tryParse(
      _projectData['id']?.toString() ?? '',
    );

    if (projectId == null) {
      if (!mounted) return;

      setState(() {
        _isLoading = false;
        _errorMessage = 'Invalid project ID.';
      });
      return;
    }

    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });

    try {
      final result = await _authService.getProjectDetail(projectId);

      if (!mounted) return;

      setState(() {
        _projectData = result;
        _isLoading = false;
      });
    } catch (e) {
      if (!mounted) return;

      setState(() {
        _isLoading = false;
        _errorMessage = e.toString().replaceFirst('Exception: ', '');
      });
    }
  }

  // OPEN PROJECT WORKSPACE MODULE
  void _openWorkspace(String module) {
    final projectId = int.tryParse(
      _projectData['id']?.toString() ?? '',
    );

    if (projectId == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Invalid project ID.'),
        ),
      );
      return;
    }

    Widget? screen;

    switch (module) {
      case 'STAGES':
        screen = ProjectStagesScreen(
          projectId: projectId,
          projectName: projectName,
        );
        break;

      case 'UPDATES':
        screen = ProgressUpdatesScreen(
          projectId: projectId,
          projectName: projectName,
        );
        break;

      case '3D':
        screen = ThreeDExperienceScreen(
          projectId: projectId,
          projectName: projectName,
        );
        break;

      case 'FILES':
        screen = DocumentsScreen(
          projectId: projectId,
          projectName: projectName,
        );
        break;

      case 'MEDIA':
        screen = SiteMediaScreen(
          projectId: projectId,
          projectName: projectName,
        );
        break;

      case 'BILLING':
        screen = BillingScreen(
          projectId: projectId,
          projectName: projectName,
        );
        break;
    }

    if (screen != null) {
      Navigator.push(
        context,
        MaterialPageRoute(
          builder: (_) => screen!,
        ),
      );
    }
  }

  // PROJECT DATA
  String get projectName =>
      _projectData['name']?.toString() ?? 'Project';

  String get projectCode =>
      _projectData['project_code']?.toString() ?? 'N/A';

  String get projectStatus =>
      _projectData['status']?.toString() ?? 'Unknown';

  String get projectLocation =>
      _projectData['location']?.toString() ?? 'Not available';

  String get description {
    final value = _projectData['description']?.toString();

    if (value == null || value.trim().isEmpty) {
      return 'No project description available.';
    }

    return value;
  }

  double get progress {
    return ((_projectData['progress'] as num?)?.toDouble() ?? 0)
        .clamp(0.0, 100.0);
  }

  String _formatDate(dynamic value) {
    if (value == null || value.toString().isEmpty) {
      return 'Not available';
    }

    try {
      final date = DateTime.parse(value.toString());

      const months = [
        'Jan',
        'Feb',
        'Mar',
        'Apr',
        'May',
        'Jun',
        'Jul',
        'Aug',
        'Sep',
        'Oct',
        'Nov',
        'Dec',
      ];

      return '${date.day.toString().padLeft(2, '0')} '
          '${months[date.month - 1]} ${date.year}';
    } catch (_) {
      return value.toString();
    }
  }

  String get startDate =>
      _formatDate(_projectData['start_date']);

  String get expectedEndDate =>
      _formatDate(_projectData['expected_end_date']);

  Color get statusColor {
    switch (projectStatus.toLowerCase()) {
      case 'ongoing':
      case 'completed':
        return AppColors.success;
      case 'on_hold':
        return AppColors.terracotta;
      case 'cancelled':
        return AppColors.error;
      default:
        return AppColors.textSecondary;
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppColors.background,
      appBar: AppBar(
        title: const Text('Project Details'),
        actions: [
          IconButton(
            onPressed: _loadProjectDetails,
            icon: const Icon(Icons.refresh_rounded),
            tooltip: 'Refresh project',
          ),
          const SizedBox(width: 6),
        ],
      ),
      floatingActionButton: FloatingActionButton(
        heroTag: 'client_project_chat',
        backgroundColor: AppColors.olive,
        foregroundColor: Colors.white,
        tooltip: 'Project Chat',
        onPressed: () {
          Navigator.push(
            context,
            MaterialPageRoute(
              builder: (_) => ProjectChatScreen(
                project: _projectData,
              ),
            ),
          );
        },
        child: const Icon(
          Icons.chat_rounded,
          size: 25,
        ),
      ),
      body: _isLoading
          ? const Center(
              child: CircularProgressIndicator(),
            )
          : _errorMessage != null
              ? _buildErrorState()
              : RefreshIndicator(
                  onRefresh: _loadProjectDetails,
                  color: AppColors.olive,
                  child: ListView(
                    padding: const EdgeInsets.fromLTRB(
                      18,
                      18,
                      18,
                      30,
                    ),
                    children: [
                      _buildHeroSection(),
                      const SizedBox(height: 22),
                      _buildProgressSection(),
                      const SizedBox(height: 22),
                      _buildOverviewSection(),
                      const SizedBox(height: 22),
                      _buildDescriptionSection(),
                      const SizedBox(height: 28),
                      _buildWorkspaceSection(),
                      const SizedBox(height: 20),
                    ],
                  ),
                ),
    );
  }

  // ERROR STATE
  Widget _buildErrorState() {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(28),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Container(
              height: 72,
              width: 72,
              decoration: BoxDecoration(
                color: AppColors.error.withValues(alpha: 0.08),
                borderRadius: BorderRadius.circular(22),
              ),
              child: const Icon(
                Icons.cloud_off_outlined,
                size: 34,
                color: AppColors.error,
              ),
            ),
            const SizedBox(height: 20),
            const Text(
              'Unable to Load Project',
              style: TextStyle(
                fontSize: 18,
                fontWeight: FontWeight.w700,
                color: AppColors.ink,
              ),
            ),
            const SizedBox(height: 8),
            Text(
              _errorMessage ?? 'Something went wrong.',
              textAlign: TextAlign.center,
              style: const TextStyle(
                color: AppColors.textSecondary,
                fontSize: 13,
                height: 1.5,
              ),
            ),
            const SizedBox(height: 22),
            ElevatedButton.icon(
              onPressed: _loadProjectDetails,
              icon: const Icon(Icons.refresh_rounded),
              label: const Text('Try Again'),
            ),
          ],
        ),
      ),
    );
  }

  // PREMIUM PROJECT HERO
  Widget _buildHeroSection() {
    return Container(
      width: double.infinity,
      height: 285,
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(24),
        gradient: const LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [
            AppColors.charcoal,
            AppColors.ink,
            AppColors.olive,
          ],
        ),
        boxShadow: [
          BoxShadow(
            color: AppColors.ink.withValues(alpha: 0.13),
            blurRadius: 20,
            offset: const Offset(0, 9),
          ),
        ],
      ),
      child: ClipRRect(
        borderRadius: BorderRadius.circular(24),
        child: Stack(
          children: [
            Padding(
              padding: const EdgeInsets.all(22),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 12,
                          vertical: 8,
                        ),
                        decoration: BoxDecoration(
                          color: AppColors.textWhite.withValues(
                            alpha: 0.12,
                          ),
                          borderRadius: BorderRadius.circular(30),
                          border: Border.all(
                            color: AppColors.textWhite.withValues(
                              alpha: 0.18,
                            ),
                          ),
                        ),
                        child: Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Container(
                              height: 7,
                              width: 7,
                              decoration: BoxDecoration(
                                color: statusColor,
                                shape: BoxShape.circle,
                              ),
                            ),
                            const SizedBox(width: 7),
                            Text(
                              projectStatus
                                  .replaceAll('_', ' ')
                                  .toUpperCase(),
                              style: const TextStyle(
                                color: AppColors.textWhite,
                                fontSize: 10,
                                fontWeight: FontWeight.w700,
                                letterSpacing: 1,
                              ),
                            ),
                          ],
                        ),
                      ),
                      const Icon(
                        Icons.business_rounded,
                        color: AppColors.bronze,
                        size: 25,
                      ),
                    ],
                  ),
                  const Spacer(),
                  Text(
                    projectCode,
                    style: const TextStyle(
                      color: AppColors.bronze,
                      fontSize: 12,
                      fontWeight: FontWeight.w700,
                      letterSpacing: 2,
                    ),
                  ),
                  const SizedBox(height: 9),
                  Text(
                    projectName,
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
                      color: AppColors.textWhite,
                      fontSize: 25,
                      height: 1.2,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  const SizedBox(height: 10),
                  Row(
                    children: [
                      const Icon(
                        Icons.location_on_outlined,
                        size: 15,
                        color: AppColors.textWhite,
                      ),
                      const SizedBox(width: 5),
                      Expanded(
                        child: Text(
                          projectLocation,
                          style: TextStyle(
                            color: AppColors.textWhite.withValues(
                              alpha: 0.78,
                            ),
                            fontSize: 12,
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 18),
                  Row(
                    children: [
                      const Icon(
                        Icons.calendar_today_outlined,
                        color: AppColors.bronze,
                        size: 14,
                      ),
                      const SizedBox(width: 7),
                      Text(
                        'Started $startDate',
                        style: TextStyle(
                          color: AppColors.textWhite.withValues(
                            alpha: 0.80,
                          ),
                          fontSize: 11,
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  // PROJECT PROGRESS
  Widget _buildProgressSection() {
    return _sectionContainer(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              const Text(
                'Project Progress',
                style: TextStyle(
                  fontSize: 17,
                  fontWeight: FontWeight.w700,
                  color: AppColors.ink,
                ),
              ),
              Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: 12,
                  vertical: 7,
                ),
                decoration: BoxDecoration(
                  color: AppColors.olive.withValues(alpha: 0.09),
                  borderRadius: BorderRadius.circular(20),
                ),
                child: Text(
                  '${progress.toStringAsFixed(0)}%',
                  style: const TextStyle(
                    color: AppColors.olive,
                    fontWeight: FontWeight.w700,
                    fontSize: 14,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 20),
          ClipRRect(
            borderRadius: BorderRadius.circular(20),
            child: LinearProgressIndicator(
              value: progress / 100,
              minHeight: 11,
              backgroundColor: AppColors.border,
              color: AppColors.olive,
            ),
          ),
          const SizedBox(height: 12),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              const Text(
                'Overall completion',
                style: TextStyle(
                  color: AppColors.textSecondary,
                  fontSize: 12,
                ),
              ),
              Text(
                'Expected: $expectedEndDate',
                style: const TextStyle(
                  color: AppColors.textSecondary,
                  fontSize: 11,
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  // PROJECT OVERVIEW
  Widget _buildOverviewSection() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Padding(
          padding: EdgeInsets.only(left: 3, bottom: 13),
          child: Text(
            'Project Overview',
            style: TextStyle(
              fontSize: 19,
              fontWeight: FontWeight.w700,
              color: AppColors.ink,
            ),
          ),
        ),
        Row(
          children: [
            Expanded(
              child: _informationCard(
                icon: Icons.location_on_outlined,
                title: 'Location',
                value: projectLocation,
              ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: _informationCard(
                icon: Icons.calendar_month_outlined,
                title: 'Start Date',
                value: startDate,
              ),
            ),
          ],
        ),
        const SizedBox(height: 12),
        _informationCard(
          icon: Icons.event_available_outlined,
          title: 'Expected Completion',
          value: expectedEndDate,
          fullWidth: true,
        ),
      ],
    );
  }

  Widget _informationCard({
    required IconData icon,
    required String title,
    required String value,
    bool fullWidth = false,
  }) {
    return Container(
      width: fullWidth ? double.infinity : null,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: AppColors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(
            icon,
            color: AppColors.olive,
            size: 21,
          ),
          const SizedBox(height: 13),
          Text(
            title,
            style: const TextStyle(
              color: AppColors.textSecondary,
              fontSize: 11,
            ),
          ),
          const SizedBox(height: 5),
          Text(
            value,
            style: const TextStyle(
              color: AppColors.ink,
              fontSize: 13,
              fontWeight: FontWeight.w600,
            ),
          ),
        ],
      ),
    );
  }

  // DESCRIPTION
  Widget _buildDescriptionSection() {
    return _sectionContainer(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Icon(
                Icons.description_outlined,
                color: AppColors.olive,
                size: 21,
              ),
              const SizedBox(width: 9),
              const Text(
                'About This Project',
                style: TextStyle(
                  fontSize: 16,
                  fontWeight: FontWeight.w700,
                  color: AppColors.ink,
                ),
              ),
            ],
          ),
          const SizedBox(height: 13),
          Text(
            description,
            style: const TextStyle(
              color: AppColors.textSecondary,
              fontSize: 13,
              height: 1.7,
            ),
          ),
        ],
      ),
    );
  }

  // PROJECT WORKSPACE
  Widget _buildWorkspaceSection() {
    final modules = [
      (
        Icons.account_tree_outlined,
        'Project Stages',
        'Construction stage progress',
        'STAGES',
      ),
      (
        Icons.timeline_rounded,
        'Progress Updates',
        'Latest team updates',
        'UPDATES',
      ),
      (
        Icons.view_in_ar_outlined,
        '3D Experience',
        '2D drawings, floor plans and interactive 3D models',
        '3D',
      ),
      (
        Icons.folder_open_outlined,
        'Documents',
        'Project documents and files',
        'FILES',
      ),
      (
        Icons.photo_library_outlined,
        'Site Media',
        'Construction photos and videos',
        'MEDIA',
      ),
      (
        Icons.receipt_long_outlined,
        'Billing',
        'Invoices and payment details',
        'BILLING',
      ),
    ];

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text(
          'Project Workspace',
          style: TextStyle(
            fontSize: 19,
            fontWeight: FontWeight.w700,
            color: AppColors.ink,
          ),
        ),
        const SizedBox(height: 5),
        const Text(
          'Explore your project resources and activities.',
          style: TextStyle(
            color: AppColors.textSecondary,
            fontSize: 12,
          ),
        ),
        const SizedBox(height: 16),
        GridView.builder(
          shrinkWrap: true,
          physics: const NeverScrollableScrollPhysics(),
          itemCount: modules.length,
          gridDelegate:
              const SliverGridDelegateWithFixedCrossAxisCount(
            crossAxisCount: 2,
            crossAxisSpacing: 12,
            mainAxisSpacing: 12,
            childAspectRatio: 1.35,
          ),
          itemBuilder: (context, index) {
            final module = modules[index];

            return _workspaceCard(
              icon: module.$1,
              title: module.$2,
              subtitle: module.$3,
              tag: module.$4,
              onTap: () => _openWorkspace(module.$4),
            );
          },
        ),
      ],
    );
  }

  // WORKSPACE CARD
  Widget _workspaceCard({
    required IconData icon,
    required String title,
    required String subtitle,
    required String tag,
    required VoidCallback onTap,
  }) {
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(17),
      child: Container(
        padding: const EdgeInsets.all(15),
        decoration: BoxDecoration(
          color: AppColors.surface,
          borderRadius: BorderRadius.circular(17),
          border: Border.all(color: AppColors.border),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Container(
                  height: 38,
                  width: 38,
                  decoration: BoxDecoration(
                    color: AppColors.olive.withValues(alpha: 0.09),
                    borderRadius: BorderRadius.circular(11),
                  ),
                  child: Icon(
                    icon,
                    color: AppColors.olive,
                    size: 20,
                  ),
                ),
                Text(
                  tag,
                  style: const TextStyle(
                    color: AppColors.bronze,
                    fontSize: 9,
                    fontWeight: FontWeight.w700,
                    letterSpacing: 0.8,
                  ),
                ),
              ],
            ),
            const Spacer(),
            Text(
              title,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(
                color: AppColors.ink,
                fontSize: 13,
                fontWeight: FontWeight.w700,
              ),
            ),
            const SizedBox(height: 4),
            Text(
              subtitle,
              maxLines: 2,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(
                color: AppColors.textSecondary,
                fontSize: 10,
                height: 1.3,
              ),
            ),
          ],
        ),
      ),
    );
  }

  // COMMON SECTION CONTAINER
  Widget _sectionContainer({
    required Widget child,
  }) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(18),
        border: Border.all(color: AppColors.border),
      ),
      child: child,
    );
  }
}
