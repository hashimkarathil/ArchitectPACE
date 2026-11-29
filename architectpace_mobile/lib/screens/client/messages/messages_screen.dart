
import 'package:flutter/material.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/theme/app_theme.dart';
import '../../../services/auth_service.dart';
import 'project_chat_screen.dart';

class MessagesScreen extends StatefulWidget {
  const MessagesScreen({super.key});

  @override
  State<MessagesScreen> createState() => _MessagesScreenState();
}

class _MessagesScreenState extends State<MessagesScreen> {
  final AuthService _authService = AuthService();
  final TextEditingController _searchController =
      TextEditingController();

  List<Map<String, dynamic>> _projects = [];

  bool _isLoading = true;
  String? _errorMessage;

  String _searchQuery = '';

  @override
  void initState() {
    super.initState();
    _loadProjects();
  }

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  // ---------------------------------------------------------------------------
  // LOAD ACTIVE PROJECTS
  // ---------------------------------------------------------------------------

  Future<void> _loadProjects() async {
    if (!mounted) return;

    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });

    try {
      final response = await _authService.getProjects();

      final projectData = response['results'] ??
          response['projects'] ??
          [];

      final List<Map<String, dynamic>> loadedProjects =
          projectData is List
              ? projectData
                  .whereType<Map>()
                  .map(
                    (project) =>
                        Map<String, dynamic>.from(project),
                  )
                  .where((project) {
                    final status = project['status']
                        ?.toString()
                        .toLowerCase()
                        .trim();

                    return status != 'completed';
                  })
                  .toList()
              : [];

      if (!mounted) return;

      setState(() {
        _projects = loadedProjects;
        _isLoading = false;
      });
    } catch (e) {
      if (!mounted) return;

      setState(() {
        _isLoading = false;
        _errorMessage = e
            .toString()
            .replaceFirst('Exception: ', '');
      });
    }
  }

  // ---------------------------------------------------------------------------
  // PROJECT SEARCH
  // ---------------------------------------------------------------------------

  List<Map<String, dynamic>> get _filteredProjects {
    final query = _searchQuery.trim().toLowerCase();

    if (query.isEmpty) {
      return _projects;
    }

    return _projects.where((project) {
      final name = _projectName(project).toLowerCase();
      final code = _projectCode(project).toLowerCase();
      final location =
          (project['location'] ?? '').toString().toLowerCase();

      return name.contains(query) ||
          code.contains(query) ||
          location.contains(query);
    }).toList();
  }

  void _clearSearch() {
    _searchController.clear();

    setState(() {
      _searchQuery = '';
    });
  }

  // ---------------------------------------------------------------------------
  // OPEN PROJECT CHAT
  // ---------------------------------------------------------------------------

  void _openProjectChat(Map<String, dynamic> project) {
    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (_) => ProjectChatScreen(
          project: project,
        ),
      ),
    );
  }

  // ---------------------------------------------------------------------------
  // PROJECT INFORMATION
  // ---------------------------------------------------------------------------

  String _projectName(Map<String, dynamic> project) {
    return project['name']?.toString() ??
        project['project_name']?.toString() ??
        'Untitled Project';
  }

  String _projectCode(Map<String, dynamic> project) {
    return project['project_code']?.toString() ?? '';
  }

  String _projectStatus(Map<String, dynamic> project) {
    return project['status']?.toString() ?? 'ongoing';
  }

  // ---------------------------------------------------------------------------
  // APP BAR
  // ---------------------------------------------------------------------------

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        automaticallyImplyLeading: false,
        title: const Text('Messages'),
        actions: [
          IconButton(
            onPressed: _loadProjects,
            tooltip: 'Refresh',
            icon: const Icon(Icons.refresh_rounded),
          ),
          const SizedBox(width: 6),
        ],
      ),
      body: _buildBody(),
    );
  }

  // ---------------------------------------------------------------------------
  // BODY
  // ---------------------------------------------------------------------------

  Widget _buildBody() {
    if (_isLoading) {
      return const Center(
        child: CircularProgressIndicator(),
      );
    }

    if (_errorMessage != null) {
      return _buildErrorState();
    }

    if (_projects.isEmpty) {
      return _buildEmptyState();
    }

    return RefreshIndicator(
      onRefresh: _loadProjects,
      child: ListView(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.all(18),
        children: [
          Text(
            'Project Conversations',
            style: Theme.of(context).textTheme.titleMedium,
          ),

          const SizedBox(height: 6),

          Text(
            'Select a project to communicate with your project team.',
            style: Theme.of(context).textTheme.bodySmall,
          ),

          const SizedBox(height: 18),

          _buildSearchBar(),

          const SizedBox(height: 14),

          _buildSearchResultCount(),

          const SizedBox(height: 12),

          if (_filteredProjects.isEmpty)
            _buildNoSearchResults()
          else
            ..._filteredProjects.map(_buildProjectCard),
        ],
      ),
    );
  }

  // ---------------------------------------------------------------------------
  // SEARCH BAR
  // ---------------------------------------------------------------------------

  Widget _buildSearchBar() {
    return Container(
      height: 48,
      decoration: BoxDecoration(
        color: Theme.of(context).colorScheme.surface,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(
          color: Theme.of(context).colorScheme.outlineVariant,
        ),
      ),
      child: TextField(
        controller: _searchController,
        onChanged: (value) {
          setState(() {
            _searchQuery = value;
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
            size: 21,
            color: AppColors.textSecondary,
          ),
          suffixIcon: _searchQuery.isNotEmpty
              ? IconButton(
                  onPressed: _clearSearch,
                  tooltip: 'Clear search',
                  icon: const Icon(
                    Icons.close_rounded,
                    size: 19,
                    color: AppColors.textSecondary,
                  ),
                )
              : null,
          border: InputBorder.none,
          contentPadding:
              const EdgeInsets.symmetric(vertical: 13),
        ),
      ),
    );
  }

  // ---------------------------------------------------------------------------
  // SEARCH RESULT COUNT
  // ---------------------------------------------------------------------------

  Widget _buildSearchResultCount() {
    final count = _filteredProjects.length;

    return Row(
      children: [
        Text(
          '$count ${count == 1 ? 'project' : 'projects'} found',
          style: const TextStyle(
            fontSize: 11,
            fontWeight: FontWeight.w600,
            color: AppColors.textSecondary,
          ),
        ),
      ],
    );
  }

  // ---------------------------------------------------------------------------
  // NO SEARCH RESULTS
  // ---------------------------------------------------------------------------

  Widget _buildNoSearchResults() {
    final theme = Theme.of(context);

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(
        vertical: 30,
        horizontal: 20,
      ),
      decoration: BoxDecoration(
        color: theme.colorScheme.surface,
        borderRadius: BorderRadius.circular(AppTheme.radiusMd),
        border: Border.all(
          color: theme.colorScheme.outlineVariant,
        ),
      ),
      child: Column(
        children: [
          Icon(
            Icons.search_off_rounded,
            size: 38,
            color: theme.colorScheme.onSurfaceVariant,
          ),
          const SizedBox(height: 12),
          Text(
            'No Projects Found',
            style: theme.textTheme.titleSmall,
          ),
          const SizedBox(height: 6),
          Text(
            'Try searching with another project name or code.',
            textAlign: TextAlign.center,
            style: theme.textTheme.bodySmall,
          ),
          const SizedBox(height: 12),
          TextButton.icon(
            onPressed: _clearSearch,
            icon: const Icon(Icons.refresh_rounded, size: 17),
            label: const Text('Clear Search'),
          ),
        ],
      ),
    );
  }

  // ---------------------------------------------------------------------------
  // PROJECT CARD
  // ---------------------------------------------------------------------------

  Widget _buildProjectCard(Map<String, dynamic> project) {
    final name = _projectName(project);
    final code = _projectCode(project);
    final status = _projectStatus(project);

    final theme = Theme.of(context);

    final statusColor = AppColors.forStatus(
      status.toLowerCase().trim(),
    );

    return Container(
      margin: const EdgeInsets.only(bottom: 13),
      decoration: BoxDecoration(
        color: theme.colorScheme.surface,
        border: Border.all(
          color: theme.colorScheme.outlineVariant,
        ),
        borderRadius: BorderRadius.circular(AppTheme.radiusMd),
      ),
      child: InkWell(
        borderRadius: BorderRadius.circular(AppTheme.radiusMd),
        onTap: () => _openProjectChat(project),
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Row(
            children: [
              Container(
                height: 49,
                width: 49,
                decoration: BoxDecoration(
                  color: theme.colorScheme.primaryContainer,
                  borderRadius: BorderRadius.circular(
                    AppTheme.radiusSm,
                  ),
                ),
                child: Icon(
                  Icons.apartment_rounded,
                  color: theme.colorScheme.primary,
                  size: 25,
                ),
              ),

              const SizedBox(width: 13),

              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      name,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: theme.textTheme.titleSmall,
                    ),

                    if (code.isNotEmpty) ...[
                      const SizedBox(height: 5),
                      Text(
                        code,
                        style: theme.textTheme.bodySmall,
                      ),
                    ],

                    const SizedBox(height: 8),

                    Row(
                      children: [
                        Text(
                          'Status: ',
                          style: theme.textTheme.bodySmall,
                        ),
                        Text(
                          status.replaceAll('_', ' '),
                          style: theme.textTheme.bodySmall?.copyWith(
                            color: statusColor,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),

              const SizedBox(width: 8),

              Container(
                height: 38,
                width: 38,
                decoration: BoxDecoration(
                  color: theme.colorScheme.primary,
                  borderRadius: BorderRadius.circular(
                    AppTheme.radiusSm - 1,
                  ),
                ),
                child: Icon(
                  Icons.chat_bubble_outline_rounded,
                  color: theme.colorScheme.onPrimary,
                  size: 19,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  // ---------------------------------------------------------------------------
  // EMPTY STATE
  // ---------------------------------------------------------------------------

  Widget _buildEmptyState() {
    final theme = Theme.of(context);

    return RefreshIndicator(
      onRefresh: _loadProjects,
      child: ListView(
        physics: const AlwaysScrollableScrollPhysics(),
        children: [
          SizedBox(
            height: MediaQuery.of(context).size.height * 0.65,
            child: Center(
              child: Padding(
                padding: const EdgeInsets.all(28),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Container(
                      height: 76,
                      width: 76,
                      decoration: BoxDecoration(
                        color: theme.colorScheme.primaryContainer,
                        borderRadius: BorderRadius.circular(
                          AppTheme.radiusLg,
                        ),
                      ),
                      child: Icon(
                        Icons.forum_outlined,
                        size: 35,
                        color: theme.colorScheme.primary,
                      ),
                    ),

                    const SizedBox(height: 17),

                    Text(
                      'No Projects Available',
                      style: theme.textTheme.titleMedium,
                    ),

                    const SizedBox(height: 8),

                    Text(
                      'Your project conversations will appear here.',
                      textAlign: TextAlign.center,
                      style: theme.textTheme.bodyMedium,
                    ),
                  ],
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }

  // ---------------------------------------------------------------------------
  // ERROR STATE
  // ---------------------------------------------------------------------------

  Widget _buildErrorState() {
    final theme = Theme.of(context);

    return Center(
      child: Padding(
        padding: const EdgeInsets.all(25),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(
              Icons.cloud_off_rounded,
              size: 42,
              color: theme.colorScheme.error,
            ),

            const SizedBox(height: 13),

            Text(
              'Unable to Load Projects',
              style: theme.textTheme.titleMedium,
            ),

            const SizedBox(height: 8),

            Text(
              _errorMessage ?? 'Something went wrong.',
              textAlign: TextAlign.center,
              style: theme.textTheme.bodySmall,
            ),

            const SizedBox(height: 17),

            ElevatedButton.icon(
              onPressed: _loadProjects,
              icon: const Icon(Icons.refresh_rounded),
              label: const Text('Try Again'),
            ),
          ],
        ),
      ),
    );
  }
}
