
import 'package:flutter/material.dart';
import 'package:file_picker/file_picker.dart';
import 'package:http/http.dart' as http;

import '../../../core/theme/app_colors.dart';
import '../../../core/constants/api_constants.dart';
import '../../../services/auth_service.dart';
import '../../../services/token_storage.dart';

class ProjectChatScreen extends StatefulWidget {
  final Map<String, dynamic> project;

  const ProjectChatScreen({
    super.key,
    required this.project,
  });

  @override
  State<ProjectChatScreen> createState() =>
      _ProjectChatScreenState();
}

class _ProjectChatScreenState extends State<ProjectChatScreen> {
  final AuthService _authService = AuthService();

  final TextEditingController _messageController =
      TextEditingController();

  final ScrollController _scrollController =
      ScrollController();

  List<Map<String, dynamic>> _messages = [];

  bool _isLoading = true;
  bool _isSending = false;
  String? _errorMessage;

  int? _currentUserId;
  String? _currentUsername;

  PlatformFile? _selectedFile;

  // Project details
  int get _projectId {
    return int.tryParse(
          widget.project['id'].toString(),
        ) ??
        0;
  }

  String get _projectName {
    return widget.project['name']?.toString() ??
        'Project Chat';
  }

  String get _projectCode {
    return widget.project['project_code']?.toString() ??
        '';
  }

  @override
  void initState() {
    super.initState();
    _loadMessages();
  }

  @override
  void dispose() {
    _messageController.dispose();
    _scrollController.dispose();
    super.dispose();
  }

  // LOAD CURRENT USER
  Future<void> _loadCurrentUser() async {
    try {
      final profile = await _authService.getProfile();

      final user = profile['user'] is Map
          ? Map<String, dynamic>.from(profile['user'])
          : profile;

      _currentUserId = int.tryParse(
        user['id']?.toString() ?? '',
      );

      _currentUsername =
          user['username']?.toString();
    } catch (_) {
      // Message loading can continue even if profile
      // information is temporarily unavailable.
    }
  }

  // LOAD PROJECT MESSAGES
  Future<void> _loadMessages({
    bool showLoader = true,
  }) async {
    if (_projectId <= 0) {
      setState(() {
        _isLoading = false;
        _errorMessage = 'Invalid project ID.';
      });
      return;
    }

    if (showLoader && mounted) {
      setState(() {
        _isLoading = true;
        _errorMessage = null;
      });
    }

    try {
      await _loadCurrentUser();

      final response =
          await _authService.getProjectMessages(
        _projectId,
      );

      final results = response['results'];

      if (results is List) {
        final messages = results
            .whereType<Map>()
            .map(
              (item) => Map<String, dynamic>.from(item),
            )
            .toList();

        if (!mounted) return;

        setState(() {
          _messages = messages;
          _isLoading = false;
          _errorMessage = null;
        });

        _scrollToBottom();
      } else {
        throw Exception('Invalid messages response.');
      }
    } catch (e) {
      if (!mounted) return;

      setState(() {
        _isLoading = false;
        _errorMessage = e.toString().replaceFirst(
              'Exception: ',
              '',
            );
      });
    }
  }

  // PICK ATTACHMENT
  Future<void> _pickAttachment() async {
    try {
      final result =
          await FilePicker.platform.pickFiles(
        type: FileType.custom,
        allowedExtensions: [
          'pdf',
          'jpg',
          'jpeg',
          'png',
          'doc',
          'docx',
          'xls',
          'xlsx',
        ],
        withData: true,
      );

      if (result == null ||
          result.files.isEmpty ||
          !mounted) {
        return;
      }

      final file = result.files.first;

      if (file.size > 10 * 1024 * 1024) {
        _showSnackBar(
          'Attachment cannot exceed 10 MB.',
          isError: true,
        );
        return;
      }

      if (file.bytes == null) {
        _showSnackBar(
          'Unable to read the selected file.',
          isError: true,
        );
        return;
      }

      setState(() {
        _selectedFile = file;
      });
    } catch (e) {
      _showSnackBar(
        'Unable to select file: $e',
        isError: true,
      );
    }
  }

  // REMOVE SELECTED ATTACHMENT
  void _removeAttachment() {
    setState(() {
      _selectedFile = null;
    });
  }

  // SEND MESSAGE
  Future<void> _sendMessage() async {
    final message = _messageController.text.trim();

    if (message.isEmpty && _selectedFile == null) {
      return;
    }

    if (_isSending) return;

    if (message.length > 2000) {
      _showSnackBar(
        'Message cannot exceed 2000 characters.',
        isError: true,
      );
      return;
    }

    setState(() {
      _isSending = true;
    });

    try {
      if (_selectedFile != null) {
        // Send message with attachment
        await _authService
            .sendProjectMessageWithAttachment(
          _projectId,
          message: message,
          attachment: _selectedFile,
        );
      } else {
        // Existing text-only API
        await _authService.sendProjectMessage(
          _projectId,
          message,
        );
      }

      if (!mounted) return;

      _messageController.clear();

      setState(() {
        _selectedFile = null;
      });

      await _loadMessages(showLoader: false);

      _scrollToBottom();
    } catch (e) {
      if (!mounted) return;

      _showSnackBar(
        e.toString().replaceFirst(
              'Exception: ',
              '',
            ),
        isError: true,
      );
    } finally {
      if (mounted) {
        setState(() {
          _isSending = false;
        });
      }
    }
  }

  // DOWNLOAD ATTACHMENT
  Future<void> _downloadAttachment(
    Map<String, dynamic> message,
  ) async {
    final messageId = int.tryParse(
      message['id']?.toString() ?? '',
    );

    if (messageId == null) {
      _showSnackBar(
        'Invalid message ID.',
        isError: true,
      );
      return;
    }

    try {
      var token = await TokenStorage.getAccessToken();

      if (token == null || token.isEmpty) {
        throw Exception('Please login again.');
      }

      final url = Uri.parse(
        '${ApiConstants.baseUrl}messages/$messageId/download/',
      );

      Future<http.Response> download(String accessToken) {
        return http.get(
          url,
          headers: {
            'Authorization': 'Bearer $accessToken',
          },
        );
      }

      var response = await download(token);

      // Refresh token if expired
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
          'Download failed. Status: ${response.statusCode}',
        );
      }

      final fileName = _getAttachmentName(
        message['attachment'],
      );

      final savedPath =
          await FilePicker.platform.saveFile(
        fileName: fileName,
        bytes: response.bodyBytes,
      );

      if (!mounted) return;

      if (savedPath != null) {
        _showSnackBar('Attachment saved successfully.');
      }
    } catch (e) {
      if (!mounted) return;

      _showSnackBar(
        e.toString().replaceFirst(
              'Exception: ',
              '',
            ),
        isError: true,
      );
    }
  }

  // GET ATTACHMENT FILE NAME
  String _getAttachmentName(dynamic attachment) {
    if (attachment == null) {
      return 'attachment';
    }

    final value = attachment.toString();

    try {
      final uri = Uri.parse(value);

      if (uri.pathSegments.isNotEmpty) {
        return Uri.decodeComponent(
          uri.pathSegments.last,
        );
      }
    } catch (_) {
      // Use fallback below.
    }

    return value.split('/').last;
  }

  // CHECK CURRENT USER MESSAGE
  bool _isMyMessage(
    Map<String, dynamic> message,
  ) {
    final senderId = int.tryParse(
      message['sender']?.toString() ?? '',
    );

    if (_currentUserId != null &&
        senderId != null) {
      return senderId == _currentUserId;
    }

    return message['sender_username']?.toString() ==
        _currentUsername;
  }

  // FORMAT MESSAGE TIME
  String _formatTime(dynamic value) {
    if (value == null) return '';

    try {
      final dateTime = DateTime.parse(
        value.toString(),
      ).toLocal();

      final hour = dateTime.hour % 12 == 0
          ? 12
          : dateTime.hour % 12;

      final minute = dateTime.minute
          .toString()
          .padLeft(2, '0');

      final period =
          dateTime.hour >= 12 ? 'PM' : 'AM';

      return '$hour:$minute $period';
    } catch (_) {
      return '';
    }
  }

  // SCROLL TO BOTTOM
  void _scrollToBottom() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!_scrollController.hasClients) return;

      _scrollController.animateTo(
        _scrollController.position.maxScrollExtent,
        duration: const Duration(milliseconds: 300),
        curve: Curves.easeOut,
      );
    });
  }

  // SNACKBAR
  void _showSnackBar(
    String message, {
    bool isError = false,
  }) {
    if (!mounted) return;

    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(message),
        backgroundColor: isError
            ? AppColors.error
            : AppColors.success,
        behavior: SnackBarBehavior.floating,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colors = theme.colorScheme;

    return Scaffold(
      backgroundColor: colors.surface,

      appBar: AppBar(
        title: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Project Chat',
              style: theme.textTheme.titleMedium?.copyWith(
                fontWeight: FontWeight.w700,
                color: theme.appBarTheme.foregroundColor,
              ),
            ),
            Text(
              _projectName,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: theme.textTheme.bodySmall?.copyWith(
                color: theme.appBarTheme.foregroundColor
                    ?.withValues(alpha: 0.75),
              ),
            ),
          ],
        ),
        actions: [
          IconButton(
            tooltip: 'Refresh messages',
            onPressed: _isLoading
                ? null
                : () => _loadMessages(),
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),

      body: Column(
        children: [
          _buildProjectInfo(),

          Expanded(
            child: _buildMessages(),
          ),

          _buildMessageInput(),
        ],
      ),
    );
  }

  // PROJECT INFORMATION
  Widget _buildProjectInfo() {
    final theme = Theme.of(context);
    final colors = theme.colorScheme;

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(
        horizontal: 18,
        vertical: 13,
      ),
      decoration: BoxDecoration(
        color: colors.surfaceContainerHighest,
        border: Border(
          bottom: BorderSide(
            color: colors.outlineVariant,
          ),
        ),
      ),
      child: Row(
        children: [
          Container(
            width: 42,
            height: 42,
            decoration: BoxDecoration(
              color: colors.primary.withValues(alpha: 0.10),
              borderRadius: BorderRadius.circular(10),
            ),
            child: Icon(
              Icons.architecture,
              color: colors.primary,
              size: 22,
            ),
          ),

          const SizedBox(width: 12),

          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  _projectName,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: theme.textTheme.titleSmall?.copyWith(
                    fontWeight: FontWeight.w700,
                  ),
                ),
                if (_projectCode.isNotEmpty)
                  Text(
                    _projectCode,
                    style: theme.textTheme.bodySmall?.copyWith(
                      color: colors.onSurfaceVariant,
                    ),
                  ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  // MESSAGE LIST
  Widget _buildMessages() {
    final theme = Theme.of(context);
    final colors = theme.colorScheme;

    if (_isLoading) {
      return Center(
        child: CircularProgressIndicator(
          color: colors.primary,
        ),
      );
    }

    if (_errorMessage != null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(
                Icons.error_outline,
                size: 42,
                color: AppColors.error,
              ),

              const SizedBox(height: 12),

              Text(
                _errorMessage!,
                textAlign: TextAlign.center,
                style: theme.textTheme.bodyMedium,
              ),

              const SizedBox(height: 16),

              FilledButton.icon(
                onPressed: () => _loadMessages(),
                icon: const Icon(Icons.refresh),
                label: const Text('Try Again'),
              ),
            ],
          ),
        ),
      );
    }

    if (_messages.isEmpty) {
      return RefreshIndicator(
        onRefresh: () => _loadMessages(
          showLoader: false,
        ),
        child: ListView(
          physics: const AlwaysScrollableScrollPhysics(),
          children: [
            SizedBox(
              height: MediaQuery.of(context).size.height * 0.45,
              child: Center(
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Icon(
                      Icons.chat_bubble_outline,
                      size: 52,
                      color: colors.onSurfaceVariant,
                    ),

                    const SizedBox(height: 14),

                    Text(
                      'No messages yet',
                      style: theme.textTheme.titleMedium?.copyWith(
                        fontWeight: FontWeight.w600,
                      ),
                    ),

                    const SizedBox(height: 6),

                    Text(
                      'Start a conversation about this project.',
                      textAlign: TextAlign.center,
                      style: theme.textTheme.bodySmall?.copyWith(
                        color: colors.onSurfaceVariant,
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ],
        ),
      );
    }

    return RefreshIndicator(
      onRefresh: () => _loadMessages(
        showLoader: false,
      ),
      child: ListView.builder(
        controller: _scrollController,
        padding: const EdgeInsets.symmetric(
          horizontal: 14,
          vertical: 18,
        ),
        physics: const AlwaysScrollableScrollPhysics(),
        itemCount: _messages.length,
        itemBuilder: (context, index) {
          final message = _messages[index];

          return _buildMessageBubble(message);
        },
      ),
    );
  }

  // MESSAGE BUBBLE
  Widget _buildMessageBubble(
    Map<String, dynamic> message,
  ) {
    final theme = Theme.of(context);
    final colors = theme.colorScheme;

    final isMe = _isMyMessage(message);

    final messageText =
        message['message']?.toString() ?? '';

    final attachment = message['attachment'];

    final hasAttachment = attachment != null &&
        attachment.toString().isNotEmpty;

    final senderName =
        message['sender_username']?.toString() ?? '';

    return Align(
      alignment: isMe
          ? Alignment.centerRight
          : Alignment.centerLeft,

      child: ConstrainedBox(
        constraints: BoxConstraints(
          maxWidth:
              MediaQuery.of(context).size.width * 0.78,
        ),

        child: IntrinsicWidth(
          child: Container(
            margin: const EdgeInsets.only(bottom: 12),

            padding: const EdgeInsets.symmetric(
              horizontal: 14,
              vertical: 11,
            ),

            decoration: BoxDecoration(
              color: isMe
                  ? colors.primary
                  : colors.surfaceContainerHighest,

              borderRadius: BorderRadius.only(
                topLeft: const Radius.circular(15),
                topRight: const Radius.circular(15),
                bottomLeft: Radius.circular(
                  isMe ? 15 : 4,
                ),
                bottomRight: Radius.circular(
                  isMe ? 4 : 15,
                ),
              ),

              border: isMe
                  ? null
                  : Border.all(
                      color: colors.outlineVariant,
                    ),
            ),

            child: Column(
              mainAxisSize: MainAxisSize.min,

              crossAxisAlignment: CrossAxisAlignment.start,

              children: [
                // Sender name
                if (!isMe && senderName.isNotEmpty)
                  Padding(
                    padding: const EdgeInsets.only(
                      bottom: 5,
                    ),
                    child: Text(
                      senderName,
                      style: theme.textTheme.labelSmall?.copyWith(
                        color: colors.primary,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ),

                // Message text
                if (messageText.isNotEmpty)
                  Text(
                    messageText,
                    softWrap: true,
                    style: theme.textTheme.bodyMedium?.copyWith(
                      color: isMe
                          ? colors.onPrimary
                          : colors.onSurface,
                      height: 1.4,
                    ),
                  ),

                // Attachment
                if (hasAttachment) ...[
                  if (messageText.isNotEmpty)
                    const SizedBox(height: 10),

                  _buildAttachmentTile(
                    message,
                    isMe: isMe,
                  ),
                ],

                const SizedBox(height: 6),

                // Time
                Align(
                  alignment: Alignment.bottomRight,
                  child: Text(
                    _formatTime(message['sent_at']),
                    style: theme.textTheme.labelSmall?.copyWith(
                      color: isMe
                          ? colors.onPrimary.withValues(alpha: 0.75)
                          : colors.onSurfaceVariant,
                      fontSize: 10,
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  // ATTACHMENT TILE
  Widget _buildAttachmentTile(
    Map<String, dynamic> message, {
    required bool isMe,
  }) {
    final theme = Theme.of(context);
    final colors = theme.colorScheme;

    final fileName = _getAttachmentName(
      message['attachment'],
    );

    final extension = fileName.contains('.')
        ? fileName.split('.').last.toUpperCase()
        : 'FILE';

    return Container(
      constraints: const BoxConstraints(
        minWidth: 160,
      ),

      padding: const EdgeInsets.all(10),

      decoration: BoxDecoration(
        color: isMe
            ? colors.onPrimary.withValues(alpha: 0.10)
            : colors.surface,

        borderRadius: BorderRadius.circular(9),

        border: Border.all(
          color: isMe
              ? colors.onPrimary.withValues(alpha: 0.20)
              : colors.outlineVariant,
        ),
      ),

      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(
            _getFileIcon(extension),
            color: isMe
                ? colors.onPrimary
                : colors.primary,
            size: 27,
          ),

          const SizedBox(width: 9),

          Flexible(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  fileName,
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: theme.textTheme.bodySmall?.copyWith(
                    color: isMe
                        ? colors.onPrimary
                        : colors.onSurface,
                    fontWeight: FontWeight.w600,
                  ),
                ),

                Text(
                  extension,
                  style: theme.textTheme.labelSmall?.copyWith(
                    color: isMe
                        ? colors.onPrimary.withValues(alpha: 0.75)
                        : colors.onSurfaceVariant,
                  ),
                ),
              ],
            ),
          ),

          const SizedBox(width: 6),

          IconButton(
            tooltip: 'Download attachment',
            visualDensity: VisualDensity.compact,
            onPressed: () => _downloadAttachment(message),
            icon: Icon(
              Icons.download_rounded,
              color: isMe
                  ? colors.onPrimary
                  : colors.primary,
            ),
          ),
        ],
      ),
    );
  }

  // FILE ICON
  IconData _getFileIcon(String extension) {
    switch (extension.toLowerCase()) {
      case 'pdf':
        return Icons.picture_as_pdf_outlined;

      case 'jpg':
      case 'jpeg':
      case 'png':
        return Icons.image_outlined;

      case 'doc':
      case 'docx':
        return Icons.description_outlined;

      case 'xls':
      case 'xlsx':
        return Icons.table_chart_outlined;

      default:
        return Icons.attach_file;
    }
  }

  // MESSAGE INPUT
  Widget _buildMessageInput() {
    final theme = Theme.of(context);
    final colors = theme.colorScheme;

    return Container(
      padding: const EdgeInsets.fromLTRB(
        12,
        10,
        12,
        12,
      ),

      decoration: BoxDecoration(
        color: colors.surface,
        border: Border(
          top: BorderSide(
            color: colors.outlineVariant,
          ),
        ),
      ),

      child: SafeArea(
        top: false,
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            // Selected attachment preview
            if (_selectedFile != null)
              Container(
                margin: const EdgeInsets.only(
                  bottom: 10,
                ),

                padding: const EdgeInsets.symmetric(
                  horizontal: 12,
                  vertical: 9,
                ),

                decoration: BoxDecoration(
                  color: colors.surfaceContainerHighest,
                  borderRadius: BorderRadius.circular(9),
                ),

                child: Row(
                  children: [
                    Icon(
                      _getFileIcon(
                        _selectedFile!.extension?.toUpperCase() ??
                            'FILE',
                      ),
                      color: colors.primary,
                    ),

                    const SizedBox(width: 9),

                    Expanded(
                      child: Column(
                        crossAxisAlignment:
                            CrossAxisAlignment.start,
                        children: [
                          Text(
                            _selectedFile!.name,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: theme.textTheme.bodySmall?.copyWith(
                              fontWeight: FontWeight.w600,
                            ),
                          ),

                          Text(
                            '${(_selectedFile!.size / 1024).toStringAsFixed(1)} KB',
                            style: theme.textTheme.labelSmall?.copyWith(
                              color: colors.onSurfaceVariant,
                            ),
                          ),
                        ],
                      ),
                    ),

                    IconButton(
                      tooltip: 'Remove attachment',
                      onPressed: _isSending
                          ? null
                          : _removeAttachment,
                      icon: const Icon(
                        Icons.close,
                        size: 19,
                      ),
                    ),
                  ],
                ),
              ),

            // Input row
            Row(
              crossAxisAlignment: CrossAxisAlignment.end,
              children: [
                // Attachment button
                IconButton(
                  tooltip: 'Attach file',
                  onPressed: _isSending
                      ? null
                      : _pickAttachment,
                  icon: Icon(
                    Icons.attach_file,
                    color: colors.primary,
                    size: 25,
                  ),
                ),

                // Message text field
                Expanded(
                  child: TextField(
                    controller: _messageController,
                    enabled: !_isSending,

                    minLines: 1,
                    maxLines: 5,
                    maxLength: 2000,

                    textCapitalization:
                        TextCapitalization.sentences,

                    onSubmitted: (_) => _sendMessage(),

                    decoration: InputDecoration(
                      hintText: 'Type a message...',
                      counterText: '',
                      filled: true,
                      fillColor:
                          colors.surfaceContainerHighest,

                      contentPadding:
                          const EdgeInsets.symmetric(
                        horizontal: 15,
                        vertical: 12,
                      ),

                      border: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(12),
                        borderSide: BorderSide.none,
                      ),

                      enabledBorder: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(12),
                        borderSide: BorderSide(
                          color: colors.outlineVariant,
                        ),
                      ),

                      focusedBorder: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(12),
                        borderSide: BorderSide(
                          color: colors.primary,
                          width: 1.4,
                        ),
                      ),
                    ),
                  ),
                ),

                const SizedBox(width: 8),

                // Send button
                SizedBox(
                  width: 46,
                  height: 46,
                  child: FilledButton(
                    onPressed: _isSending
                        ? null
                        : _sendMessage,

                    style: FilledButton.styleFrom(
                      padding: EdgeInsets.zero,
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(12),
                      ),
                    ),

                    child: _isSending
                        ? SizedBox(
                            width: 20,
                            height: 20,
                            child: CircularProgressIndicator(
                              strokeWidth: 2,
                              color: colors.onPrimary,
                            ),
                          )
                        : const Icon(
                            Icons.send_rounded,
                            size: 20,
                          ),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
