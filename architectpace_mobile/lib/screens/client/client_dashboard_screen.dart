
import 'dart:math' as math;
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../../core/theme/app_colors.dart';
import '../../services/auth_service.dart';

import 'messages/messages_screen.dart';
import 'my_projects/project_detail_screen.dart';
import 'profile/client_profile_screen.dart';

class ClientDashboardScreen extends StatefulWidget {
  const ClientDashboardScreen({super.key});

  @override
  State<ClientDashboardScreen> createState() =>
      _ClientDashboardScreenState();
}

class _ClientDashboardScreenState extends State<ClientDashboardScreen> {
  final AuthService _authService = AuthService();

  final TextEditingController _projectSearchController =
      TextEditingController();

  bool isLoading = true;
  String? errorMessage;

  Map<String, dynamic> profile = {};
  List<Map<String, dynamic>> projects = [];

  String? profilePhotoUrl;

  int currentIndex = 0;
  int unreadMessageCount = 0;

  String _projectSearchQuery = '';
  String _progressSort = 'high_to_low';
  String _statusFilter = 'all';

  Timer? _notificationTimer;
  bool _isFetchingNotificationCount = false;

  static const double _navClearance = 100;

  @override
  void initState() {
    super.initState();

    loadDashboard();
    _loadUnreadMessageCount();

    _notificationTimer = Timer.periodic(
      const Duration(seconds: 30),
      (_) {
        _loadUnreadMessageCount();
      },
    );
  }

  @override
  void dispose() {
    _notificationTimer?.cancel();
    _projectSearchController.dispose();
    super.dispose();
  }

  // ---------------------------------------------------------------------------
  // DATA
  // ---------------------------------------------------------------------------

  Future<void> loadDashboard() async {
    if (mounted) {
      setState(() {
        isLoading = true;
        errorMessage = null;
      });
    }

    try {
      final profileData = await _authService.getProfile();
      final projectData = await _authService.getProjects();

      final rawResults = projectData['results'] ??
          projectData['projects'] ??
          [];

      final List<dynamic> projectResults =
          rawResults is List ? rawResults : <dynamic>[];

      final loadedProjects = projectResults
          .whereType<Map>()
          .map((project) => Map<String, dynamic>.from(project))
          .toList();

      String? loadedProfilePhoto;

      try {
        loadedProfilePhoto =
            await _authService.getClientProfilePhoto();

        debugPrint('DASHBOARD PROFILE PHOTO: $loadedProfilePhoto');
      } catch (e) {
        debugPrint('DASHBOARD PROFILE PHOTO ERROR: $e');
      }

      if (!mounted) return;

      setState(() {
        profile = Map<String, dynamic>.from(profileData);
        projects = loadedProjects;
        profilePhotoUrl = loadedProfilePhoto;
        isLoading = false;
      });
    } catch (e) {
      if (!mounted) return;

      setState(() {
        errorMessage = e.toString();
        isLoading = false;
      });
    }
  }

  // ---------------------------------------------------------------------------
  // USER INFORMATION
  // ---------------------------------------------------------------------------

  String get clientName {
    final first = (profile['first_name'] ?? '').toString().trim();
    final last = (profile['last_name'] ?? '').toString().trim();

    final fullName = '$first $last'.trim();

    return fullName.isEmpty
        ? (profile['username'] ?? 'Client').toString()
        : fullName;
  }

  String get firstName {
    final first = (profile['first_name'] ?? '').toString().trim();

    return first.isNotEmpty ? first : clientName.split(' ').first;
  }

  String get clientInitials {
    final name = clientName.trim();

    if (name.isEmpty) return 'C';

    final parts = name.split(RegExp(r'\s+'));

    if (parts.length == 1) {
      return parts.first.substring(0, 1).toUpperCase();
    }

    return '${parts.first[0]}${parts.last[0]}'.toUpperCase();
  }

  // ---------------------------------------------------------------------------
  // PROJECT FILTERS AND SORTING
  // ---------------------------------------------------------------------------

  String _projectStatus(Map<String, dynamic> project) {
    return (project['status'] ?? '').toString().toLowerCase().trim();
  }

  double _getProjectProgress(Map<String, dynamic> project) {
    final value = project['progress'];

    double progress;

    if (value is num) {
      progress = value.toDouble();
    } else {
      progress = double.tryParse(value?.toString() ?? '') ?? 0.0;
    }

    return progress.clamp(0.0, 100.0).toDouble();
  }

  List<Map<String, dynamic>> get ongoingProjects =>
      projects.where((p) => _projectStatus(p) == 'ongoing').toList();

  List<Map<String, dynamic>> get activeProjects {
    return projects.where((p) {
      final status = _projectStatus(p);

      return status == 'planning' ||
          status == 'ongoing' ||
          status == 'on_hold';
    }).toList();
  }

  List<Map<String, dynamic>> get completedProjects =>
      projects.where((p) => _projectStatus(p) == 'completed').toList();

  // Search, filter and sort active projects.
  List<Map<String, dynamic>> get filteredActiveProjects {
    final query = _projectSearchQuery.trim().toLowerCase();

    final result = activeProjects.where((project) {
      final name = (project['name'] ?? '').toString().toLowerCase();
      final code =
          (project['project_code'] ?? '').toString().toLowerCase();
      final location =
          (project['location'] ?? '').toString().toLowerCase();

      final matchesSearch = query.isEmpty ||
          name.contains(query) ||
          code.contains(query) ||
          location.contains(query);

      final status = _projectStatus(project);

      final matchesStatus =
          _statusFilter == 'all' || status == _statusFilter;

      return matchesSearch && matchesStatus;
    }).toList();

    result.sort((a, b) {
      final progressA = _getProjectProgress(a);
      final progressB = _getProjectProgress(b);

      if (_progressSort == 'low_to_high') {
        return progressA.compareTo(progressB);
      }

      return progressB.compareTo(progressA);
    });

    return result;
  }

  int get totalProjects => projects.length;

  int get ongoingCount => ongoingProjects.length;

  int get completedCount => completedProjects.length;

  double get averageProgress {
    if (ongoingProjects.isEmpty) return 0;

    final total = ongoingProjects.fold<double>(
      0,
      (sum, project) => sum + _getProjectProgress(project),
    );

    return total / ongoingProjects.length;
  }

  void _clearProjectFilters() {
    setState(() {
      _projectSearchQuery = '';
      _progressSort = 'high_to_low';
      _statusFilter = 'all';
      _projectSearchController.clear();
    });
  }

  // ---------------------------------------------------------------------------
  // GREETING
  // ---------------------------------------------------------------------------

  String get greeting {
    final hour = DateTime.now().hour;

    if (hour < 12) return 'Good morning';
    if (hour < 17) return 'Good afternoon';

    return 'Good evening';
  }

  // ---------------------------------------------------------------------------
  // NOTIFICATIONS
  // ---------------------------------------------------------------------------

  Future<void> _loadUnreadMessageCount() async {
    if (_isFetchingNotificationCount) return;

    _isFetchingNotificationCount = true;

    try {
      final count =
          await _authService.getUnreadMessageNotificationCount();

      if (!mounted) return;

      if (unreadMessageCount != count) {
        setState(() {
          unreadMessageCount = count;
        });
      }
    } catch (e) {
      debugPrint('MESSAGE NOTIFICATION ERROR: $e');
    } finally {
      _isFetchingNotificationCount = false;
    }
  }

  void _openMessagesFromNotification() {
    HapticFeedback.selectionClick();

    setState(() {
      currentIndex = 2;
    });
  }

  // ---------------------------------------------------------------------------
  // NAVIGATION
  // ---------------------------------------------------------------------------

  void _openProfile() {
    HapticFeedback.selectionClick();

    setState(() {
      currentIndex = 3;
    });
  }

  void _openProject(Map<String, dynamic> project) {
    HapticFeedback.selectionClick();

    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (_) => ClientProjectDetailScreen(
          project: project,
          projects: projects,
        ),
      ),
    );
  }

  // ---------------------------------------------------------------------------
  // APP BAR
  // ---------------------------------------------------------------------------

  PreferredSizeWidget _buildAppBar() {
    return AppBar(
      elevation: 0,
      scrolledUnderElevation: 0,
      backgroundColor: AppColors.primary,
      titleSpacing: 20,
      toolbarHeight: 64,
      title: const Text(
        'ArchitectPACE',
        style: TextStyle(
          fontSize: 16,
          fontWeight: FontWeight.w700,
          color: AppColors.textWhite,
        ),
      ),
      actions: [
        IconButton(
          tooltip: 'Messages',
          onPressed: _openMessagesFromNotification,
          icon: SizedBox(
            width: 30,
            height: 30,
            child: Stack(
              clipBehavior: Clip.none,
              children: [
                const Center(
                  child: Icon(
                    Icons.notifications_none_rounded,
                    color: AppColors.textWhite,
                    size: 26,
                  ),
                ),
                if (unreadMessageCount > 0)
                  Positioned(
                    top: -3,
                    right: -5,
                    child: Container(
                      constraints: const BoxConstraints(
                        minWidth: 17,
                        minHeight: 17,
                      ),
                      padding: const EdgeInsets.symmetric(
                        horizontal: 4,
                        vertical: 2,
                      ),
                      decoration: BoxDecoration(
                        color: AppColors.error,
                        borderRadius: BorderRadius.circular(20),
                        border: Border.all(
                          color: AppColors.primary,
                          width: 1.5,
                        ),
                      ),
                      child: Center(
                        child: Text(
                          unreadMessageCount > 99
                              ? '99+'
                              : unreadMessageCount.toString(),
                          style: const TextStyle(
                            color: Colors.white,
                            fontSize: 9,
                            fontWeight: FontWeight.w800,
                          ),
                        ),
                      ),
                    ),
                  ),
              ],
            ),
          ),
        ),

        GestureDetector(
          onTap: _openProfile,
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            child: CircleAvatar(
              radius: 19,
              backgroundColor:
                  AppColors.textWhite.withValues(alpha: 0.18),
              child: ClipOval(
                child: profilePhotoUrl == null ||
                        profilePhotoUrl!.isEmpty
                    ? _profileFallback()
                    : Image.network(
                        profilePhotoUrl!,
                        width: 38,
                        height: 38,
                        fit: BoxFit.cover,
                        errorBuilder: (context, error, stackTrace) {
                          debugPrint(
                            'Dashboard Profile Image URL: $profilePhotoUrl',
                          );
                          debugPrint(
                            'Dashboard Profile Image Error: $error',
                          );

                          return _profileFallback();
                        },
                      ),
              ),
            ),
          ),
        ),
      ],
    );
  }

  Widget _profileFallback() {
    return Center(
      child: Text(
        clientInitials,
        style: const TextStyle(
          color: AppColors.textWhite,
          fontWeight: FontWeight.w700,
          fontSize: 12,
        ),
      ),
    );
  }

  EdgeInsets get _pagePadding =>
      const EdgeInsets.fromLTRB(20, 22, 20, _navClearance);

  // ---------------------------------------------------------------------------
  // HOME PAGE
  // ---------------------------------------------------------------------------

  Widget _buildHomePage() {
    return RefreshIndicator(
      onRefresh: loadDashboard,
      color: AppColors.primary,
      child: ListView(
        key: const PageStorageKey('client-home'),
        padding: _pagePadding,
        physics: const AlwaysScrollableScrollPhysics(),
        children: [
          Text(
            greeting,
            style: const TextStyle(
              fontSize: 14,
              fontWeight: FontWeight.w500,
              color: AppColors.textSecondary,
            ),
          ),
          const SizedBox(height: 4),
          Text(
            firstName,
            style: const TextStyle(
              fontSize: 29,
              height: 1.15,
              fontWeight: FontWeight.w800,
              letterSpacing: -0.5,
              color: AppColors.ink,
            ),
          ),
          const SizedBox(height: 5),
          const Text(
            "Here's your project overview.",
            style: TextStyle(
              fontSize: 13,
              color: AppColors.textSecondary,
            ),
          ),
          const SizedBox(height: 22),

          _buildProgressCard(),

          const SizedBox(height: 16),

          Row(
            children: [
              Expanded(
                child: _miniStat(
                  'Total',
                  totalProjects,
                  Icons.folder_outlined,
                  AppColors.primary,
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: _miniStat(
                  'Ongoing',
                  ongoingCount,
                  Icons.pending_actions_outlined,
                  AppColors.accent,
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: _miniStat(
                  'Done',
                  completedCount,
                  Icons.task_alt_rounded,
                  AppColors.success,
                ),
              ),
            ],
          ),

          const SizedBox(height: 28),

          _sectionHeader('Active Projects'),

          const SizedBox(height: 12),

          _buildProjectSearchAndFilter(),

          const SizedBox(height: 12),

          _buildProjectResultCount(),

          const SizedBox(height: 12),

          if (filteredActiveProjects.isEmpty)
            _buildNoMatchingProjects()
          else
            ...filteredActiveProjects.map(_projectCard),
        ],
      ),
    );
  }

  // ---------------------------------------------------------------------------
  // AVERAGE PROGRESS CARD
  // ---------------------------------------------------------------------------

  Widget _buildProgressCard() {
    final progress = averageProgress.clamp(0.0, 100.0);

    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: AppColors.primary,
        borderRadius: BorderRadius.circular(18),
      ),
      child: Row(
        children: [
          _ProgressRing(
            value: progress / 100,
            size: 82,
            stroke: 8,
            child: Text(
              '${progress.toStringAsFixed(0)}%',
              style: const TextStyle(
                color: Colors.white,
                fontSize: 20,
                fontWeight: FontWeight.w800,
              ),
            ),
          ),
          const SizedBox(width: 18),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Average Progress',
                  style: TextStyle(
                    color: Colors.white,
                    fontSize: 16,
                    fontWeight: FontWeight.w700,
                  ),
                ),
                const SizedBox(height: 6),
                Text(
                  ongoingCount == 0
                      ? 'No ongoing projects right now.'
                      : 'Across $ongoingCount ongoing '
                          '${ongoingCount == 1 ? 'project' : 'projects'}.',
                  style: const TextStyle(
                    color: Colors.white70,
                    fontSize: 12,
                    height: 1.4,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  // ---------------------------------------------------------------------------
  // STATISTICS
  // ---------------------------------------------------------------------------

  Widget _miniStat(
    String label,
    int value,
    IconData icon,
    Color color,
  ) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: _cardDecoration(),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                width: 32,
                height: 32,
                decoration: BoxDecoration(
                  color: color.withValues(alpha: 0.12),
                  borderRadius: BorderRadius.circular(9),
                ),
                child: Icon(
                  icon,
                  size: 17,
                  color: color,
                ),
              ),
              const SizedBox(width: 7),
              Expanded(
                child: FittedBox(
                  fit: BoxFit.scaleDown,
                  alignment: Alignment.centerLeft,
                  child: Text(
                    value.toString().padLeft(2, '0'),
                    style: const TextStyle(
                      fontSize: 21,
                      fontWeight: FontWeight.w800,
                      color: AppColors.ink,
                    ),
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 9),
          Text(
            label,
            style: const TextStyle(
              fontSize: 11,
              fontWeight: FontWeight.w600,
              color: AppColors.textSecondary,
            ),
          ),
        ],
      ),
    );
  }

  // ---------------------------------------------------------------------------
  // ACTIVE PROJECT CARD
  // ---------------------------------------------------------------------------

  Widget _projectCard(Map<String, dynamic> project) {
    final progress = _getProjectProgress(project);

    final code = (project['project_code'] ?? '').toString();
    final location = (project['location'] ?? '').toString();

    final projectInfo = [code, location]
        .where((item) => item.isNotEmpty)
        .join('  •  ');

    final status = _projectStatus(project);

    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      decoration: _cardDecoration(),
      child: Material(
        color: Colors.transparent,
        borderRadius: BorderRadius.circular(15),
        child: InkWell(
          borderRadius: BorderRadius.circular(15),
          onTap: () => _openProject(project),
          child: Padding(
            padding: const EdgeInsets.all(15),
            child: Row(
              children: [
                Container(
                  width: 48,
                  height: 48,
                  decoration: BoxDecoration(
                    color: AppColors.primaryTint,
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: const Icon(
                    Icons.home_work_outlined,
                    size: 24,
                    color: AppColors.primary,
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        (project['name'] ?? 'Project').toString(),
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(
                          fontSize: 14,
                          fontWeight: FontWeight.w700,
                          color: AppColors.ink,
                        ),
                      ),
                      if (projectInfo.isNotEmpty) ...[
                        const SizedBox(height: 3),
                        Text(
                          projectInfo,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(
                            fontSize: 11,
                            color: AppColors.textSecondary,
                          ),
                        ),
                      ],
                      const SizedBox(height: 8),
                      Row(
                        children: [
                          _buildStatusLabel(status),
                          const Spacer(),
                          Text(
                            '${progress.toStringAsFixed(0)}%',
                            style: const TextStyle(
                              fontSize: 12,
                              fontWeight: FontWeight.w700,
                              color: AppColors.ink,
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 7),
                      ClipRRect(
                        borderRadius: BorderRadius.circular(8),
                        child: LinearProgressIndicator(
                          value: progress / 100,
                          minHeight: 5,
                          backgroundColor: AppColors.border,
                          color: AppColors.primary,
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(width: 5),
                const Icon(
                  Icons.chevron_right_rounded,
                  color: AppColors.textSecondary,
                  size: 21,
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildStatusLabel(String status) {
    final String label;
    final Color color;

    switch (status) {
      case 'planning':
        label = 'Planning';
        color = AppColors.warning;
        break;
      case 'on_hold':
        label = 'On Hold';
        color = AppColors.textSecondary;
        break;
      case 'ongoing':
        label = 'Ongoing';
        color = AppColors.accent;
        break;
      default:
        label = status.isEmpty ? 'Active' : status;
        color = AppColors.primary;
    }

    return Container(
      padding: const EdgeInsets.symmetric(
        horizontal: 8,
        vertical: 4,
      ),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.10),
        borderRadius: BorderRadius.circular(6),
      ),
      child: Text(
        label,
        style: TextStyle(
          fontSize: 10,
          fontWeight: FontWeight.w700,
          color: color,
        ),
      ),
    );
  }

  // ---------------------------------------------------------------------------
  // PROJECT SEARCH AND FILTER
  // ---------------------------------------------------------------------------

  Widget _buildProjectSearchAndFilter() {
    return Row(
      children: [
        Expanded(
          child: Container(
            height: 48,
            decoration: BoxDecoration(
              color: AppColors.surface,
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: AppColors.border),
            ),
            child: TextField(
              controller: _projectSearchController,
              onChanged: (value) {
                setState(() {
                  _projectSearchQuery = value;
                });
              },
              textInputAction: TextInputAction.search,
              style: const TextStyle(
                fontSize: 13,
                color: AppColors.ink,
              ),
              decoration: InputDecoration(
                hintText: 'Search projects...',
                hintStyle: const TextStyle(
                  fontSize: 13,
                  color: AppColors.textMuted,
                ),
                prefixIcon: const Icon(
                  Icons.search_rounded,
                  color: AppColors.textSecondary,
                  size: 21,
                ),
                suffixIcon: _projectSearchQuery.isNotEmpty
                    ? IconButton(
                        tooltip: 'Clear search',
                        onPressed: () {
                          _projectSearchController.clear();

                          setState(() {
                            _projectSearchQuery = '';
                          });
                        },
                        icon: const Icon(
                          Icons.close_rounded,
                          size: 18,
                          color: AppColors.textSecondary,
                        ),
                      )
                    : null,
                border: InputBorder.none,
                contentPadding:
                    const EdgeInsets.symmetric(vertical: 13),
              ),
            ),
          ),
        ),
        const SizedBox(width: 10),
        PopupMenuButton<String>(
          tooltip: 'Filter and sort projects',
          onSelected: (value) {
            setState(() {
              switch (value) {
                case 'high_to_low':
                case 'low_to_high':
                  _progressSort = value;
                  break;

                case 'all':
                case 'planning':
                case 'ongoing':
                case 'on_hold':
                  _statusFilter = value;
                  break;

                case 'reset':
                  _progressSort = 'high_to_low';
                  _statusFilter = 'all';
                  _projectSearchQuery = '';
                  _projectSearchController.clear();
                  break;
              }
            });
          },
          offset: const Offset(0, 48),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(12),
          ),
          itemBuilder: (context) => [
            const PopupMenuItem<String>(
              enabled: false,
              child: Text(
                'SORT BY PROGRESS',
                style: TextStyle(
                  fontSize: 10,
                  fontWeight: FontWeight.w800,
                  color: AppColors.textSecondary,
                ),
              ),
            ),
            PopupMenuItem<String>(
              value: 'high_to_low',
              child: Row(
                children: [
                  const Icon(
                    Icons.arrow_downward_rounded,
                    size: 18,
                  ),
                  const SizedBox(width: 10),
                  const Expanded(
                    child: Text('Highest progress first'),
                  ),
                  if (_progressSort == 'high_to_low')
                    const Icon(Icons.check, size: 18),
                ],
              ),
            ),
            PopupMenuItem<String>(
              value: 'low_to_high',
              child: Row(
                children: [
                  const Icon(
                    Icons.arrow_upward_rounded,
                    size: 18,
                  ),
                  const SizedBox(width: 10),
                  const Expanded(
                    child: Text('Lowest progress first'),
                  ),
                  if (_progressSort == 'low_to_high')
                    const Icon(Icons.check, size: 18),
                ],
              ),
            ),
            const PopupMenuDivider(),
            const PopupMenuItem<String>(
              enabled: false,
              child: Text(
                'FILTER BY STATUS',
                style: TextStyle(
                  fontSize: 10,
                  fontWeight: FontWeight.w800,
                  color: AppColors.textSecondary,
                ),
              ),
            ),
            PopupMenuItem<String>(
              value: 'all',
              child: _buildFilterMenuRow(
                'All Status',
                _statusFilter == 'all',
              ),
            ),
            PopupMenuItem<String>(
              value: 'planning',
              child: _buildFilterMenuRow(
                'Planning',
                _statusFilter == 'planning',
              ),
            ),
            PopupMenuItem<String>(
              value: 'ongoing',
              child: _buildFilterMenuRow(
                'Ongoing',
                _statusFilter == 'ongoing',
              ),
            ),
            PopupMenuItem<String>(
              value: 'on_hold',
              child: _buildFilterMenuRow(
                'On Hold',
                _statusFilter == 'on_hold',
              ),
            ),
            const PopupMenuDivider(),
            const PopupMenuItem<String>(
              value: 'reset',
              child: Row(
                children: [
                  Icon(
                    Icons.refresh_rounded,
                    size: 18,
                  ),
                  SizedBox(width: 10),
                  Text('Reset filters'),
                ],
              ),
            ),
          ],
          child: Container(
            width: 48,
            height: 48,
            decoration: BoxDecoration(
              color: AppColors.surface,
              borderRadius: BorderRadius.circular(12),
              border: Border.all(
                color: _statusFilter != 'all' ||
                        _progressSort != 'high_to_low'
                    ? AppColors.primary
                    : AppColors.border,
              ),
            ),
            child: Stack(
              alignment: Alignment.center,
              children: [
                Icon(
                  Icons.tune_rounded,
                  color: AppColors.primary,
                  size: 22,
                ),
                if (_statusFilter != 'all' ||
                    _progressSort != 'high_to_low')
                  Positioned(
                    top: 9,
                    right: 9,
                    child: Container(
                      width: 7,
                      height: 7,
                      decoration: const BoxDecoration(
                        color: AppColors.accent,
                        shape: BoxShape.circle,
                      ),
                    ),
                  ),
              ],
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildFilterMenuRow(String label, bool selected) {
    return Row(
      children: [
        Expanded(child: Text(label)),
        if (selected)
          const Icon(
            Icons.check,
            size: 18,
            color: AppColors.primary,
          ),
      ],
    );
  }

  Widget _buildProjectResultCount() {
    final count = filteredActiveProjects.length;
    final total = activeProjects.length;

    return Row(
      children: [
        Text(
          '$count of $total active ${total == 1 ? 'project' : 'projects'}',
          style: const TextStyle(
            fontSize: 11,
            color: AppColors.textSecondary,
            fontWeight: FontWeight.w600,
          ),
        ),
        const Spacer(),
        Text(
          _progressSort == 'high_to_low'
              ? 'Progress: High to Low'
              : 'Progress: Low to High',
          style: const TextStyle(
            fontSize: 10,
            color: AppColors.textSecondary,
          ),
        ),
      ],
    );
  }

  Widget _buildNoMatchingProjects() {
    final hasSearch = _projectSearchQuery.trim().isNotEmpty;
    final hasFilter = _statusFilter != 'all';

    if (activeProjects.isEmpty) {
      return _emptyState();
    }

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(
        vertical: 30,
        horizontal: 20,
      ),
      decoration: _cardDecoration(),
      child: Column(
        children: [
          const Icon(
            Icons.search_off_rounded,
            size: 38,
            color: AppColors.textMuted,
          ),
          const SizedBox(height: 12),
          const Text(
            'No matching projects',
            style: TextStyle(
              fontWeight: FontWeight.w700,
              color: AppColors.ink,
            ),
          ),
          const SizedBox(height: 5),
          Text(
            hasSearch || hasFilter
                ? 'Try another search or change your filters.'
                : 'No projects found.',
            textAlign: TextAlign.center,
            style: const TextStyle(
              fontSize: 12,
              color: AppColors.textSecondary,
            ),
          ),
          const SizedBox(height: 14),
          TextButton.icon(
            onPressed: _clearProjectFilters,
            icon: const Icon(Icons.refresh_rounded, size: 17),
            label: const Text('Clear search and filters'),
            style: TextButton.styleFrom(
              foregroundColor: AppColors.primary,
            ),
          ),
        ],
      ),
    );
  }

  // ---------------------------------------------------------------------------
  // MY PROJECTS PAGE
  // ---------------------------------------------------------------------------

  Widget _buildProjectsPage() {
    return RefreshIndicator(
      onRefresh: loadDashboard,
      color: AppColors.primary,
      child: ListView(
        key: const PageStorageKey('client-projects'),
        padding: _pagePadding,
        physics: const AlwaysScrollableScrollPhysics(),
        children: [
          const Text(
            'My Projects',
            style: TextStyle(
              fontSize: 27,
              fontWeight: FontWeight.w800,
              color: AppColors.ink,
            ),
          ),
          const SizedBox(height: 5),
          Text(
            '${activeProjects.length} active '
            '${activeProjects.length == 1 ? 'project' : 'projects'}',
            style: const TextStyle(
              fontSize: 13,
              color: AppColors.textSecondary,
            ),
          ),
          const SizedBox(height: 20),

          _buildProjectSearchAndFilter(),

          const SizedBox(height: 12),

          _buildProjectResultCount(),

          const SizedBox(height: 12),

          if (filteredActiveProjects.isEmpty)
            _buildNoMatchingProjects()
          else
            ...filteredActiveProjects.map(_projectCard),
        ],
      ),
    );
  }

  // ---------------------------------------------------------------------------
  // SHARED UI
  // ---------------------------------------------------------------------------

  BoxDecoration _cardDecoration() {
    return BoxDecoration(
      color: AppColors.surface,
      borderRadius: BorderRadius.circular(15),
      border: Border.all(color: AppColors.border),
    );
  }

  Widget _sectionHeader(String title) {
    return Text(
      title,
      style: const TextStyle(
        fontSize: 18,
        fontWeight: FontWeight.w800,
        color: AppColors.ink,
      ),
    );
  }

  Widget _emptyState() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(
        vertical: 30,
        horizontal: 20,
      ),
      decoration: _cardDecoration(),
      child: const Column(
        children: [
          Icon(
            Icons.folder_open_outlined,
            size: 38,
            color: AppColors.textMuted,
          ),
          SizedBox(height: 12),
          Text(
            'No active projects',
            style: TextStyle(
              fontWeight: FontWeight.w700,
              color: AppColors.ink,
            ),
          ),
          SizedBox(height: 5),
          Text(
            'Your active projects will appear here.',
            textAlign: TextAlign.center,
            style: TextStyle(
              fontSize: 12,
              color: AppColors.textSecondary,
            ),
          ),
        ],
      ),
    );
  }

  // ---------------------------------------------------------------------------
  // ERROR UI
  // ---------------------------------------------------------------------------

  Widget _buildError() {
    return Center(
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 32),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(
              Icons.cloud_off_outlined,
              color: AppColors.error,
              size: 48,
            ),
            const SizedBox(height: 16),
            const Text(
              'Couldn’t load your dashboard',
              textAlign: TextAlign.center,
              style: TextStyle(
                fontSize: 18,
                fontWeight: FontWeight.w700,
                color: AppColors.ink,
              ),
            ),
            const SizedBox(height: 8),
            Text(
              'Check your connection and try again.\n\n$errorMessage',
              textAlign: TextAlign.center,
              style: const TextStyle(
                fontSize: 12,
                height: 1.5,
                color: AppColors.textSecondary,
              ),
            ),
            const SizedBox(height: 18),
            FilledButton.icon(
              onPressed: loadDashboard,
              icon: const Icon(Icons.refresh_rounded),
              label: const Text('Try again'),
              style: FilledButton.styleFrom(
                backgroundColor: AppColors.primary,
              ),
            ),
          ],
        ),
      ),
    );
  }

  // ---------------------------------------------------------------------------
  // BUILD
  // ---------------------------------------------------------------------------

  @override
  Widget build(BuildContext context) {
    final showNav = !isLoading && errorMessage == null;

    final List<Widget> pages = [
      _buildHomePage(),
      _buildProjectsPage(),
      const MessagesScreen(),
      ClientProfileScreen(profile: profile),
    ];

    return Scaffold(
      backgroundColor: AppColors.background,
      extendBody: true,
      appBar: currentIndex >= 1 && currentIndex <= 3
          ? null
          : _buildAppBar(),
      body: isLoading
          ? const Center(
              child: CircularProgressIndicator(
                color: AppColors.primary,
                strokeWidth: 3,
              ),
            )
          : errorMessage != null
              ? _buildError()
              : IndexedStack(
                  index: currentIndex,
                  children: pages,
                ),
      bottomNavigationBar: showNav
          ? _FloatingNavBar(
              currentIndex: currentIndex,
              onChanged: (index) {
                HapticFeedback.selectionClick();
                setState(() => currentIndex = index);
              },
              items: const [
                _NavData(
                  'Home',
                  Icons.home_outlined,
                  Icons.home_rounded,
                ),
                _NavData(
                  'My Projects',
                  Icons.folder_outlined,
                  Icons.folder_rounded,
                ),
                _NavData(
                  'Messages',
                  Icons.chat_bubble_outline_rounded,
                  Icons.chat_bubble_rounded,
                ),
                _NavData(
                  'Profile',
                  Icons.person_outline_rounded,
                  Icons.person_rounded,
                ),
              ],
            )
          : null,
    );
  }
}

// -----------------------------------------------------------------------------
// BOTTOM NAVIGATION
// -----------------------------------------------------------------------------

class _NavData {
  final String label;
  final IconData icon;
  final IconData selectedIcon;

  const _NavData(
    this.label,
    this.icon,
    this.selectedIcon,
  );
}

class _FloatingNavBar extends StatelessWidget {
  final int currentIndex;
  final ValueChanged<int> onChanged;
  final List<_NavData> items;

  const _FloatingNavBar({
    required this.currentIndex,
    required this.onChanged,
    required this.items,
  });

  @override
  Widget build(BuildContext context) {
    return SafeArea(
      top: false,
      child: Padding(
        padding: const EdgeInsets.fromLTRB(16, 0, 16, 12),
        child: Container(
          height: 66,
          padding: const EdgeInsets.symmetric(horizontal: 8),
          decoration: BoxDecoration(
            color: AppColors.surface,
            borderRadius: BorderRadius.circular(18),
            border: Border.all(color: AppColors.border),
            boxShadow: [
              BoxShadow(
                color: Colors.black.withValues(alpha: 0.10),
                blurRadius: 22,
                offset: const Offset(0, 8),
              ),
            ],
          ),
          child: Row(
            mainAxisAlignment: MainAxisAlignment.spaceAround,
            children: [
              for (int i = 0; i < items.length; i++)
                _NavButton(
                  data: items[i],
                  selected: i == currentIndex,
                  onTap: () => onChanged(i),
                ),
            ],
          ),
        ),
      ),
    );
  }
}

class _NavButton extends StatelessWidget {
  final _NavData data;
  final bool selected;
  final VoidCallback onTap;

  const _NavButton({
    required this.data,
    required this.selected,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      behavior: HitTestBehavior.opaque,
      onTap: onTap,
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 220),
        curve: Curves.easeOutCubic,
        height: 44,
        padding: EdgeInsets.symmetric(
          horizontal: selected ? 13 : 12,
        ),
        decoration: BoxDecoration(
          color: selected ? AppColors.primary : Colors.transparent,
          borderRadius: BorderRadius.circular(13),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(
              selected ? data.selectedIcon : data.icon,
              size: 21,
              color: selected
                  ? Colors.white
                  : AppColors.textSecondary,
            ),
            if (selected) ...[
              const SizedBox(width: 6),
              Text(
                data.label,
                style: const TextStyle(
                  color: Colors.white,
                  fontSize: 12,
                  fontWeight: FontWeight.w700,
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }
}

// -----------------------------------------------------------------------------
// PROGRESS RING
// -----------------------------------------------------------------------------

class _ProgressRing extends StatelessWidget {
  final double value;
  final double size;
  final double stroke;
  final Widget child;

  const _ProgressRing({
    required this.value,
    required this.size,
    required this.stroke,
    required this.child,
  });

  @override
  Widget build(BuildContext context) {
    return TweenAnimationBuilder<double>(
      tween: Tween(
        begin: 0,
        end: value.clamp(0.0, 1.0),
      ),
      duration: const Duration(milliseconds: 850),
      curve: Curves.easeOutCubic,
      builder: (context, animated, _) {
        return SizedBox(
          width: size,
          height: size,
          child: CustomPaint(
            painter: _RingPainter(
              progress: animated,
              stroke: stroke,
            ),
            child: Center(child: child),
          ),
        );
      },
    );
  }
}

class _RingPainter extends CustomPainter {
  final double progress;
  final double stroke;

  _RingPainter({
    required this.progress,
    required this.stroke,
  });

  @override
  void paint(Canvas canvas, Size size) {
    final center = size.center(Offset.zero);
    final radius = (size.width - stroke) / 2;

    final rect = Rect.fromCircle(
      center: center,
      radius: radius,
    );

    final track = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = stroke
      ..color = Colors.white24;

    final arc = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = stroke
      ..strokeCap = StrokeCap.round
      ..color = Colors.white;

    canvas.drawCircle(center, radius, track);

    canvas.drawArc(
      rect,
      -math.pi / 2,
      2 * math.pi * progress,
      false,
      arc,
    );
  }

  @override
  bool shouldRepaint(covariant _RingPainter old) {
    return old.progress != progress || old.stroke != stroke;
  }
}
