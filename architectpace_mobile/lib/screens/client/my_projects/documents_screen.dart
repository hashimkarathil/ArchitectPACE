
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:syncfusion_flutter_pdfviewer/pdfviewer.dart';

import '../../../core/constants/api_constants.dart';
import '../../../services/auth_service.dart';
import '../../../services/token_storage.dart';

class DocumentsScreen extends StatefulWidget {
  final int projectId;
  final String projectName;

  const DocumentsScreen({
    super.key,
    required this.projectId,
    required this.projectName,
  });

  @override
  State<DocumentsScreen> createState() => _DocumentsScreenState();
}

class _DocumentsScreenState extends State<DocumentsScreen> {
  final AuthService _authService = AuthService();
  final TextEditingController _searchController =
      TextEditingController();

  List<Map<String, dynamic>> _documents = [];

  bool _isLoading = true;
  String? _errorMessage;
  String _searchQuery = '';
  String _selectedType = 'all';

  static const Color navy = Color(0xFF172B4D);
  static const Color background = Color(0xFFF5F7FA);
  static const Color borderColor = Color(0xFFE3E7ED);

  final List<Map<String, String>> _documentTypes = [
    {'value': 'all', 'label': 'All'},
    {'value': 'drawing', 'label': 'Drawing'},
    {'value': 'floor_plan', 'label': 'Floor Plan'},
    {'value': 'elevation', 'label': 'Elevation'},
    {'value': 'boq', 'label': 'BOQ'},
    {'value': 'contract', 'label': 'Contract'},
    {'value': 'approval', 'label': 'Approval'},
    {'value': 'report', 'label': 'Report'},
    {'value': 'invoice', 'label': 'Invoice'},
    {'value': 'other', 'label': 'Other'},
  ];

  @override
  void initState() {
    super.initState();
    _loadDocuments();
  }

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  Future<void> _loadDocuments() async {
    if (!mounted) return;

    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });

    try {
      final documents = await _authService.getProjectDocuments(
        widget.projectId,
      );

      if (!mounted) return;

      setState(() {
        _documents = documents;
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

  List<Map<String, dynamic>> get _filteredDocuments {
    final query = _searchQuery.trim().toLowerCase();

    return _documents.where((document) {
      final title =
          document['title']?.toString().toLowerCase() ?? '';

      final description =
          document['description']?.toString().toLowerCase() ?? '';

      final type =
          document['document_type']?.toString().toLowerCase() ?? '';

      final stage =
          document['stage_name']?.toString().toLowerCase() ?? '';

      final task =
          document['task_title']?.toString().toLowerCase() ?? '';

      final uploadedBy =
          document['uploaded_by']?.toString().toLowerCase() ?? '';

      final matchesSearch = query.isEmpty ||
          title.contains(query) ||
          description.contains(query) ||
          type.contains(query) ||
          stage.contains(query) ||
          task.contains(query) ||
          uploadedBy.contains(query);

      final matchesType =
          _selectedType == 'all' || type == _selectedType;

      return matchesSearch && matchesType;
    }).toList();
  }

  String _formatType(String? type) {
    if (type == null || type.isEmpty) return 'Other';

    return type
        .split('_')
        .map((word) => word.isEmpty
            ? word
            : '${word[0].toUpperCase()}${word.substring(1)}')
        .join(' ');
  }

  String _formatDate(dynamic value) {
    final date = DateTime.tryParse(value?.toString() ?? '');

    if (date == null) return 'Date unavailable';

    final localDate = date.toLocal();

    return '${localDate.day.toString().padLeft(2, '0')}/'
        '${localDate.month.toString().padLeft(2, '0')}/'
        '${localDate.year}';
  }

  String _getFileUrl(Map<String, dynamic> document) {
    return document['file']?.toString() ?? '';
  }

  bool _isPdf(Map<String, dynamic> document) {
    final fileUrl = _getFileUrl(document);

    if (fileUrl.isEmpty) return false;

    final uri = Uri.tryParse(fileUrl);

    return uri?.path.toLowerCase().endsWith('.pdf') ??
        fileUrl.toLowerCase().endsWith('.pdf');
  }

  void _clearSearch() {
    _searchController.clear();

    setState(() {
      _searchQuery = '';
    });
  }

  void _openDocument(Map<String, dynamic> document) {
    final fileUrl = _getFileUrl(document);

    if (fileUrl.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('PDF file is not available.'),
        ),
      );
      return;
    }

    if (!_isPdf(document)) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('This document is not a PDF file.'),
        ),
      );
      return;
    }

    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (_) => DocumentViewerScreen(
          title: document['title']?.toString() ?? 'Document',
          fileUrl: fileUrl,
        ),
      ),
    );
  }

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
            Icons.folder_open_outlined,
            color: Colors.white70,
            size: 30,
          ),
          const SizedBox(height: 14),
          const Text(
            'Project Documents',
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
            '${_documents.length} documents available',
            style: const TextStyle(
              color: Colors.white,
              fontSize: 13,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildSearchBar() {
    return Container(
      height: 50,
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: borderColor),
      ),
      child: TextField(
        controller: _searchController,
        onChanged: (value) {
          setState(() {
            _searchQuery = value;
          });
        },
        decoration: InputDecoration(
          hintText: 'Search documents...',
          prefixIcon: const Icon(
            Icons.search,
            color: navy,
          ),
          suffixIcon: _searchQuery.isNotEmpty
              ? IconButton(
                  onPressed: _clearSearch,
                  icon: const Icon(Icons.close),
                )
              : null,
          border: InputBorder.none,
          contentPadding: const EdgeInsets.symmetric(
            vertical: 14,
          ),
        ),
      ),
    );
  }

  Widget _buildTypeFilters() {
    return SizedBox(
      height: 38,
      child: ListView.separated(
        scrollDirection: Axis.horizontal,
        itemCount: _documentTypes.length,
        separatorBuilder: (_, __) =>
            const SizedBox(width: 8),
        itemBuilder: (context, index) {
          final item = _documentTypes[index];
          final value = item['value']!;
          final label = item['label']!;
          final selected = _selectedType == value;

          return ChoiceChip(
            label: Text(label),
            selected: selected,
            onSelected: (_) {
              setState(() {
                _selectedType = value;
              });
            },
            selectedColor: navy,
            backgroundColor: Colors.white,
            labelStyle: TextStyle(
              color: selected ? Colors.white : navy,
              fontSize: 12,
              fontWeight: FontWeight.w600,
            ),
            side: BorderSide(
              color: selected ? navy : borderColor,
            ),
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(8),
            ),
            showCheckmark: false,
          );
        },
      ),
    );
  }

  Widget _buildTag(
    String text,
    Color backgroundColor,
    Color textColor,
  ) {
    return Container(
      padding: const EdgeInsets.symmetric(
        horizontal: 8,
        vertical: 4,
      ),
      decoration: BoxDecoration(
        color: backgroundColor,
        borderRadius: BorderRadius.circular(5),
      ),
      child: Text(
        text,
        style: TextStyle(
          fontSize: 10,
          fontWeight: FontWeight.w600,
          color: textColor,
        ),
      ),
    );
  }

  Widget _buildInfoRow(IconData icon, String text) {
    return Row(
      children: [
        Icon(
          icon,
          size: 13,
          color: const Color(0xFF8993A1),
        ),
        const SizedBox(width: 5),
        Expanded(
          child: Text(
            text,
            style: const TextStyle(
              fontSize: 11,
              color: Color(0xFF687586),
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildDocumentCard(Map<String, dynamic> document) {
    final title =
        document['title']?.toString() ?? 'Untitled Document';

    final description =
        document['description']?.toString() ?? '';

    final documentType = _formatType(
      document['document_type']?.toString(),
    );

    final stageName =
        document['stage_name']?.toString() ?? '';

    final taskTitle =
        document['task_title']?.toString() ?? '';

    final uploadedBy =
        document['uploaded_by']?.toString() ?? '';

    final date = _formatDate(document['created_at']);

    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      elevation: 0,
      color: Colors.white,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(11),
        side: const BorderSide(color: borderColor),
      ),
      child: InkWell(
        onTap: () => _openDocument(document),
        borderRadius: BorderRadius.circular(11),
        child: Padding(
          padding: const EdgeInsets.all(15),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Container(
                width: 52,
                height: 58,
                decoration: BoxDecoration(
                  color: const Color(0xFFFFEEEE),
                  borderRadius: BorderRadius.circular(9),
                ),
                child: const Icon(
                  Icons.picture_as_pdf_outlined,
                  size: 28,
                  color: Color(0xFFCB3939),
                ),
              ),
              const SizedBox(width: 13),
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
                    const SizedBox(height: 7),
                    Wrap(
                      spacing: 7,
                      runSpacing: 5,
                      children: [
                        _buildTag(
                          documentType,
                          const Color(0xFFEAF0F8),
                          navy,
                        ),
                        _buildTag(
                          'PDF',
                          const Color(0xFFFFEEEE),
                          const Color(0xFFCB3939),
                        ),
                      ],
                    ),
                    if (description.isNotEmpty) ...[
                      const SizedBox(height: 8),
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
                    if (stageName.isNotEmpty) ...[
                      const SizedBox(height: 7),
                      _buildInfoRow(
                        Icons.account_tree_outlined,
                        'Stage: $stageName',
                      ),
                    ],
                    if (taskTitle.isNotEmpty) ...[
                      const SizedBox(height: 5),
                      _buildInfoRow(
                        Icons.task_alt_outlined,
                        'Task: $taskTitle',
                      ),
                    ],
                    if (uploadedBy.isNotEmpty) ...[
                      const SizedBox(height: 5),
                      _buildInfoRow(
                        Icons.person_outline,
                        'Uploaded by: $uploadedBy',
                      ),
                    ],
                    const SizedBox(height: 7),
                    _buildInfoRow(
                      Icons.calendar_today_outlined,
                      date,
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

  Widget _buildEmptyState({
    String title = 'No documents available',
    String subtitle = 'Project documents will appear here.',
    IconData icon = Icons.folder_open_outlined,
  }) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(25),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(
              icon,
              size: 55,
              color: Colors.grey.shade400,
            ),
            const SizedBox(height: 15),
            Text(
              title,
              textAlign: TextAlign.center,
              style: const TextStyle(
                color: Color(0xFF243247),
                fontSize: 16,
                fontWeight: FontWeight.w600,
              ),
            ),
            const SizedBox(height: 7),
            Text(
              subtitle,
              textAlign: TextAlign.center,
              style: const TextStyle(
                color: Colors.grey,
                fontSize: 13,
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildErrorState() {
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
              'Unable to load documents',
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
              onPressed: _loadDocuments,
              icon: const Icon(Icons.refresh),
              label: const Text('Try Again'),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildBody() {
    if (_isLoading) {
      return const Center(
        child: CircularProgressIndicator(color: navy),
      );
    }

    if (_errorMessage != null) {
      return _buildErrorState();
    }

    if (_documents.isEmpty) {
      return RefreshIndicator(
        onRefresh: _loadDocuments,
        child: ListView(
          physics: const AlwaysScrollableScrollPhysics(),
          children: [
            const SizedBox(height: 150),
            _buildEmptyState(),
          ],
        ),
      );
    }

    final filteredDocuments = _filteredDocuments;

    return RefreshIndicator(
      onRefresh: _loadDocuments,
      child: ListView(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.fromLTRB(16, 16, 16, 25),
        children: [
          _buildHeader(),
          const SizedBox(height: 22),
          const Text(
            'Available Documents',
            style: TextStyle(
              fontSize: 17,
              fontWeight: FontWeight.bold,
              color: Color(0xFF243247),
            ),
          ),
          const SizedBox(height: 12),
          _buildSearchBar(),
          const SizedBox(height: 12),
          _buildTypeFilters(),
          const SizedBox(height: 14),
          Text(
            '${filteredDocuments.length} documents found',
            style: const TextStyle(
              fontSize: 12,
              color: Color(0xFF687586),
              fontWeight: FontWeight.w500,
            ),
          ),
          const SizedBox(height: 12),
          if (filteredDocuments.isEmpty)
            _buildEmptyState(
              title: 'No matching documents',
              subtitle: 'Try another search or document category.',
              icon: Icons.search_off_outlined,
            )
          else
            ...filteredDocuments.map(_buildDocumentCard),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: background,
      appBar: AppBar(
        title: const Text('Documents'),
        backgroundColor: navy,
        foregroundColor: Colors.white,
        elevation: 0,
        actions: [
          IconButton(
            tooltip: 'Refresh',
            onPressed: _loadDocuments,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: _buildBody(),
    );
  }
}

// ======================================================
// AUTHENTICATED PDF VIEWER
// ======================================================

class DocumentViewerScreen extends StatefulWidget {
  final String title;
  final String fileUrl;

  const DocumentViewerScreen({
    super.key,
    required this.title,
    required this.fileUrl,
  });

  @override
  State<DocumentViewerScreen> createState() =>
      _DocumentViewerScreenState();
}

class _DocumentViewerScreenState
    extends State<DocumentViewerScreen> {
  final AuthService _authService = AuthService();
  final PdfViewerController _pdfController =
      PdfViewerController();

  Uint8List? _pdfBytes;

  bool _isLoading = true;
  String? _errorMessage;

  int _currentPage = 1;
  int _totalPages = 0;

  @override
  void initState() {
    super.initState();
    _loadPdf();
  }

  Uri _resolveFileUri(String fileUrl) {
    final parsed = Uri.tryParse(fileUrl);

    if (parsed == null) {
      throw Exception('Invalid PDF URL.');
    }

    if (parsed.hasScheme) {
      return parsed;
    }

    final baseUri = Uri.parse(ApiConstants.baseUrl);

    if (fileUrl.startsWith('/')) {
      return baseUri.replace(
        path: fileUrl,
        query: null,
        fragment: null,
      );
    }

    final rootUri = baseUri.replace(
      path: '/',
      query: null,
      fragment: null,
    );

    return rootUri.resolve(fileUrl);
  }

  Future<void> _loadPdf() async {
    if (!mounted) return;

    setState(() {
      _isLoading = true;
      _errorMessage = null;
      _pdfBytes = null;
    });

    try {
      final uri = _resolveFileUri(widget.fileUrl);

      var token = await TokenStorage.getAccessToken();

      if (token == null || token.isEmpty) {
        throw Exception('Please login again.');
      }

      Future<http.Response> download(String accessToken) {
        return http.get(
          uri,
          headers: {
            'Authorization': 'Bearer $accessToken',
            'Accept': 'application/pdf',
          },
        );
      }

      var response = await download(token);

      if (response.statusCode == 401) {
        final refreshed =
            await _authService.refreshAccessToken();

        if (!refreshed) {
          throw Exception(
            'Session expired. Please login again.',
          );
        }

        token = await TokenStorage.getAccessToken();

        if (token == null || token.isEmpty) {
          throw Exception('Please login again.');
        }

        response = await download(token);
      }

      if (response.statusCode != 200) {
        throw Exception(
          'PDF download failed. HTTP ${response.statusCode}. '
          '${response.body.length > 200 ? response.body.substring(0, 200) : response.body}',
        );
      }

      if (response.bodyBytes.isEmpty) {
        throw Exception('The PDF file is empty.');
      }

      // Verify that the response contains PDF data.
      final bytes = response.bodyBytes;
      final headerLength = bytes.length < 1024 ? bytes.length : 1024;
      final header = String.fromCharCodes(
        bytes.sublist(0, headerLength),
      );

      if (!header.contains('%PDF-')) {
        throw Exception(
          'The server response is not a valid PDF. '
          'Check the document file URL and server response.',
        );
      }

      if (!mounted) return;

      setState(() {
        _pdfBytes = bytes;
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
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFF101820),
      appBar: AppBar(
        title: Text(
          widget.title,
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
        ),
        backgroundColor: const Color(0xFF172B4D),
        foregroundColor: Colors.white,
        elevation: 0,
        actions: [
          IconButton(
            tooltip: 'Reload PDF',
            onPressed: _loadPdf,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: _buildPdfBody(),
    );
  }

  Widget _buildPdfBody() {
    if (_isLoading) {
      return const Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            CircularProgressIndicator(color: Colors.white),
            SizedBox(height: 15),
            Text(
              'Loading PDF...',
              style: TextStyle(color: Colors.white),
            ),
          ],
        ),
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
                Icons.picture_as_pdf_outlined,
                size: 55,
                color: Colors.white54,
              ),
              const SizedBox(height: 15),
              const Text(
                'Unable to open PDF',
                style: TextStyle(
                  color: Colors.white,
                  fontSize: 17,
                  fontWeight: FontWeight.w600,
                ),
              ),
              const SizedBox(height: 10),
              Text(
                _errorMessage!,
                textAlign: TextAlign.center,
                style: const TextStyle(
                  color: Colors.white70,
                  fontSize: 12,
                ),
              ),
              const SizedBox(height: 18),
              ElevatedButton.icon(
                onPressed: _loadPdf,
                icon: const Icon(Icons.refresh),
                label: const Text('Try Again'),
              ),
            ],
          ),
        ),
      );
    }

    if (_pdfBytes == null) {
      return const Center(
        child: Text(
          'PDF is not available.',
          style: TextStyle(color: Colors.white),
        ),
      );
    }

    return Stack(
      children: [
        SfPdfViewer.memory(
          _pdfBytes!,
          controller: _pdfController,
          onDocumentLoaded: (details) {
            if (!mounted) return;

            setState(() {
              _totalPages = details.document.pages.count;
            });
          },
          onPageChanged: (details) {
            if (!mounted) return;

            setState(() {
              _currentPage = details.newPageNumber;
            });
          },
        ),
        if (_totalPages > 0)
          Positioned(
            bottom: 16,
            right: 16,
            child: Container(
              padding: const EdgeInsets.symmetric(
                horizontal: 13,
                vertical: 8,
              ),
              decoration: BoxDecoration(
                color: const Color(0xFF172B4D),
                borderRadius: BorderRadius.circular(8),
              ),
              child: Text(
                '$_currentPage / $_totalPages',
                style: const TextStyle(
                  color: Colors.white,
                  fontSize: 12,
                  fontWeight: FontWeight.w600,
                ),
              ),
            ),
          ),
      ],
    );
  }
}
