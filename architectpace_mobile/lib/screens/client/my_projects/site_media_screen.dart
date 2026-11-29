
import 'package:chewie/chewie.dart';
import 'package:flutter/material.dart';
import 'package:photo_view/photo_view.dart';
import 'package:video_player/video_player.dart';

import '../../../services/auth_service.dart';

class SiteMediaScreen extends StatefulWidget {
  final int projectId;
  final String projectName;

  const SiteMediaScreen({
    super.key,
    required this.projectId,
    required this.projectName,
  });

  @override
  State<SiteMediaScreen> createState() => _SiteMediaScreenState();
}

class _SiteMediaScreenState extends State<SiteMediaScreen> {
  final AuthService _authService = AuthService();

  List<Map<String, dynamic>> _allMedia = [];
  List<Map<String, dynamic>> _filteredMedia = [];

  bool _isLoading = true;
  String? _errorMessage;

  String _selectedFilter = 'All';
  String _searchQuery = '';

  static const Color navy = Color(0xFF172B4D);
  static const Color background = Color(0xFFF5F7FA);
  static const Color border = Color(0xFFE3E7ED);
  static const Color textColor = Color(0xFF243247);

  @override
  void initState() {
    super.initState();
    _loadMedia();
  }

  // =====================================================
  // LOAD MEDIA
  // =====================================================

  Future<void> _loadMedia() async {
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });

    try {
      final media =
          await _authService.getProjectMedia(widget.projectId);

      if (!mounted) return;

      final siteMedia = media
          .map((item) => Map<String, dynamic>.from(item))
          .where((item) {
        final type =
            item['media_type']?.toString().toLowerCase() ?? '';

        return type == 'photo' || type == 'video';
      }).toList();

      setState(() {
        _allMedia = siteMedia;
        _isLoading = false;
      });

      _applyFilters();
    } catch (e) {
      if (!mounted) return;

      setState(() {
        _errorMessage = e.toString();
        _isLoading = false;
      });
    }
  }

  // =====================================================
  // SEARCH AND FILTER
  // =====================================================

  void _applyFilters() {
    final query = _searchQuery.trim().toLowerCase();

    final result = _allMedia.where((item) {
      final type =
          item['media_type']?.toString().toLowerCase() ?? '';

      final title =
          item['title']?.toString().toLowerCase() ?? '';

      final description =
          item['description']?.toString().toLowerCase() ?? '';

      final stage =
          item['stage_name']?.toString().toLowerCase() ?? '';

      final matchesSearch = query.isEmpty ||
          title.contains(query) ||
          description.contains(query) ||
          stage.contains(query);

      final matchesFilter = _selectedFilter == 'All' ||
          (_selectedFilter == 'Photos' && type == 'photo') ||
          (_selectedFilter == 'Videos' && type == 'video');

      return matchesSearch && matchesFilter;
    }).toList();

    if (!mounted) return;

    setState(() {
      _filteredMedia = result;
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

  // =====================================================
  // HELPERS
  // =====================================================

  String _fileUrl(Map<String, dynamic> item) {
    return item['file']?.toString() ?? '';
  }

  bool _isVideo(Map<String, dynamic> item) {
    return item['media_type']?.toString().toLowerCase() == 'video';
  }

  String _formatDate(dynamic value) {
    final date = DateTime.tryParse(value?.toString() ?? '');

    if (date == null) return 'Date unavailable';

    final localDate = date.toLocal();

    return '${localDate.day.toString().padLeft(2, '0')}/'
        '${localDate.month.toString().padLeft(2, '0')}/'
        '${localDate.year}';
  }

  

  void _openMedia(Map<String, dynamic> media) {
    final url = _fileUrl(media);

    if (url.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Media file is not available.'),
        ),
      );
      return;
    }

    final index = _allMedia.indexWhere(
      (item) => item['id'] == media['id'],
    );

    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (_) => SiteMediaDetailScreen(
          mediaList: _allMedia,
          initialIndex: index < 0 ? 0 : index,
        ),
      ),
    );
  }

  // =====================================================
  // HEADER
  // =====================================================

  Widget _buildHeader() {
    final photoCount = _allMedia
        .where((item) => !_isVideo(item))
        .length;

    final videoCount = _allMedia
        .where(_isVideo)
        .length;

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
            Icons.photo_library_outlined,
            color: Colors.white70,
            size: 32,
          ),
          const SizedBox(height: 12),
          const Text(
            'Site Media Gallery',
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
          const SizedBox(height: 18),
          Wrap(
            spacing: 28,
            runSpacing: 12,
            children: [
              _headerCount('Photos', photoCount),
              _headerCount('Videos', videoCount),
              _headerCount('Total Media', _allMedia.length),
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

  // =====================================================
  // SEARCH BAR
  // =====================================================

  Widget _buildSearchBar() {
    return TextField(
      onChanged: _onSearchChanged,
      decoration: InputDecoration(
        hintText: 'Search photos, videos, foundation...',
        prefixIcon: const Icon(Icons.search),
        suffixIcon: _searchQuery.isNotEmpty
            ? IconButton(
                onPressed: () {
                  setState(() {
                    _searchQuery = '';
                  });
                  _applyFilters();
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
          borderRadius: BorderRadius.circular(11),
          borderSide: const BorderSide(color: border),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(11),
          borderSide: const BorderSide(color: border),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(11),
          borderSide: const BorderSide(
            color: navy,
            width: 1.5,
          ),
        ),
      ),
    );
  }

  // =====================================================
  // FILTER CHIPS
  // =====================================================

  Widget _buildFilters() {
    final filters = ['All', 'Photos', 'Videos'];

    return SingleChildScrollView(
      scrollDirection: Axis.horizontal,
      child: Row(
        children: filters.map((filter) {
          final selected = _selectedFilter == filter;

          return Padding(
            padding: const EdgeInsets.only(right: 9),
            child: ChoiceChip(
              label: Text(filter),
              selected: selected,
              onSelected: (_) => _onFilterChanged(filter),
              selectedColor: navy,
              backgroundColor: Colors.white,
              labelStyle: TextStyle(
                color: selected ? Colors.white : textColor,
                fontWeight: FontWeight.w600,
                fontSize: 12,
              ),
              side: BorderSide(
                color: selected ? navy : border,
              ),
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(9),
              ),
            ),
          );
        }).toList(),
      ),
    );
  }

  // =====================================================
  // SECTION TITLE
  // =====================================================

  Widget _buildSectionTitle() {
    return Padding(
      padding: const EdgeInsets.only(top: 20, bottom: 12),
      child: Row(
        children: [
          const Expanded(
            child: Text(
              'Project Media',
              style: TextStyle(
                fontSize: 17,
                fontWeight: FontWeight.bold,
                color: textColor,
              ),
            ),
          ),
          Text(
            '${_filteredMedia.length} items',
            style: const TextStyle(
              fontSize: 12,
              color: Colors.grey,
            ),
          ),
        ],
      ),
    );
  }

  // =====================================================
  // MEDIA GRID CARD
  // =====================================================

  Widget _buildMediaCard(Map<String, dynamic> media) {
    final url = _fileUrl(media);
    final title = media['title']?.toString() ?? 'Untitled';
    final description =
        media['description']?.toString() ?? '';
    final isVideo = _isVideo(media);

    return InkWell(
      onTap: () => _openMedia(media),
      borderRadius: BorderRadius.circular(11),
      child: Container(
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(11),
          border: Border.all(color: border),
        ),
        clipBehavior: Clip.antiAlias,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(
              child: Stack(
                fit: StackFit.expand,
                children: [
                  if (!isVideo && url.isNotEmpty)
                    Image.network(
                      url,
                      fit: BoxFit.cover,
                      errorBuilder: (_, __, ___) =>
                          _buildBrokenImage(),
                    )
                  else
                    Container(
                      color: const Color(0xFFEAF0F8),
                      child: Icon(
                        isVideo
                            ? Icons.play_circle_outline
                            : Icons.broken_image_outlined,
                        size: 43,
                        color: navy,
                      ),
                    ),

                  if (isVideo)
                    Positioned(
                      right: 9,
                      top: 9,
                      child: Container(
                        padding: const EdgeInsets.all(6),
                        decoration: BoxDecoration(
                          color: Colors.black54,
                          borderRadius: BorderRadius.circular(7),
                        ),
                        child: const Icon(
                          Icons.videocam,
                          color: Colors.white,
                          size: 16,
                        ),
                      ),
                    ),

                  Positioned(
                    right: 9,
                    bottom: 9,
                    child: Container(
                      padding: const EdgeInsets.all(6),
                      decoration: BoxDecoration(
                        color: Colors.black54,
                        borderRadius: BorderRadius.circular(7),
                      ),
                      child: Icon(
                        isVideo ? Icons.play_arrow : Icons.zoom_in,
                        color: Colors.white,
                        size: 18,
                      ),
                    ),
                  ),
                ],
              ),
            ),

            Padding(
              padding: const EdgeInsets.all(10),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    title,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
                      fontSize: 13,
                      fontWeight: FontWeight.w600,
                      color: textColor,
                    ),
                  ),
                  if (description.trim().isNotEmpty) ...[
                    const SizedBox(height: 4),
                    Text(
                      description,
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(
                        fontSize: 10,
                        color: Color(0xFF718096),
                      ),
                    ),
                  ],
                  const SizedBox(height: 6),
                  Row(
                    children: [
                      Icon(
                        isVideo
                            ? Icons.videocam_outlined
                            : Icons.image_outlined,
                        size: 13,
                        color: Colors.grey,
                      ),
                      const SizedBox(width: 4),
                      Expanded(
                        child: Text(
                          _formatDate(media['created_at']),
                          style: const TextStyle(
                            fontSize: 10,
                            color: Colors.grey,
                          ),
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

  Widget _buildBrokenImage() {
    return Container(
      color: const Color(0xFFEAF0F8),
      child: const Center(
        child: Icon(
          Icons.broken_image_outlined,
          color: Colors.grey,
          size: 35,
        ),
      ),
    );
  }

  // =====================================================
  // EMPTY STATE
  // =====================================================

  Widget _buildEmptyState() {
    final message = _allMedia.isEmpty
        ? 'No site photos or videos available yet.'
        : 'No media found. Try another search or filter.';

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
            Icons.perm_media_outlined,
            size: 40,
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

  // =====================================================
  // MAIN CONTENT
  // =====================================================

  Widget _buildContent() {
    return LayoutBuilder(
      builder: (context, constraints) {
        final width = constraints.maxWidth;

        final columns = width >= 1000
            ? 4
            : width >= 650
                ? 3
                : 2;

        return ListView(
          physics: const AlwaysScrollableScrollPhysics(),
          padding: const EdgeInsets.all(16),
          children: [
            _buildHeader(),

            const SizedBox(height: 22),

            _buildSearchBar(),

            const SizedBox(height: 14),

            _buildFilters(),

            _buildSectionTitle(),

            if (_filteredMedia.isEmpty)
              _buildEmptyState()
            else
              GridView.builder(
                shrinkWrap: true,
                physics: const NeverScrollableScrollPhysics(),
                itemCount: _filteredMedia.length,
                gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(
                  crossAxisCount: columns,
                  crossAxisSpacing: 12,
                  mainAxisSpacing: 12,
                  mainAxisExtent: 235,
                ),
                itemBuilder: (context, index) {
                  return _buildMediaCard(_filteredMedia[index]);
                },
              ),
          ],
        );
      },
    );
  }

  // =====================================================
  // MAIN BUILD
  // =====================================================

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: background,
      appBar: AppBar(
        title: const Text('Site Media'),
        backgroundColor: navy,
        foregroundColor: Colors.white,
        elevation: 0,
        // actions: [
        //   IconButton(
        //     tooltip: 'Refresh',
        //     onPressed: _loadMedia,
        //     icon: const Icon(Icons.refresh),
        //   ),
        // ],
      ),
      body: _isLoading
          ? const Center(
              child: CircularProgressIndicator(),
            )
          : _errorMessage != null
              ? Center(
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
                          'Unable to load site media',
                          style: TextStyle(
                            fontWeight: FontWeight.w600,
                            fontSize: 16,
                          ),
                        ),
                        const SizedBox(height: 8),
                        Text(
                          _errorMessage!,
                          textAlign: TextAlign.center,
                          style: const TextStyle(
                            color: Colors.grey,
                            fontSize: 12,
                          ),
                        ),
                        const SizedBox(height: 15),
                        ElevatedButton.icon(
                          onPressed: _loadMedia,
                          icon: const Icon(Icons.refresh),
                          label: const Text('Try Again'),
                        ),
                      ],
                    ),
                  ),
                )
              : RefreshIndicator(
                  onRefresh: _loadMedia,
                  child: _buildContent(),
                ),
    );
  }
}

// =====================================================
// SITE MEDIA DETAIL SCREEN
// =====================================================

class SiteMediaDetailScreen extends StatefulWidget {
  final List<Map<String, dynamic>> mediaList;
  final int initialIndex;

  const SiteMediaDetailScreen({
    super.key,
    required this.mediaList,
    required this.initialIndex,
  });

  @override
  State<SiteMediaDetailScreen> createState() =>
      _SiteMediaDetailScreenState();
}

class _SiteMediaDetailScreenState
    extends State<SiteMediaDetailScreen> {
  late int _selectedIndex;

  @override
  void initState() {
    super.initState();

    _selectedIndex = widget.initialIndex.clamp(
      0,
      widget.mediaList.length - 1,
    );
  }

  Map<String, dynamic> get _selectedMedia {
    return widget.mediaList[_selectedIndex];
  }

  bool get _isVideo {
    return _selectedMedia['media_type']
            ?.toString()
            .toLowerCase() ==
        'video';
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

  void _selectMedia(int index) {
    setState(() {
      _selectedIndex = index;
    });
  }

  Widget _buildMainViewer() {
    final url = _selectedMedia['file']?.toString() ?? '';

    if (url.isEmpty) {
      return const SizedBox(
        height: 300,
        child: Center(
          child: Text('Media file is unavailable.'),
        ),
      );
    }

    if (_isVideo) {
      return SiteMediaVideoPlayer(
        key: ValueKey(_selectedMedia['id'] ?? url),
        fileUrl: url,
      );
    }

    return SizedBox(
      height: 360,
      child: PhotoView(
        imageProvider: NetworkImage(url),
        backgroundDecoration: const BoxDecoration(
          color: Color(0xFF101820),
        ),
        loadingBuilder: (_, event) => const Center(
          child: CircularProgressIndicator(),
        ),
        errorBuilder: (_, __, ___) => const Center(
          child: Icon(
            Icons.broken_image_outlined,
            size: 45,
            color: Colors.white,
          ),
        ),
      ),
    );
  }

  Widget _buildDetails() {
    final title =
        _selectedMedia['title']?.toString() ?? 'Untitled Media';

    final description =
        _selectedMedia['description']?.toString() ?? '';

    final stage =
        _selectedMedia['stage_name']?.toString() ?? '';

    final uploader = _getUploader(
      _selectedMedia['uploaded_by'],
    );

    final date = _formatDate(
      _selectedMedia['created_at'],
    );

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(16),
      color: Colors.white,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            title,
            style: const TextStyle(
              fontSize: 19,
              fontWeight: FontWeight.bold,
              color: Color(0xFF243247),
            ),
          ),

          if (description.trim().isNotEmpty) ...[
            const SizedBox(height: 10),
            Text(
              description,
              style: const TextStyle(
                fontSize: 13,
                height: 1.6,
                color: Color(0xFF687586),
              ),
            ),
          ],

          const SizedBox(height: 16),

          _detailInfo(
            Icons.category_outlined,
            stage.isEmpty ? 'Project Media' : stage,
          ),

          const SizedBox(height: 9),

          _detailInfo(
            Icons.person_outline,
            uploader,
          ),

          const SizedBox(height: 9),

          _detailInfo(
            Icons.calendar_today_outlined,
            date,
          ),

          const SizedBox(height: 9),

          _detailInfo(
            _isVideo
                ? Icons.videocam_outlined
                : Icons.image_outlined,
            _isVideo ? 'Video' : 'Photo',
          ),
        ],
      ),
    );
  }

  Widget _detailInfo(IconData icon, String text) {
    return Row(
      children: [
        Icon(
          icon,
          size: 17,
          color: const Color(0xFF718096),
        ),
        const SizedBox(width: 9),
        Expanded(
          child: Text(
            text,
            style: const TextStyle(
              fontSize: 12,
              color: Color(0xFF687586),
            ),
          ),
        ),
      ],
    );
  }

  // =====================================================
  // BOTTOM THUMBNAILS
  // =====================================================

  Widget _buildThumbnails() {
    return Container(
      color: Colors.white,
      padding: const EdgeInsets.fromLTRB(14, 16, 14, 20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Expanded(
                child: Text(
                  'More Site Media',
                  style: TextStyle(
                    fontSize: 15,
                    fontWeight: FontWeight.bold,
                    color: Color(0xFF243247),
                  ),
                ),
              ),
              Text(
                '${widget.mediaList.length} items',
                style: const TextStyle(
                  fontSize: 11,
                  color: Colors.grey,
                ),
              ),
            ],
          ),

          const SizedBox(height: 13),

          SizedBox(
            height: 100,
            child: ListView.separated(
              scrollDirection: Axis.horizontal,
              itemCount: widget.mediaList.length,
              separatorBuilder: (_, __) =>
                  const SizedBox(width: 10),
              itemBuilder: (context, index) {
                final item = widget.mediaList[index];

                final url =
                    item['file']?.toString() ?? '';

                final isVideo =
                    item['media_type']
                            ?.toString()
                            .toLowerCase() ==
                        'video';

                final selected = index == _selectedIndex;

                return GestureDetector(
                  onTap: () => _selectMedia(index),
                  child: Container(
                    width: 112,
                    decoration: BoxDecoration(
                      borderRadius: BorderRadius.circular(9),
                      border: Border.all(
                        color: selected
                            ? const Color(0xFF172B4D)
                            : const Color(0xFFE3E7ED),
                        width: selected ? 2.5 : 1,
                      ),
                    ),
                    clipBehavior: Clip.antiAlias,
                    child: Stack(
                      fit: StackFit.expand,
                      children: [
                        if (!isVideo && url.isNotEmpty)
                          Image.network(
                            url,
                            fit: BoxFit.cover,
                            errorBuilder: (_, __, ___) =>
                                const ColoredBox(
                              color: Color(0xFFEAF0F8),
                              child: Icon(
                                Icons.broken_image_outlined,
                              ),
                            ),
                          )
                        else
                          Container(
                            color: const Color(0xFFEAF0F8),
                            child: const Icon(
                              Icons.play_circle_outline,
                              color: Color(0xFF172B4D),
                              size: 35,
                            ),
                          ),

                        if (isVideo)
                          const Positioned(
                            right: 5,
                            top: 5,
                            child: Icon(
                              Icons.videocam,
                              color: Colors.white,
                              shadows: [
                                Shadow(
                                  blurRadius: 5,
                                  color: Colors.black,
                                ),
                              ],
                            ),
                          ),

                        if (selected)
                          Container(
                            color: Colors.black.withValues(alpha: 0.12),
                          ),
                      ],
                    ),
                  ),
                );
              },
            ),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final title =
        _selectedMedia['title']?.toString() ?? 'Site Media';

    return Scaffold(
      backgroundColor: const Color(0xFFF5F7FA),
      appBar: AppBar(
        title: Text(
          title,
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
        ),
        backgroundColor: const Color(0xFF172B4D),
        foregroundColor: Colors.white,
      ),
      body: ListView(
        children: [
          Container(
            color: const Color(0xFF101820),
            child: _buildMainViewer(),
          ),

          _buildDetails(),

          const SizedBox(height: 10),

          _buildThumbnails(),
        ],
      ),
    );
  }
}

// =====================================================
// VIDEO PLAYER
// =====================================================

class SiteMediaVideoPlayer extends StatefulWidget {
  final String fileUrl;

  const SiteMediaVideoPlayer({
    super.key,
    required this.fileUrl,
  });

  @override
  State<SiteMediaVideoPlayer> createState() =>
      _SiteMediaVideoPlayerState();
}

class _SiteMediaVideoPlayerState
    extends State<SiteMediaVideoPlayer> {
  VideoPlayerController? _videoController;
  ChewieController? _chewieController;

  bool _isLoading = true;
  String? _errorMessage;

  @override
  void initState() {
    super.initState();
    _initializeVideo();
  }

  Future<void> _initializeVideo() async {
    try {
      final controller = VideoPlayerController.networkUrl(
        Uri.parse(widget.fileUrl),
      );

      _videoController = controller;

      await controller.initialize();

      if (!mounted) {
        await controller.dispose();
        return;
      }

      final chewie = ChewieController(
        videoPlayerController: controller,
        autoPlay: false,
        looping: false,
        allowFullScreen: true,
        allowMuting: true,
        showControls: true,
        materialProgressColors: ChewieProgressColors(
          playedColor: const Color(0xFF25446D),
          handleColor: const Color(0xFF25446D),
          backgroundColor: Colors.grey.shade400,
          bufferedColor: Colors.grey.shade200,
        ),
      );

      setState(() {
        _chewieController = chewie;
        _isLoading = false;
      });
    } catch (e) {
      if (!mounted) return;

      setState(() {
        _errorMessage = e.toString();
        _isLoading = false;
      });
    }
  }

  @override
  void dispose() {
    _chewieController?.dispose();
    _videoController?.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (_isLoading) {
      return const SizedBox(
        height: 260,
        child: Center(
          child: CircularProgressIndicator(),
        ),
      );
    }

    if (_errorMessage != null) {
      return SizedBox(
        height: 260,
        child: Center(
          child: Padding(
            padding: const EdgeInsets.all(20),
            child: Text(
              'Unable to play video:\n$_errorMessage',
              textAlign: TextAlign.center,
              style: const TextStyle(
                color: Colors.white,
                fontSize: 12,
              ),
            ),
          ),
        ),
      );
    }

    if (_chewieController == null ||
        _videoController == null) {
      return const SizedBox(
        height: 260,
        child: Center(
          child: Text(
            'Video is unavailable.',
            style: TextStyle(color: Colors.white),
          ),
        ),
      );
    }

    final aspectRatio =
        _videoController!.value.aspectRatio > 0
            ? _videoController!.value.aspectRatio
            : 16 / 9;

    return Center(
      child: AspectRatio(
        aspectRatio: aspectRatio,
        child: Chewie(
          controller: _chewieController!,
        ),
      ),
    );
  }
}
