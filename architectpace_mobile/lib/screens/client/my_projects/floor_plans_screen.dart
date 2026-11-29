
import 'package:flutter/material.dart';
import 'package:photo_view/photo_view.dart';
import 'package:syncfusion_flutter_pdfviewer/pdfviewer.dart';

import '../../../services/auth_service.dart';

class FloorPlansScreen extends StatefulWidget {
  final int projectId;
  final String projectName;

  const FloorPlansScreen({
    super.key,
    required this.projectId,
    required this.projectName,
  });

  @override
  State<FloorPlansScreen> createState() => _FloorPlansScreenState();
}

class _FloorPlansScreenState extends State<FloorPlansScreen> {
  final AuthService _authService = AuthService();

  List<Map<String, dynamic>> _floorPlans = [];

  bool _isLoading = true;
  String? _errorMessage;

  @override
  void initState() {
    super.initState();
    _loadFloorPlans();
  }

  Future<void> _loadFloorPlans() async {
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });

    try {
      final documents = await _authService.getProjectDocuments(
        widget.projectId,
        documentType: 'floor_plan',
      );

      if (!mounted) return;

      setState(() {
        _floorPlans = documents;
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

  String _getFileExtension(String url) {
    final uri = Uri.tryParse(url);
    if (uri == null || uri.pathSegments.isEmpty) return '';

    return uri.pathSegments.last.split('.').last.toLowerCase();
  }

  bool _isPdf(String url) {
    return _getFileExtension(url) == 'pdf';
  }

  bool _isImage(String url) {
    return ['jpg', 'jpeg', 'png', 'webp'].contains(
      _getFileExtension(url),
    );
  }

  String _formatDate(dynamic value) {
    if (value == null) return 'Date unavailable';

    final date = DateTime.tryParse(value.toString());
    if (date == null) return 'Date unavailable';

    final localDate = date.toLocal();

    return '${localDate.day.toString().padLeft(2, '0')}/'
        '${localDate.month.toString().padLeft(2, '0')}/'
        '${localDate.year}';
  }

  void _openFloorPlan(Map<String, dynamic> document) {
    final fileUrl = document['file']?.toString() ?? '';

    if (fileUrl.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('File is not available.')),
      );
      return;
    }

    if (!_isPdf(fileUrl) && !_isImage(fileUrl)) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('This file format is not supported for preview.'),
        ),
      );
      return;
    }

    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (_) => FloorPlanViewerScreen(
          title: document['title']?.toString() ?? 'Floor Plan',
          fileUrl: fileUrl,
          isPdf: _isPdf(fileUrl),
        ),
      ),
    );
  }

  Widget _buildHeader() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: const Color(0xFF172B4D),
        borderRadius: BorderRadius.circular(16),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Icon(
            Icons.architecture,
            color: Colors.white70,
            size: 30,
          ),
          const SizedBox(height: 14),
          const Text(
            'Floor Plans',
            style: TextStyle(
              color: Colors.white,
              fontSize: 21,
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 6),
          Text(
            widget.projectName,
            style: const TextStyle(
              color: Colors.white70,
              fontSize: 14,
            ),
          ),
          const SizedBox(height: 14),
          Text(
            '${_floorPlans.length} floor plan${_floorPlans.length == 1 ? '' : 's'} available',
            style: const TextStyle(
              color: Colors.white,
              fontSize: 13,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildFloorPlanCard(Map<String, dynamic> document) {
    final title = document['title']?.toString() ?? 'Untitled Floor Plan';
    final description = document['description']?.toString() ?? '';
    final fileUrl = document['file']?.toString() ?? '';
    final stageName = document['stage_name']?.toString() ?? '';
    final taskTitle = document['task_title']?.toString() ?? '';
    final date = _formatDate(document['created_at']);

    final isPdf = _isPdf(fileUrl);
    final isImage = _isImage(fileUrl);

    return Card(
      margin: const EdgeInsets.only(bottom: 14),
      elevation: 0,
      color: Colors.white,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
        side: const BorderSide(color: Color(0xFFE3E7ED)),
      ),
      child: InkWell(
        borderRadius: BorderRadius.circular(12),
        onTap: () => _openFloorPlan(document),
        child: Padding(
          padding: const EdgeInsets.all(15),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Container(
                width: 55,
                height: 60,
                decoration: BoxDecoration(
                  color: const Color(0xFFEAF0F8),
                  borderRadius: BorderRadius.circular(10),
                ),
                child: Icon(
                  isPdf
                      ? Icons.picture_as_pdf_outlined
                      : isImage
                          ? Icons.image_outlined
                          : Icons.insert_drive_file_outlined,
                  size: 28,
                  color: const Color(0xFF25446D),
                ),
              ),
              const SizedBox(width: 14),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      title,
                      style: const TextStyle(
                        fontSize: 15,
                        fontWeight: FontWeight.w600,
                        color: Color(0xFF243247),
                      ),
                    ),
                    if (description.isNotEmpty) ...[
                      const SizedBox(height: 5),
                      Text(
                        description,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(
                          fontSize: 12,
                          color: Color(0xFF687586),
                        ),
                      ),
                    ],
                    const SizedBox(height: 9),
                    if (stageName.isNotEmpty)
                      Text(
                        'Stage: $stageName',
                        style: const TextStyle(
                          fontSize: 12,
                          color: Color(0xFF596B82),
                        ),
                      ),
                    if (taskTitle.isNotEmpty)
                      Text(
                        'Task: $taskTitle',
                        style: const TextStyle(
                          fontSize: 12,
                          color: Color(0xFF596B82),
                        ),
                      ),
                    const SizedBox(height: 7),
                    Text(
                      '$date  •  ${isPdf ? 'PDF' : isImage ? 'Image' : 'File'}',
                      style: const TextStyle(
                        fontSize: 11,
                        color: Color(0xFF8993A1),
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 5),
              const Icon(
                Icons.open_in_new,
                color: Color(0xFF65758B),
                size: 19,
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildBody() {
    if (_isLoading) {
      return const Center(
        child: CircularProgressIndicator(),
      );
    }

    if (_errorMessage != null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(25),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(
                Icons.cloud_off_outlined,
                size: 48,
                color: Colors.grey,
              ),
              const SizedBox(height: 12),
              const Text(
                'Unable to load floor plans',
                style: TextStyle(
                  fontSize: 16,
                  fontWeight: FontWeight.w600,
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
                onPressed: _loadFloorPlans,
                icon: const Icon(Icons.refresh),
                label: const Text('Try Again'),
              ),
            ],
          ),
        ),
      );
    }

    if (_floorPlans.isEmpty) {
      return RefreshIndicator(
        onRefresh: _loadFloorPlans,
        child: ListView(
          physics: const AlwaysScrollableScrollPhysics(),
          children: const [
            SizedBox(height: 120),
            Icon(
              Icons.architecture_outlined,
              size: 55,
              color: Colors.grey,
            ),
            SizedBox(height: 15),
            Center(
              child: Text(
                'No floor plans available yet',
                style: TextStyle(
                  color: Colors.grey,
                  fontSize: 15,
                ),
              ),
            ),
          ],
        ),
      );
    }

    return RefreshIndicator(
      onRefresh: _loadFloorPlans,
      child: ListView(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.fromLTRB(16, 16, 16, 25),
        children: [
          _buildHeader(),
          const SizedBox(height: 22),
          const Text(
            'Available Floor Plans',
            style: TextStyle(
              fontSize: 17,
              fontWeight: FontWeight.bold,
              color: Color(0xFF243247),
            ),
          ),
          const SizedBox(height: 12),
          ..._floorPlans.map(_buildFloorPlanCard),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF5F7FA),
      appBar: AppBar(
        title: const Text('Floor Plans'),
        backgroundColor: const Color(0xFF172B4D),
        foregroundColor: Colors.white,
        elevation: 0,
      ),
      body: _isLoading
          ? _buildBody()
          : _buildBody(),
    );
  }
}

class FloorPlanViewerScreen extends StatelessWidget {
  final String title;
  final String fileUrl;
  final bool isPdf;

  const FloorPlanViewerScreen({
    super.key,
    required this.title,
    required this.fileUrl,
    required this.isPdf,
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
      ),
      body: isPdf
          ? SfPdfViewer.network(fileUrl)
          : PhotoView(
              imageProvider: NetworkImage(fileUrl),
              loadingBuilder: (context, event) {
                return const Center(
                  child: CircularProgressIndicator(),
                );
              },
              errorBuilder: (context, error, stackTrace) {
                return const Center(
                  child: Text(
                    'Unable to load image',
                    style: TextStyle(color: Colors.white),
                  ),
                );
              },
            ),
    );
  }
}
