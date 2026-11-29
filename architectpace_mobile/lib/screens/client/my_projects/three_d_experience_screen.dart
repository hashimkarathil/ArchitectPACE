
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:model_viewer_plus/model_viewer_plus.dart';
import 'package:photo_view/photo_view.dart';
import 'package:syncfusion_flutter_pdfviewer/pdfviewer.dart';

import '../../../core/constants/api_constants.dart';
import '../../../services/auth_service.dart';
import '../../../services/token_storage.dart';

// ======================================================
// PROJECT VISUALIZATION WORKSPACE
// Floor Plans + 2D Drawings + 3D Models
// ======================================================

class ThreeDExperienceScreen extends StatefulWidget {
  final int projectId;
  final String projectName;

  const ThreeDExperienceScreen({
    super.key,
    required this.projectId,
    required this.projectName,
  });

  @override
  State<ThreeDExperienceScreen> createState() =>
      _ThreeDExperienceScreenState();
}

class _ThreeDExperienceScreenState
    extends State<ThreeDExperienceScreen> {
  final AuthService _authService = AuthService();
  final TextEditingController _searchController =
      TextEditingController();

  List<Map<String, dynamic>> _allItems = [];
  List<Map<String, dynamic>> _filteredItems = [];

  Map<String, dynamic>? _selectedItem;

  bool _isLoading = true;
  String? _errorMessage;

  String _searchQuery = '';
  String _selectedFilter = 'All';

  static const Color navy = Color(0xFF172B4D);
  static const Color background = Color(0xFFF5F7FA);
  static const Color border = Color(0xFFE3E7ED);
  static const Color textColor = Color(0xFF243247);

  static const List<String> filters = [
    'All',
    'Floor Plans',
    '2D Drawings',
    '3D Models',
  ];

  @override
  void initState() {
    super.initState();
    _loadWorkspace();
  }

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  // ======================================================
  // LOAD ALL PROJECT VISUAL FILES
  // ======================================================

  Future<void> _loadWorkspace() async {
    if (!mounted) return;

    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });

    try {
      final results = await Future.wait([
        _authService.getProjectMedia(widget.projectId),
        _authService.getProjectDocuments(
          widget.projectId,
          documentType: 'floor_plan',
        ),
        _authService.getProjectDocuments(
          widget.projectId,
          documentType: 'drawing',
        ),
      ]);

      final mediaResponse = results[0];
      final floorPlanResponse = results[1];
      final drawingResponse = results[2];

      final media = mediaResponse
          .map((item) => Map<String, dynamic>.from(item))
          .toList();

      final floorPlans = floorPlanResponse
          .map((item) => Map<String, dynamic>.from(item))
          .toList();

      final drawings = drawingResponse
          .map((item) => Map<String, dynamic>.from(item))
          .toList();

      final List<Map<String, dynamic>> combined = [];

      // 3D MODELS
      for (final item in media) {
        final type =
            item['media_type']?.toString().toLowerCase() ?? '';

        final extension = _fileExtension(
          item['file']?.toString() ?? '',
        );

        if (type == '3d_model' &&
            ['glb', 'gltf'].contains(extension)) {
          combined.add({
            ...item,
            '_kind': '3d',
          });
        }
      }

      // FLOOR PLANS
      for (final item in floorPlans) {
        final extension = _fileExtension(
          item['file']?.toString() ?? '',
        );

        if (_isSupported2DFile(extension)) {
          combined.add({
            ...item,
            '_kind': 'floor_plan',
          });
        }
      }

      // 2D DRAWINGS
      for (final item in drawings) {
        final extension = _fileExtension(
          item['file']?.toString() ?? '',
        );

        if (_isSupported2DFile(extension)) {
          combined.add({
            ...item,
            '_kind': 'drawing',
          });
        }
      }

      if (!mounted) return;

      setState(() {
        _allItems = combined;
        _isLoading = false;
      });

      _applyFilters();
    } catch (e) {
      if (!mounted) return;

      setState(() {
        _isLoading = false;
        _errorMessage =
            e.toString().replaceFirst('Exception: ', '');
      });
    }
  }

  // ======================================================
  // HELPERS
  // ======================================================

  String _fileExtension(String url) {
    final uri = Uri.tryParse(url);
    final path = (uri?.path ?? url).toLowerCase();

    final index = path.lastIndexOf('.');

    if (index == -1) return '';

    return path.substring(index + 1);
  }

  bool _isSupported2DFile(String extension) {
    return [
      'pdf',
      'jpg',
      'jpeg',
      'png',
      'webp',
    ].contains(extension);
  }

  String _fileUrl(Map<String, dynamic> item) {
    return item['file']?.toString() ?? '';
  }

  String _itemTitle(Map<String, dynamic> item) {
    return item['title']?.toString() ?? 'Untitled File';
  }

  String _itemDescription(Map<String, dynamic> item) {
    return item['description']?.toString() ?? '';
  }

  String _itemKind(Map<String, dynamic> item) {
    return item['_kind']?.toString() ?? '';
  }

  String _itemTypeLabel(Map<String, dynamic> item) {
    switch (_itemKind(item)) {
      case 'floor_plan':
        return 'FLOOR PLAN';
      case 'drawing':
        return '2D DRAWING';
      case '3d':
        return '3D MODEL';
      default:
        return 'PROJECT FILE';
    }
  }

  String _formatDate(dynamic value) {
    final date = DateTime.tryParse(value?.toString() ?? '');

    if (date == null) return 'Date unavailable';

    final localDate = date.toLocal();

    return '${localDate.day.toString().padLeft(2, '0')}/'
        '${localDate.month.toString().padLeft(2, '0')}/'
        '${localDate.year}';
  }

  String _getUploader(dynamic value) {
    if (value == null) return 'Uploader unavailable';

    if (value is Map) {
      return value['full_name']?.toString() ??
          value['name']?.toString() ??
          value['username']?.toString() ??
          value['email']?.toString() ??
          'Uploader unavailable';
    }

    return value.toString();
  }

  int _countByKind(String kind) {
    return _allItems
        .where((item) => _itemKind(item) == kind)
        .length;
  }

  // ======================================================
  // SEARCH AND FILTER
  // ======================================================

  void _applyFilters() {
    final query = _searchQuery.trim().toLowerCase();

    final results = _allItems.where((item) {
      final title = _itemTitle(item).toLowerCase();
      final description =
          _itemDescription(item).toLowerCase();

      final extension =
          _fileExtension(_fileUrl(item)).toLowerCase();

      final matchesSearch = query.isEmpty ||
          title.contains(query) ||
          description.contains(query) ||
          extension.contains(query);

      final kind = _itemKind(item);

      final matchesFilter = switch (_selectedFilter) {
        'Floor Plans' => kind == 'floor_plan',
        '2D Drawings' => kind == 'drawing',
        '3D Models' => kind == '3d',
        _ => true,
      };

      return matchesSearch && matchesFilter;
    }).toList();

    if (!mounted) return;

    setState(() {
      _filteredItems = results;

      final selectedId = _selectedItem?['id'];
      final selectedKind = _selectedItem?['_kind'];

      final stillAvailable = results.any(
        (item) =>
            item['id'] == selectedId &&
            item['_kind'] == selectedKind,
      );

      if (!stillAvailable) {
        _selectedItem =
            results.isNotEmpty ? results.first : null;
      }
    });
  }

  void _onSearchChanged(String value) {
    _searchQuery = value;
    _applyFilters();
  }

  void _onFilterChanged(String filter) {
    setState(() {
      _selectedFilter = filter;
    });

    _applyFilters();
  }

  void _selectItem(Map<String, dynamic> item) {
    setState(() {
      _selectedItem = item;
    });
  }

  // ======================================================
  // HEADER
  // ======================================================

  Widget _buildHeader() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: navy,
        borderRadius: BorderRadius.circular(14),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Icon(
            Icons.architecture_outlined,
            color: Colors.white70,
            size: 34,
          ),
          const SizedBox(height: 12),
          const Text(
            'Project Visualization',
            style: TextStyle(
              color: Colors.white,
              fontSize: 21,
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 5),
          Text(
            widget.projectName,
            style: const TextStyle(
              color: Colors.white70,
              fontSize: 13,
            ),
          ),
          const SizedBox(height: 20),
          Wrap(
            spacing: 25,
            runSpacing: 15,
            children: [
              _headerCount('Total Files', _allItems.length),
              _headerCount(
                'Floor Plans',
                _countByKind('floor_plan'),
              ),
              _headerCount(
                '2D Drawings',
                _countByKind('drawing'),
              ),
              _headerCount(
                '3D Models',
                _countByKind('3d'),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _headerCount(String label, int count) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          count.toString(),
          style: const TextStyle(
            color: Colors.white,
            fontSize: 20,
            fontWeight: FontWeight.bold,
          ),
        ),
        const SizedBox(height: 3),
        Text(
          label,
          style: const TextStyle(
            color: Colors.white70,
            fontSize: 11,
          ),
        ),
      ],
    );
  }

  // ======================================================
  // SEARCH
  // ======================================================

  Widget _buildSearchBar() {
    return TextField(
      controller: _searchController,
      onChanged: _onSearchChanged,
      decoration: InputDecoration(
        hintText: 'Search floor plans, drawings or models...',
        prefixIcon: const Icon(Icons.search),
        suffixIcon: _searchQuery.isNotEmpty
            ? IconButton(
                onPressed: () {
                  _searchController.clear();
                  _onSearchChanged('');
                },
                icon: const Icon(Icons.close),
              )
            : null,
        filled: true,
        fillColor: Colors.white,
        contentPadding: const EdgeInsets.symmetric(
          horizontal: 15,
          vertical: 14,
        ),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(10),
          borderSide: const BorderSide(color: border),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(10),
          borderSide: const BorderSide(color: border),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(10),
          borderSide: const BorderSide(
            color: navy,
            width: 1.5,
          ),
        ),
      ),
    );
  }

  // ======================================================
  // FILTERS
  // ======================================================

  Widget _buildFilters() {
    return SingleChildScrollView(
      scrollDirection: Axis.horizontal,
      child: Row(
        children: filters.map((filter) {
          final selected = _selectedFilter == filter;

          return Padding(
            padding: const EdgeInsets.only(right: 8),
            child: ChoiceChip(
              label: Text(filter),
              selected: selected,
              onSelected: (_) => _onFilterChanged(filter),
              selectedColor: navy,
              backgroundColor: Colors.white,
              labelStyle: TextStyle(
                color: selected ? Colors.white : textColor,
                fontSize: 12,
                fontWeight: FontWeight.w600,
              ),
              side: BorderSide(
                color: selected ? navy : border,
              ),
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(8),
              ),
            ),
          );
        }).toList(),
      ),
    );
  }

  // ======================================================
  // SELECTED FILE VIEWER
  // ======================================================

  Widget _buildMainViewer() {
    final item = _selectedItem;

    if (item == null) {
      return _emptyState('Select a project file to view.');
    }

    final url = _fileUrl(item);

    if (url.isEmpty) {
      return _emptyState('File URL is not available.');
    }

    final kind = _itemKind(item);
    final extension = _fileExtension(url);

    return Container(
      height: 440,
      decoration: BoxDecoration(
        color: Colors.white,
        border: Border.all(color: border),
        borderRadius: BorderRadius.circular(12),
      ),
      clipBehavior: Clip.antiAlias,
      child: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(14, 10, 8, 10),
            child: Row(
              children: [
                Icon(
                  _getKindIcon(kind),
                  color: navy,
                  size: 21,
                ),
                const SizedBox(width: 9),
                Expanded(
                  child: Text(
                    _itemTitle(item),
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
                      fontSize: 14,
                      fontWeight: FontWeight.bold,
                      color: textColor,
                    ),
                  ),
                ),
                if (kind == '3d')
                  IconButton(
                    tooltip: 'Open Fullscreen Viewer',
                    onPressed: () => _openFullscreen(item),
                    icon: const Icon(
                      Icons.fullscreen,
                      color: navy,
                      size: 27,
                    ),
                  ),
              ],
            ),
          ),
          const Divider(height: 1),
          Expanded(
            child: kind == '3d'
                ? _build3DViewer(url)
                : _AuthenticatedProjectFileViewer(
                    key: ValueKey(url),
                    fileUrl: url,
                    isPdf: extension == 'pdf',
                  ),
          ),
          Container(
            width: double.infinity,
            padding: const EdgeInsets.symmetric(
              horizontal: 12,
              vertical: 9,
            ),
            color: const Color(0xFFF5F7FA),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Icon(
                  kind == '3d'
                      ? Icons.touch_app_outlined
                      : Icons.zoom_in_outlined,
                  size: 14,
                  color: const Color(0xFF687586),
                ),
                const SizedBox(width: 7),
                Flexible(
                  child: Text(
                    kind == '3d'
                        ? 'Drag to rotate  •  Scroll / Pinch to zoom'
                        : 'Pinch or scroll to zoom',
                    textAlign: TextAlign.center,
                    style: const TextStyle(
                      fontSize: 11,
                      color: Color(0xFF687586),
                    ),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _build3DViewer(String url) {
    return ModelViewer(
      key: ValueKey(url),
      src: url,
      alt: 'ArchitectPACE 3D Model',
      backgroundColor: const Color(0xFFF5F7FA),
      ar: false,
      cameraControls: true,
      autoRotate: false,
      disableZoom: false,
      touchAction: TouchAction.panY,
      interactionPrompt: InteractionPrompt.auto,
      shadowIntensity: 1,
      exposure: 1,
      loading: Loading.eager,
      reveal: Reveal.auto,
      debugLogging: false,
    );
  }

  IconData _getKindIcon(String kind) {
    switch (kind) {
      case 'floor_plan':
        return Icons.grid_view_rounded;
      case 'drawing':
        return Icons.architecture_outlined;
      case '3d':
        return Icons.view_in_ar_outlined;
      default:
        return Icons.insert_drive_file_outlined;
    }
  }

  // ======================================================
  // FULLSCREEN 3D MODEL
  // ======================================================

  void _openFullscreen(Map<String, dynamic> item) {
    final url = _fileUrl(item);

    if (url.isEmpty) return;

    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (_) => ThreeDModelFullscreenScreen(
          title: _itemTitle(item),
          fileUrl: url,
        ),
      ),
    );
  }

  // ======================================================
  // SELECTED FILE DETAILS
  // ======================================================

  Widget _buildItemDetails() {
    final item = _selectedItem;

    if (item == null) return const SizedBox.shrink();

    final description = _itemDescription(item);
    final extension = _fileExtension(_fileUrl(item));
    final uploader = _getUploader(item['uploaded_by']);

    final date = _formatDate(
      item['created_at'] ?? item['uploaded_at'],
    );

    return Container(
      width: double.infinity,
      margin: const EdgeInsets.only(top: 14),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        border: Border.all(color: border),
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              _typeBadge(_itemTypeLabel(item)),
              _typeBadge(extension.toUpperCase()),
            ],
          ),
          const SizedBox(height: 12),
          Text(
            _itemTitle(item),
            style: const TextStyle(
              fontSize: 18,
              fontWeight: FontWeight.bold,
              color: textColor,
            ),
          ),
          const SizedBox(height: 10),
          Text(
            description.trim().isEmpty
                ? 'No description available for this file.'
                : description,
            style: const TextStyle(
              fontSize: 13,
              height: 1.6,
              color: Color(0xFF687586),
            ),
          ),
          const SizedBox(height: 16),
          const Divider(),
          const SizedBox(height: 10),
          Wrap(
            spacing: 22,
            runSpacing: 12,
            children: [
              _detailInfo(Icons.person_outline, uploader),
              _detailInfo(Icons.calendar_today_outlined, date),
            ],
          ),
        ],
      ),
    );
  }

  Widget _typeBadge(String label) {
    return Container(
      padding: const EdgeInsets.symmetric(
        horizontal: 10,
        vertical: 6,
      ),
      decoration: BoxDecoration(
        color: const Color(0xFFEAF0F8),
        borderRadius: BorderRadius.circular(6),
      ),
      child: Text(
        label,
        style: const TextStyle(
          fontSize: 10,
          fontWeight: FontWeight.w700,
          color: navy,
        ),
      ),
    );
  }

  Widget _detailInfo(IconData icon, String value) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(
          icon,
          size: 16,
          color: const Color(0xFF718096),
        ),
        const SizedBox(width: 7),
        Text(
          value,
          style: const TextStyle(
            fontSize: 11,
            color: Color(0xFF687586),
          ),
        ),
      ],
    );
  }

  // ======================================================
  // OTHER PROJECT FILES
  // ======================================================

  Widget _buildOtherItems() {
    if (_filteredItems.isEmpty) {
      return _emptyState(
        _allItems.isEmpty
            ? 'No floor plans, drawings or 3D models uploaded yet.'
            : 'No files found. Try another search or filter.',
      );
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            const Expanded(
              child: Text(
                'Project Files',
                style: TextStyle(
                  fontSize: 16,
                  fontWeight: FontWeight.bold,
                  color: textColor,
                ),
              ),
            ),
            Text(
              '${_filteredItems.length} files',
              style: const TextStyle(
                fontSize: 11,
                color: Colors.grey,
              ),
            ),
          ],
        ),
        const SizedBox(height: 12),
        SizedBox(
          height: 140,
          child: ListView.separated(
            scrollDirection: Axis.horizontal,
            itemCount: _filteredItems.length,
            separatorBuilder: (_, __) =>
                const SizedBox(width: 10),
            itemBuilder: (context, index) {
              final item = _filteredItems[index];

              final selected =
                  item['id'] == _selectedItem?['id'] &&
                  item['_kind'] == _selectedItem?['_kind'];

              final extension =
                  _fileExtension(_fileUrl(item)).toUpperCase();

              final kind = _itemKind(item);

              return InkWell(
                onTap: () => _selectItem(item),
                borderRadius: BorderRadius.circular(10),
                child: Container(
                  width: 165,
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: selected
                        ? const Color(0xFFEAF0F8)
                        : Colors.white,
                    border: Border.all(
                      color: selected ? navy : border,
                      width: selected ? 1.7 : 1,
                    ),
                    borderRadius: BorderRadius.circular(10),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Container(
                            width: 38,
                            height: 38,
                            decoration: BoxDecoration(
                              color: selected
                                  ? navy
                                  : const Color(0xFFEAF0F8),
                              borderRadius: BorderRadius.circular(8),
                            ),
                            child: Icon(
                              _getKindIcon(kind),
                              color: selected ? Colors.white : navy,
                              size: 22,
                            ),
                          ),
                          const Spacer(),
                          if (selected)
                            const Icon(
                              Icons.check_circle,
                              color: navy,
                              size: 18,
                            ),
                        ],
                      ),
                      const Spacer(),
                      Text(
                        _itemTitle(item),
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(
                          fontSize: 12,
                          fontWeight: FontWeight.w600,
                          color: textColor,
                        ),
                      ),
                      const SizedBox(height: 5),
                      Text(
                        '$extension  •  ${_itemTypeLabel(item)}',
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(
                          fontSize: 9,
                          color: Color(0xFF718096),
                        ),
                      ),
                    ],
                  ),
                ),
              );
            },
          ),
        ),
      ],
    );
  }

  // ======================================================
  // EMPTY STATE
  // ======================================================

  Widget _emptyState(String message) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(
        vertical: 35,
        horizontal: 20,
      ),
      decoration: BoxDecoration(
        color: Colors.white,
        border: Border.all(color: border),
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        children: [
          const Icon(
            Icons.folder_open_outlined,
            size: 42,
            color: Colors.grey,
          ),
          const SizedBox(height: 12),
          Text(
            message,
            textAlign: TextAlign.center,
            style: const TextStyle(
              fontSize: 13,
              color: Colors.grey,
            ),
          ),
        ],
      ),
    );
  }

  // ======================================================
  // MAIN CONTENT
  // ======================================================

  Widget _buildContent() {
    return ListView(
      physics: const AlwaysScrollableScrollPhysics(),
      padding: const EdgeInsets.all(16),
      children: [
        _buildHeader(),
        const SizedBox(height: 20),
        _buildSearchBar(),
        const SizedBox(height: 15),
        _buildFilters(),
        const SizedBox(height: 20),
        if (_selectedItem == null)
          _emptyState(
            _filteredItems.isEmpty
                ? 'No matching project files found.'
                : 'Select a project file to view.',
          )
        else
          _buildMainViewer(),
        if (_selectedItem != null) _buildItemDetails(),
        const SizedBox(height: 22),
        _buildOtherItems(),
        const SizedBox(height: 20),
      ],
    );
  }

  // ======================================================
  // MAIN BUILD
  // ======================================================

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: background,
      appBar: AppBar(
        title: const Text('3D Experience'),
        backgroundColor: navy,
        foregroundColor: Colors.white,
        elevation: 0,
        actions: [
          IconButton(
            tooltip: 'Refresh Project Files',
            onPressed: _loadWorkspace,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: _isLoading
          ? const Center(
              child: CircularProgressIndicator(),
            )
          : _errorMessage != null
              ? _buildErrorState()
              : RefreshIndicator(
                  onRefresh: _loadWorkspace,
                  child: _buildContent(),
                ),
    );
  }

  Widget _buildErrorState() {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(
              Icons.cloud_off_outlined,
              size: 45,
              color: Colors.grey,
            ),
            const SizedBox(height: 12),
            const Text(
              'Unable to load project files',
              style: TextStyle(
                fontSize: 16,
                fontWeight: FontWeight.w600,
              ),
            ),
            const SizedBox(height: 8),
            Text(
              _errorMessage ?? 'Something went wrong.',
              textAlign: TextAlign.center,
              style: const TextStyle(
                color: Colors.grey,
                fontSize: 12,
              ),
            ),
            const SizedBox(height: 15),
            ElevatedButton.icon(
              onPressed: _loadWorkspace,
              icon: const Icon(Icons.refresh),
              label: const Text('Try Again'),
            ),
          ],
        ),
      ),
    );
  }
}

// ======================================================
// AUTHENTICATED PROJECT FILE VIEWER
// Supports PDF and Images
// Uses Bearer Token + Token Refresh
// ======================================================

class _AuthenticatedProjectFileViewer extends StatefulWidget {
  final String fileUrl;
  final bool isPdf;

  const _AuthenticatedProjectFileViewer({
    super.key,
    required this.fileUrl,
    required this.isPdf,
  });

  @override
  State<_AuthenticatedProjectFileViewer> createState() =>
      _AuthenticatedProjectFileViewerState();
}

class _AuthenticatedProjectFileViewerState
    extends State<_AuthenticatedProjectFileViewer> {
  final AuthService _authService = AuthService();

  Uint8List? _fileBytes;
  bool _isLoading = true;
  String? _errorMessage;

  @override
  void initState() {
    super.initState();
    _loadFile();
  }

  // RESOLVE FILE URL
  Uri _resolveFileUri(String fileUrl) {
    final baseUri = Uri.parse(ApiConstants.baseUrl);

    final fileUri = Uri.tryParse(fileUrl);

    if (fileUri != null && fileUri.hasScheme) {
      return fileUri;
    }

    if (fileUrl.startsWith('/')) {
      return baseUri.replace(
        path: fileUrl,
        query: null,
        fragment: null,
      );
    }

    return baseUri.resolve(fileUrl);
  }

  // DOWNLOAD AUTHENTICATED FILE
  Future<Uint8List> _downloadFile() async {
    final uri = _resolveFileUri(widget.fileUrl);

    String? token = await TokenStorage.getAccessToken();

    if (token == null || token.isEmpty) {
      throw Exception('Authentication token is unavailable.');
    }

    var response = await http.get(
      uri,
      headers: {
        'Authorization': 'Bearer $token',
        'Accept': widget.isPdf
            ? 'application/pdf'
            : 'image/*',
      },
    );

    // REFRESH TOKEN IF EXPIRED
    if (response.statusCode == 401) {
      await _authService.refreshAccessToken();

      token = await TokenStorage.getAccessToken();

      if (token == null || token.isEmpty) {
        throw Exception('Unable to refresh authentication token.');
      }

      response = await http.get(
        uri,
        headers: {
          'Authorization': 'Bearer $token',
          'Accept': widget.isPdf
              ? 'application/pdf'
              : 'image/*',
        },
      );
    }

    if (response.statusCode != 200) {
      throw Exception(
        'File download failed. HTTP ${response.statusCode}',
      );
    }

    if (response.bodyBytes.isEmpty) {
      throw Exception('The downloaded file is empty.');
    }

    if (widget.isPdf) {
      final header = String.fromCharCodes(
        response.bodyBytes.take(1024).toList(),
      );

      if (!header.contains('%PDF-')) {
        throw Exception(
          'The server response is not a valid PDF file.',
        );
      }
    }

    return response.bodyBytes;
  }

  // LOAD FILE
  Future<void> _loadFile() async {
    if (!mounted) return;

    setState(() {
      _isLoading = true;
      _errorMessage = null;
      _fileBytes = null;
    });

    try {
      final bytes = await _downloadFile();

      if (!mounted) return;

      setState(() {
        _fileBytes = bytes;
        _isLoading = false;
      });
    } catch (e) {
      if (!mounted) return;

      setState(() {
        _errorMessage =
            e.toString().replaceFirst('Exception: ', '');
        _isLoading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_isLoading) {
      return const Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            CircularProgressIndicator(),
            SizedBox(height: 12),
            Text(
              'Loading project file...',
              style: TextStyle(
                color: Colors.grey,
                fontSize: 12,
              ),
            ),
          ],
        ),
      );
    }

    if (_errorMessage != null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(20),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(
                Icons.error_outline,
                size: 38,
                color: Colors.redAccent,
              ),
              const SizedBox(height: 10),
              const Text(
                'Unable to open file',
                style: TextStyle(
                  fontWeight: FontWeight.w600,
                  fontSize: 14,
                ),
              ),
              const SizedBox(height: 8),
              Text(
                _errorMessage!,
                textAlign: TextAlign.center,
                style: const TextStyle(
                  color: Colors.grey,
                  fontSize: 11,
                ),
              ),
              const SizedBox(height: 12),
              OutlinedButton.icon(
                onPressed: _loadFile,
                icon: const Icon(Icons.refresh),
                label: const Text('Retry'),
              ),
            ],
          ),
        ),
      );
    }

    final bytes = _fileBytes;

    if (bytes == null) {
      return const Center(
        child: Text('File is not available.'),
      );
    }

    if (widget.isPdf) {
      return SfPdfViewer.memory(
        bytes,
        canShowScrollHead: true,
        canShowScrollStatus: true,
      );
    }

    return PhotoView(
      imageProvider: MemoryImage(bytes),
      backgroundDecoration: const BoxDecoration(
        color: Color(0xFFF5F7FA),
      ),
      minScale: PhotoViewComputedScale.contained,
      maxScale: PhotoViewComputedScale.covered * 3,
      loadingBuilder: (context, event) {
        return const Center(
          child: CircularProgressIndicator(),
        );
      },
      errorBuilder: (context, error, stackTrace) {
        return const Center(
          child: Text('Unable to display this image.'),
        );
      },
    );
  }
}

// ======================================================
// FULLSCREEN 3D MODEL SCREEN
// ======================================================

class ThreeDModelFullscreenScreen extends StatelessWidget {
  final String title;
  final String fileUrl;

  const ThreeDModelFullscreenScreen({
    super.key,
    required this.title,
    required this.fileUrl,
  });

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFF101820),
      appBar: AppBar(
        title: Text(
          title,
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
        ),
        backgroundColor: const Color(0xFF172B4D),
        foregroundColor: Colors.white,
        actions: [
          IconButton(
            tooltip: 'Close Fullscreen Viewer',
            onPressed: () => Navigator.pop(context),
            icon: const Icon(Icons.fullscreen_exit),
          ),
        ],
      ),
      body: SizedBox.expand(
        child: ModelViewer(
          key: ValueKey('fullscreen-$fileUrl'),
          src: fileUrl,
          alt: 'ArchitectPACE 3D Model',
          backgroundColor: const Color(0xFF101820),
          ar: false,
          cameraControls: true,
          autoRotate: false,
          disableZoom: false,
          touchAction: TouchAction.panY,
          interactionPrompt: InteractionPrompt.auto,
          shadowIntensity: 1,
          exposure: 1,
          loading: Loading.eager,
          reveal: Reveal.auto,
          debugLogging: false,
        ),
      ),
    );
  }
}
