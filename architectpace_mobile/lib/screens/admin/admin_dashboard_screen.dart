
import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../../core/theme/app_colors.dart';
import '../../services/auth_service.dart';
import '../../widgets/logout_button.dart';

class AdminDashboardScreen extends StatefulWidget {
  const AdminDashboardScreen({super.key});

  @override
  State<AdminDashboardScreen> createState() =>
      _AdminDashboardScreenState();
}

class _AdminDashboardScreenState extends State<AdminDashboardScreen> {
  final AuthService authService = AuthService();
  final TextEditingController _searchController = TextEditingController();

  bool isLoading = true;
  String? errorMessage;

  List<Map<String, dynamic>> projects = [];
  List<dynamic> permissions = [];
  List<dynamic> roles = [];

  int currentIndex = 0;
  String _query = '';
  String _statusFilter = 'all';

  static const Color _ongoingColor = Color(0xFF4F7A5A);
  static const Color _holdColor = Color(0xFFB7791F);
  static const Color _doneColor = Color(0xFF5B7C99);
  static const Color _planningColor = Color(0xFF8A8F98);

  @override
  void initState() {
    super.initState();
    loadDashboard();
  }

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  // ---------------------------------------------------------------------------
  // DATA
  // ---------------------------------------------------------------------------

  Future<void> loadDashboard() async {
    if (!mounted) return;

    setState(() {
      isLoading = true;
      errorMessage = null;
    });

    try {
      final data = await authService.getRolesPermissions();
      final assignments = (data['project_assignments'] as List?) ?? [];

      final Map<String, Map<String, dynamic>> uniqueProjects = {};

      for (final assignment in assignments) {
        if (assignment is! Map) continue;
        if (assignment['is_active'] != true) continue;

        final project = assignment['project'];
        if (project is! Map) continue;

        final projectData = Map<String, dynamic>.from(project);
        final projectId = projectData['id'];

        if (projectId != null) {
          uniqueProjects[projectId.toString()] = projectData;
        }
      }

      if (!mounted) return;

      setState(() {
        projects = uniqueProjects.values.toList();
        permissions = data['permissions'] ?? [];
        roles = data['roles'] ?? [];
        currentIndex = 0;
        isLoading = false;
      });
    } catch (error) {
      if (!mounted) return;

      setState(() {
        errorMessage = error.toString();
        isLoading = false;
      });
    }
  }

  bool hasPermission(String permission) {
    return roles.contains('Admin') || permissions.contains(permission);
  }

  int get totalProjects => projects.length;

  int get ongoingProjects =>
      projects.where((p) => p['status'] == 'ongoing').length;

  int get onHoldProjects =>
      projects.where((p) => p['status'] == 'on_hold').length;

  int get completedProjects =>
      projects.where((p) => p['status'] == 'completed').length;

  int get planningProjects =>
      projects.where((p) => p['status'] == 'planning').length;

  List<Map<String, dynamic>> get activeProjects => projects.where((p) {
        final status = p['status'];
        return status == 'ongoing' ||
            status == 'on_hold' ||
            status == 'planning';
      }).toList();

  int get averageProgress {
    if (activeProjects.isEmpty) return 0;

    final total = activeProjects.fold<int>(
      0,
      (sum, project) =>
          sum + ((project['progress'] as num?)?.toInt() ?? 0),
    );

    return (total / activeProjects.length).round();
  }

  List<Map<String, dynamic>> get filteredProjects {
    final q = _query.trim().toLowerCase();

    return projects.where((p) {
      if (_statusFilter != 'all' && p['status'] != _statusFilter) {
        return false;
      }

      if (q.isEmpty) return true;

      final haystack =
          '${p['name'] ?? ''} ${p['project_code'] ?? ''} ${p['location'] ?? ''}'
              .toLowerCase();

      return haystack.contains(q);
    }).toList();
  }

  // ---------------------------------------------------------------------------
  // HELPERS
  // ---------------------------------------------------------------------------

  String get _greeting {
    final hour = DateTime.now().hour;
    if (hour < 12) return 'Good morning';
    if (hour < 17) return 'Good afternoon';
    return 'Good evening';
  }

  String get _todayLabel {
    const days = [
      'Monday',
      'Tuesday',
      'Wednesday',
      'Thursday',
      'Friday',
      'Saturday',
      'Sunday'
    ];

    const months = [
      'January',
      'February',
      'March',
      'April',
      'May',
      'June',
      'July',
      'August',
      'September',
      'October',
      'November',
      'December'
    ];

    final now = DateTime.now();

    return '${days[now.weekday - 1]}, ${now.day} ${months[now.month - 1]}';
  }

  Color _statusColor(String status) {
    switch (status) {
      case 'ongoing':
        return _ongoingColor;
      case 'on_hold':
        return _holdColor;
      case 'completed':
        return _doneColor;
      default:
        return _planningColor;
    }
  }

  String _statusLabel(String status) {
    switch (status) {
      case 'ongoing':
        return 'Ongoing';
      case 'on_hold':
        return 'On hold';
      case 'completed':
        return 'Completed';
      case 'planning':
        return 'Planning';
      default:
        return 'Unknown';
    }
  }

  String get _summaryLine {
    if (projects.isEmpty) return 'No projects are assigned to you yet.';

    final parts = <String>[];

    if (ongoingProjects > 0) {
      parts.add('$ongoingProjects in progress');
    }

    if (onHoldProjects > 0) {
      parts.add('$onHoldProjects on hold');
    }

    if (parts.isEmpty) return 'Everything is up to date.';

    return parts.join(' and ');
  }

  void _comingSoon(String title) {
    ScaffoldMessenger.of(context)
      ..hideCurrentSnackBar()
      ..showSnackBar(
        SnackBar(
          behavior: SnackBarBehavior.floating,
          content: Text('$title is coming soon.'),
        ),
      );
  }

  // ---------------------------------------------------------------------------
  // NAVIGATION
  // ---------------------------------------------------------------------------

  List<_NavItem> get navigationItems {
    final items = <_NavItem>[];

    if (hasPermission('view_project_overview') ||
        hasPermission('manage_project_overview')) {
      items.add(_NavItem(
        label: 'Home',
        icon: Icons.home_outlined,
        selectedIcon: Icons.home_rounded,
        page: _buildHomePage(),
      ));
    }

    if (hasPermission('view_projects') ||
        hasPermission('manage_projects')) {
      items.add(_NavItem(
        label: 'Projects',
        icon: Icons.folder_outlined,
        selectedIcon: Icons.folder_rounded,
        page: _buildProjectsPage(),
      ));
    }

    if (hasPermission('manage_tasks')) {
      items.add(_NavItem(
        label: 'Tasks',
        icon: Icons.task_alt_outlined,
        selectedIcon: Icons.task_alt_rounded,
        page: _buildTasksPage(),
      ));
    }

    final hasMoreModules = hasPermission('manage_stages') ||
        hasPermission('manage_documents') ||
        hasPermission('manage_media') ||
        hasPermission('view_communication') ||
        hasPermission('send_messages') ||
        hasPermission('manage_reports') ||
        hasPermission('manage_issues') ||
        hasPermission('manage_resources') ||
        hasPermission('manage_billing') ||
        hasPermission('view_financials') ||
        hasPermission('manage_assignments') ||
        hasPermission('manage_users');

    if (hasMoreModules) {
      items.add(_NavItem(
        label: 'More',
        icon: Icons.grid_view_outlined,
        selectedIcon: Icons.grid_view_rounded,
        page: _buildMorePage(),
      ));
    }

    return items;
  }

  @override
  Widget build(BuildContext context) {
    final navItems = navigationItems;

    final safeIndex = navItems.isEmpty
        ? 0
        : currentIndex.clamp(0, navItems.length - 1);

    return Scaffold(
      backgroundColor: AppColors.background,
      resizeToAvoidBottomInset: true,
      extendBody: false,

      appBar: AppBar(
        elevation: 0,
        scrolledUnderElevation: 0,
        shape: const RoundedRectangleBorder(
          borderRadius: BorderRadius.zero,
        ),
        titleSpacing: 16,
        title: Row(
          children: [
            const Icon(
              Icons.business,
              color: Color.fromARGB(255, 236, 236, 236),
              size: 25,
            ),
            const SizedBox(width: 9),
            const Text(
              'ArchitectPACE',
              style: TextStyle(
                fontSize: 16,
                fontWeight: FontWeight.w700,
                letterSpacing: 0.2,
                color: AppColors.textWhite,
              ),
            ),
          ],
        ),
        actions: [
          // Notifications
          IconButton(
            tooltip: 'Notifications',
            onPressed: () {
              // TODO: Open notifications screen
            },
            icon: const Icon(
              Icons.notifications_none_rounded,
              color: AppColors.textWhite,
              size: 23,
            ),
          ),

          // Admin Profile
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 5),
            child: CircleAvatar(
              radius: 16,
              backgroundColor: AppColors.textWhite.withValues(alpha: 0.18),
              child: const Icon(
                Icons.person_rounded,
                color: AppColors.textWhite,
                size: 19,
              ),
            ),
          ),

          // Logout
          const LogoutButton(),
          const SizedBox(width: 8),
        ],
      ),

      // BODY: CONTENT AREA GETS ITS OWN AVAILABLE HEIGHT.
      body: SafeArea(
        bottom: false,
        child: isLoading
            ? const Center(
                child: CircularProgressIndicator(
                  color: AppColors.olive,
                  strokeWidth: 3,
                ),
              )
            : errorMessage != null
                ? _buildErrorPage()
                : navItems.isEmpty
                    ? _buildEmptyState(
                        icon: Icons.lock_outline,
                        title: 'No modules available',
                        message:
                            'Your account doesn’t have access to any modules yet. Ask an administrator to update your permissions.',
                      )
                    : IndexedStack(
                        index: safeIndex,
                        children: navItems.map((i) => i.page).toList(),
                      ),
      ),

      // FIXED BOTTOM NAVIGATION.
      bottomNavigationBar:
          !isLoading && errorMessage == null && navItems.isNotEmpty
              ? SafeArea(
                  top: false,
                  child: Container(
                    decoration: const BoxDecoration(
                      color: AppColors.surface,
                      border: Border(
                        top: BorderSide(
                          color: AppColors.border,
                          width: 1,
                        ),
                      ),
                    ),
                    child: NavigationBar(
                      height: 66,
                      selectedIndex: safeIndex,
                      onDestinationSelected: (index) {
                        setState(() {
                          currentIndex = index;
                        });
                      },
                      backgroundColor: AppColors.surface,
                      surfaceTintColor: Colors.transparent,
                      indicatorColor:
                          AppColors.olive.withValues(alpha: 0.14),
                      elevation: 0,
                      labelBehavior:
                          NavigationDestinationLabelBehavior.alwaysShow,
                      destinations: navItems.map((item) {
                        return NavigationDestination(
                          icon: Icon(
                            item.icon,
                            color: AppColors.textSecondary,
                          ),
                          selectedIcon: Icon(
                            item.selectedIcon,
                            color: AppColors.olive,
                          ),
                          label: item.label,
                        );
                      }).toList(),
                    ),
                  ),
                )
              : null,
    );
  }

  // ---------------------------------------------------------------------------
  // STATES
  // ---------------------------------------------------------------------------

  Widget _buildErrorPage() {
    return _buildEmptyState(
      icon: Icons.cloud_off_outlined,
      iconColor: AppColors.error,
      title: 'Couldn’t load your dashboard',
      message:
          'Check your connection and try again. If it keeps happening, contact support.\n\n$errorMessage',
      actionLabel: 'Try again',
      onAction: loadDashboard,
    );
  }

  Widget _buildEmptyState({
    required IconData icon,
    required String title,
    required String message,
    Color? iconColor,
    String? actionLabel,
    VoidCallback? onAction,
  }) {
    final color = iconColor ?? AppColors.olive;

    return Center(
      child: SingleChildScrollView(
        padding: const EdgeInsets.symmetric(horizontal: 32, vertical: 20),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Container(
              width: 72,
              height: 72,
              decoration: BoxDecoration(
                color: color.withValues(alpha: 0.10),
                shape: BoxShape.circle,
              ),
              child: Icon(icon, size: 32, color: color),
            ),
            const SizedBox(height: 18),
            Text(
              title,
              textAlign: TextAlign.center,
              style: const TextStyle(
                fontSize: 18,
                fontWeight: FontWeight.w700,
                color: AppColors.ink,
              ),
            ),
            const SizedBox(height: 8),
            Text(
              message,
              textAlign: TextAlign.center,
              style: const TextStyle(
                fontSize: 13,
                height: 1.5,
                color: AppColors.textSecondary,
              ),
            ),
            if (actionLabel != null && onAction != null) ...[
              const SizedBox(height: 20),
              FilledButton(
                onPressed: onAction,
                style: FilledButton.styleFrom(
                  backgroundColor: AppColors.olive,
                ),
                child: Text(actionLabel),
              ),
            ],
          ],
        ),
      ),
    );
  }

  // ---------------------------------------------------------------------------
  // HOME
  // ---------------------------------------------------------------------------

  Widget _buildHomePage() {
    final recent = projects.take(4).toList();

    return RefreshIndicator(
      onRefresh: loadDashboard,
      color: AppColors.olive,
      child: ListView(
        key: const PageStorageKey('admin_home_scroll'),
        primary: false,
        physics: const AlwaysScrollableScrollPhysics(
          parent: ClampingScrollPhysics(),
        ),
        padding: const EdgeInsets.fromLTRB(20, 20, 20, 28),
        children: [
          Text(
            _todayLabel,
            style: const TextStyle(
              fontSize: 13,
              color: AppColors.textSecondary,
              fontWeight: FontWeight.w500,
            ),
          ),
          const SizedBox(height: 4),
          Text(
            _greeting,
            style: const TextStyle(
              fontSize: 28,
              height: 1.15,
              fontWeight: FontWeight.w800,
              letterSpacing: -0.4,
              color: AppColors.ink,
            ),
          ),
          const SizedBox(height: 6),
          Text(
            _summaryLine,
            style: const TextStyle(
              fontSize: 14,
              color: AppColors.textSecondary,
            ),
          ),
          const SizedBox(height: 22),

          _buildHeroCard(),

          const SizedBox(height: 28),
          _sectionHeader('Progress', trailing: '$totalProjects total'),
          const SizedBox(height: 12),
          _buildStatusBreakdown(),

          const SizedBox(height: 28),
          _sectionHeader(
            'Recent projects',
            trailing: projects.length > 4 ? 'See all' : null,
            onTrailingTap: projects.length > 4
                ? () {
                    final idx = navigationItems
                        .indexWhere((i) => i.label == 'Projects');
                    if (idx != -1) {
                      setState(() => currentIndex = idx);
                    }
                  }
                : null,
          ),
          const SizedBox(height: 12),
          if (recent.isEmpty)
            _inlineEmpty(
                'Projects you’re assigned to will show up here.')
          else
            ...recent.map(_projectCard),

          const SizedBox(height: 16),
          _sectionHeader('Your access'),
          const SizedBox(height: 12),
          _infoCard(
            Icons.badge_outlined,
            'Role',
            roles.isEmpty ? 'No role assigned' : roles.join(', '),
          ),
          const SizedBox(height: 10),
          _infoCard(
            Icons.verified_user_outlined,
            'Permissions',
            '${permissions.length} granted',
          ),
          const SizedBox(height: 24),
        ],
      ),
    );
  }

  Widget _buildHeroCard() {
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(20),
        gradient: LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [
            AppColors.olive,
            Color.lerp(AppColors.olive, Colors.black, 0.22)!,
          ],
        ),
        boxShadow: [
          BoxShadow(
            color: AppColors.olive.withValues(alpha: 0.28),
            blurRadius: 24,
            offset: const Offset(0, 10),
          ),
        ],
      ),
      child: Row(
        children: [
          _ProgressRing(
            value: averageProgress / 100,
            size: 96,
            stroke: 9,
            child: Text(
              '$averageProgress%',
              style: const TextStyle(
                color: Colors.white,
                fontSize: 22,
                fontWeight: FontWeight.w800,
              ),
            ),
          ),
          const SizedBox(width: 20),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Overall progress',
                  style: TextStyle(
                    color: Colors.white,
                    fontSize: 17,
                    fontWeight: FontWeight.w700,
                  ),
                ),
                const SizedBox(height: 6),
                Text(
                  activeProjects.isEmpty
                      ? 'No active projects right now.'
                      : 'Average across ${activeProjects.length} active '
                          '${activeProjects.length == 1 ? 'project' : 'projects'}.',
                  style: const TextStyle(
                    color: Colors.white70,
                    fontSize: 13,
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

  Widget _buildStatusBreakdown() {
    final entries = <_StatusEntry>[
      _StatusEntry('Ongoing', ongoingProjects, _ongoingColor,
          Icons.trending_up_rounded),
      _StatusEntry('Planning', planningProjects, _planningColor,
          Icons.edit_calendar_outlined),
      _StatusEntry('On hold', onHoldProjects, _holdColor,
          Icons.pause_circle_outline),
      _StatusEntry('Completed', completedProjects, _doneColor,
          Icons.check_circle_outline),
    ];

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: _cardDecoration(),
      child: Column(
        children: [
          ClipRRect(
            borderRadius: BorderRadius.circular(6),
            child: SizedBox(
              height: 8,
              child: totalProjects == 0
                  ? Container(color: AppColors.border)
                  : Row(
                      children: entries
                          .where((e) => e.count > 0)
                          .map((e) => Expanded(
                                flex: e.count,
                                child: Container(color: e.color),
                              ))
                          .toList(),
                    ),
            ),
          ),
          const SizedBox(height: 16),
          Wrap(
            runSpacing: 14,
            children: entries
                .map((e) => FractionallySizedBox(
                      widthFactor: 0.5,
                      child: Row(
                        children: [
                          Container(
                            width: 34,
                            height: 34,
                            decoration: BoxDecoration(
                              color: e.color.withValues(alpha: 0.12),
                              borderRadius: BorderRadius.circular(10),
                            ),
                            child: Icon(e.icon, size: 18, color: e.color),
                          ),
                          const SizedBox(width: 10),
                          Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                '${e.count}',
                                style: const TextStyle(
                                  fontSize: 18,
                                  fontWeight: FontWeight.w800,
                                  color: AppColors.ink,
                                  height: 1.1,
                                ),
                              ),
                              Text(
                                e.label,
                                style: const TextStyle(
                                  fontSize: 12,
                                  color: AppColors.textSecondary,
                                ),
                              ),
                            ],
                          ),
                        ],
                      ),
                    ))
                .toList(),
          ),
        ],
      ),
    );
  }

  // ---------------------------------------------------------------------------
  // PROJECTS
  // ---------------------------------------------------------------------------

  Widget _buildProjectsPage() {
    final list = filteredProjects;

    final filters = <MapEntry<String, String>>[
      const MapEntry('all', 'All'),
      const MapEntry('ongoing', 'Ongoing'),
      const MapEntry('planning', 'Planning'),
      const MapEntry('on_hold', 'On hold'),
      const MapEntry('completed', 'Completed'),
    ];

    return RefreshIndicator(
      onRefresh: loadDashboard,
      color: AppColors.olive,
      child: ListView(
        key: const PageStorageKey('admin_projects_scroll'),
        primary: false,
        physics: const AlwaysScrollableScrollPhysics(
          parent: ClampingScrollPhysics(),
        ),
        padding: const EdgeInsets.fromLTRB(20, 20, 20, 28),
        children: [
          const Text(
            'Projects',
            style: TextStyle(
              fontSize: 28,
              fontWeight: FontWeight.w800,
              letterSpacing: -0.4,
              color: AppColors.ink,
            ),
          ),
          const SizedBox(height: 4),
          Text(
            totalProjects == 1
                ? '1 project assigned to you'
                : '$totalProjects projects assigned to you',
            style: const TextStyle(color: AppColors.textSecondary),
          ),
          const SizedBox(height: 18),
          TextField(
            controller: _searchController,
            onChanged: (value) => setState(() => _query = value),
            textInputAction: TextInputAction.search,
            decoration: InputDecoration(
              hintText: 'Search by name, code or location',
              hintStyle: const TextStyle(
                  color: AppColors.textSecondary, fontSize: 14),
              prefixIcon: const Icon(Icons.search_rounded,
                  color: AppColors.textSecondary),
              suffixIcon: _query.isEmpty
                  ? null
                  : IconButton(
                      icon: const Icon(Icons.close_rounded, size: 18),
                      onPressed: () {
                        _searchController.clear();
                        setState(() => _query = '');
                      },
                    ),
              filled: true,
              fillColor: AppColors.surface,
              contentPadding: const EdgeInsets.symmetric(vertical: 14),
              enabledBorder: OutlineInputBorder(
                borderRadius: BorderRadius.circular(14),
                borderSide: const BorderSide(color: AppColors.border),
              ),
              focusedBorder: OutlineInputBorder(
                borderRadius: BorderRadius.circular(14),
                borderSide:
                    const BorderSide(color: AppColors.olive, width: 1.4),
              ),
            ),
          ),
          const SizedBox(height: 12),
          SizedBox(
            height: 38,
            child: ListView.separated(
              scrollDirection: Axis.horizontal,
              itemCount: filters.length,
              separatorBuilder: (_, __) => const SizedBox(width: 8),
              itemBuilder: (context, i) {
                final f = filters[i];
                final selected = _statusFilter == f.key;

                return ChoiceChip(
                  label: Text(f.value),
                  selected: selected,
                  onSelected: (_) =>
                      setState(() => _statusFilter = f.key),
                  showCheckmark: false,
                  backgroundColor: AppColors.surface,
                  selectedColor: AppColors.olive,
                  side: BorderSide(
                    color: selected ? AppColors.olive : AppColors.border,
                  ),
                  labelStyle: TextStyle(
                    fontSize: 13,
                    fontWeight: FontWeight.w600,
                    color: selected ? Colors.white : AppColors.ink,
                  ),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(20),
                  ),
                );
              },
            ),
          ),
          const SizedBox(height: 18),
          if (list.isEmpty)
            _inlineEmpty(
              projects.isEmpty
                  ? 'No projects yet. Once you’re assigned to one, it will appear here.'
                  : 'No projects match your search. Try a different word or clear the filter.',
            )
          else
            ...list.map(_projectCard),
        ],
      ),
    );
  }

  Widget _projectCard(Map<String, dynamic> project) {
    final progress =
        ((project['progress'] as num?)?.toInt() ?? 0).clamp(0, 100);

    final status = (project['status'] ?? 'unknown').toString();
    final color = _statusColor(status);
    final code = (project['project_code'] ?? '').toString();
    final location = (project['location'] ?? '').toString();

    return Container(
      width: double.infinity,
      margin: const EdgeInsets.only(bottom: 12),
      padding: const EdgeInsets.all(16),
      decoration: _cardDecoration(),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(
                child: Text(
                  (project['name'] ?? 'Unnamed project').toString(),
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(
                    fontSize: 16,
                    height: 1.25,
                    fontWeight: FontWeight.w700,
                    color: AppColors.ink,
                  ),
                ),
              ),
              const SizedBox(width: 10),
              _statusChip(status, color),
            ],
          ),
          const SizedBox(height: 8),
          Row(
            children: [
              if (code.isNotEmpty) ...[
                Text(
                  code,
                  style: const TextStyle(
                    fontSize: 12,
                    fontWeight: FontWeight.w600,
                    color: AppColors.textSecondary,
                  ),
                ),
                const SizedBox(width: 10),
              ],
              const Icon(Icons.place_outlined,
                  size: 14, color: AppColors.textSecondary),
              const SizedBox(width: 3),
              Expanded(
                child: Text(
                  location.isEmpty ? 'No location set' : location,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(
                    fontSize: 12,
                    color: AppColors.textSecondary,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 16),
          Row(
            children: [
              Expanded(
                child: ClipRRect(
                  borderRadius: BorderRadius.circular(8),
                  child: LinearProgressIndicator(
                    value: progress / 100,
                    minHeight: 7,
                    backgroundColor: AppColors.border,
                    color: color,
                  ),
                ),
              ),
              const SizedBox(width: 12),
              Text(
                '$progress%',
                style: const TextStyle(
                  fontSize: 13,
                  fontWeight: FontWeight.w700,
                  color: AppColors.ink,
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _statusChip(String status, Color color) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(20),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Container(
            width: 6,
            height: 6,
            decoration: BoxDecoration(
              color: color,
              shape: BoxShape.circle,
            ),
          ),
          const SizedBox(width: 6),
          Text(
            _statusLabel(status),
            style: TextStyle(
              fontSize: 11.5,
              fontWeight: FontWeight.w700,
              color: color,
            ),
          ),
        ],
      ),
    );
  }

  // ---------------------------------------------------------------------------
  // TASKS
  // ---------------------------------------------------------------------------

  Widget _buildTasksPage() {
    return ListView(
      key: const PageStorageKey('admin_tasks_scroll'),
      primary: false,
      physics: const AlwaysScrollableScrollPhysics(),
      padding: const EdgeInsets.fromLTRB(20, 20, 20, 28),
      children: [
        const Text(
          'Tasks',
          style: TextStyle(
            fontSize: 28,
            fontWeight: FontWeight.w800,
            letterSpacing: -0.4,
            color: AppColors.ink,
          ),
        ),
        const SizedBox(height: 40),
        _buildEmptyState(
          icon: Icons.task_alt_rounded,
          title: 'Tasks are on the way',
          message:
              'Soon you’ll see everything assigned to you here, across all your projects.',
        ),
      ],
    );
  }

  // ---------------------------------------------------------------------------
  // MORE
  // ---------------------------------------------------------------------------

  Widget _buildMorePage() {
    final groups = <_ModuleGroup>[
      _ModuleGroup('Project work', [
        _ModuleItem('Project stages', 'Phases and milestones',
            'manage_stages', Icons.account_tree_outlined),
        _ModuleItem('Drawings & documents', 'Plans, files and revisions',
            'manage_documents', Icons.description_outlined),
        _ModuleItem('Project media', 'Site photos and videos',
            'manage_media', Icons.photo_library_outlined),
        _ModuleItem('Issues', 'Track and resolve problems',
            'manage_issues', Icons.report_problem_outlined),
        _ModuleItem('Reports', 'Progress and site reports',
            'manage_reports', Icons.assessment_outlined),
      ]),
      _ModuleGroup('Communication', [
        _ModuleItem('Messages', 'Talk with your team and clients',
            'view_communication', Icons.chat_bubble_outline_rounded),
      ]),
      _ModuleGroup('Finance and resources', [
        _ModuleItem('Resources', 'Materials and equipment',
            'manage_resources', Icons.inventory_2_outlined),
        _ModuleItem('Billing', 'Invoices and payments',
            'manage_billing', Icons.account_balance_wallet_outlined),
        _ModuleItem('Financial reports', 'Budgets and spending',
            'view_financials', Icons.bar_chart_rounded),
      ]),
      _ModuleGroup('People', [
        _ModuleItem('Team & assignments', 'Who is working on what',
            'manage_assignments', Icons.groups_outlined),
        _ModuleItem('User management', 'Accounts, roles and access',
            'manage_users', Icons.manage_accounts_outlined),
      ]),
    ];

    final visibleGroups = groups
        .map((g) => _ModuleGroup(
              g.title,
              g.items.where((m) => hasPermission(m.permission)).toList(),
            ))
        .where((g) => g.items.isNotEmpty)
        .toList();

    return ListView(
      key: const PageStorageKey('admin_more_scroll'),
      primary: false,
      physics: const AlwaysScrollableScrollPhysics(),
      padding: const EdgeInsets.fromLTRB(20, 20, 20, 28),
      children: [
        const Text(
          'More',
          style: TextStyle(
            fontSize: 28,
            fontWeight: FontWeight.w800,
            letterSpacing: -0.4,
            color: AppColors.ink,
          ),
        ),
        const SizedBox(height: 4),
        const Text(
          'Everything else you can manage',
          style: TextStyle(color: AppColors.textSecondary),
        ),
        const SizedBox(height: 22),
        for (final group in visibleGroups) ...[
          Padding(
            padding: const EdgeInsets.only(left: 4, bottom: 10),
            child: Text(
              group.title,
              style: const TextStyle(
                fontSize: 14,
                fontWeight: FontWeight.w700,
                color: AppColors.textSecondary,
              ),
            ),
          ),
          Container(
            margin: const EdgeInsets.only(bottom: 22),
            decoration: _cardDecoration(),
            clipBehavior: Clip.antiAlias,
            child: Column(
              children: [
                for (int i = 0; i < group.items.length; i++) ...[
                  _moduleTile(group.items[i]),
                  if (i != group.items.length - 1)
                    const Divider(
                      height: 1,
                      indent: 68,
                      color: AppColors.border,
                    ),
                ],
              ],
            ),
          ),
        ],
      ],
    );
  }

  Widget _moduleTile(_ModuleItem module) {
    return InkWell(
      onTap: () => _comingSoon(module.title),
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
        child: Row(
          children: [
            Container(
              width: 38,
              height: 38,
              decoration: BoxDecoration(
                color: AppColors.olive.withValues(alpha: 0.10),
                borderRadius: BorderRadius.circular(11),
              ),
              child: Icon(module.icon, size: 20, color: AppColors.olive),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    module.title,
                    style: const TextStyle(
                      fontSize: 15,
                      fontWeight: FontWeight.w600,
                      color: AppColors.ink,
                    ),
                  ),
                  const SizedBox(height: 2),
                  Text(
                    module.subtitle,
                    style: const TextStyle(
                      fontSize: 12,
                      color: AppColors.textSecondary,
                    ),
                  ),
                ],
              ),
            ),
            const Icon(
              Icons.chevron_right_rounded,
              color: AppColors.textSecondary,
            ),
          ],
        ),
      ),
    );
  }

  // ---------------------------------------------------------------------------
  // SHARED PIECES
  // ---------------------------------------------------------------------------

  BoxDecoration _cardDecoration() => BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: AppColors.border),
      );

  Widget _sectionHeader(
    String title, {
    String? trailing,
    VoidCallback? onTrailingTap,
  }) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      crossAxisAlignment: CrossAxisAlignment.center,
      children: [
        Text(
          title,
          style: const TextStyle(
            fontSize: 18,
            fontWeight: FontWeight.w800,
            letterSpacing: -0.2,
            color: AppColors.ink,
          ),
        ),
        if (trailing != null)
          GestureDetector(
            onTap: onTrailingTap,
            child: Text(
              trailing,
              style: TextStyle(
                fontSize: 13,
                fontWeight: FontWeight.w600,
                color: onTrailingTap != null
                    ? AppColors.olive
                    : AppColors.textSecondary,
              ),
            ),
          ),
      ],
    );
  }

  Widget _inlineEmpty(String message) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 28),
      decoration: _cardDecoration(),
      child: Column(
        children: [
          const Icon(
            Icons.folder_open_outlined,
            size: 30,
            color: AppColors.textSecondary,
          ),
          const SizedBox(height: 10),
          Text(
            message,
            textAlign: TextAlign.center,
            style: const TextStyle(
              fontSize: 13,
              height: 1.5,
              color: AppColors.textSecondary,
            ),
          ),
        ],
      ),
    );
  }

  Widget _infoCard(IconData icon, String title, String value) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: _cardDecoration(),
      child: Row(
        children: [
          Container(
            width: 38,
            height: 38,
            decoration: BoxDecoration(
              color: AppColors.olive.withValues(alpha: 0.10),
              borderRadius: BorderRadius.circular(11),
            ),
            child: Icon(icon, color: AppColors.olive, size: 20),
          ),
          const SizedBox(width: 14),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  title,
                  style: const TextStyle(
                    fontSize: 14,
                    fontWeight: FontWeight.w600,
                    color: AppColors.ink,
                  ),
                ),
                const SizedBox(height: 2),
                Text(
                  value,
                  style: const TextStyle(
                    color: AppColors.textSecondary,
                    fontSize: 12.5,
                  ),
                ),
              ],
            ),
          ),
        ],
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
      tween: Tween(begin: 0, end: value.clamp(0.0, 1.0)),
      duration: const Duration(milliseconds: 900),
      curve: Curves.easeOutCubic,
      builder: (context, animated, _) {
        return SizedBox(
          width: size,
          height: size,
          child: CustomPaint(
            painter: _RingPainter(progress: animated, stroke: stroke),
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

  _RingPainter({required this.progress, required this.stroke});

  @override
  void paint(Canvas canvas, Size size) {
    final center = size.center(Offset.zero);
    final radius = (size.width - stroke) / 2;
    final rect = Rect.fromCircle(center: center, radius: radius);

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
    canvas.drawArc(rect, -math.pi / 2, 2 * math.pi * progress, false, arc);
  }

  @override
  bool shouldRepaint(covariant _RingPainter old) =>
      old.progress != progress || old.stroke != stroke;
}

// -----------------------------------------------------------------------------
// MODELS
// -----------------------------------------------------------------------------

class _NavItem {
  final String label;
  final IconData icon;
  final IconData selectedIcon;
  final Widget page;

  const _NavItem({
    required this.label,
    required this.icon,
    required this.selectedIcon,
    required this.page,
  });
}

class _StatusEntry {
  final String label;
  final int count;
  final Color color;
  final IconData icon;

  const _StatusEntry(this.label, this.count, this.color, this.icon);
}

class _ModuleGroup {
  final String title;
  final List<_ModuleItem> items;

  const _ModuleGroup(this.title, this.items);
}

class _ModuleItem {
  final String title;
  final String subtitle;
  final String permission;
  final IconData icon;

  const _ModuleItem(this.title, this.subtitle, this.permission, this.icon);
}
