import 'dart:io';
import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:file_picker/file_picker.dart';
import '../core/constants/api_constants.dart';
import 'token_storage.dart';
import 'package:path_provider/path_provider.dart';

class AuthService {
  // LOGIN API
  Future<Map<String, dynamic>> login(
    String username,
    String password,
  ) async {
    final url = Uri.parse(ApiConstants.login);

    final response = await http.post(
      url,
      headers: {
        'Content-Type': 'application/json',
      },
      body: jsonEncode({
        'username': username,
        'password': password,
      }),
    );

    final data = jsonDecode(response.body);

    if (response.statusCode == 200) {
      await TokenStorage.saveTokens(
        access: data['access'],
        refresh: data['refresh'],
      );

      return Map<String, dynamic>.from(data);
    } else {
      throw Exception(
        data['detail'] ?? 'Login failed',
      );
    }
  }

  // GET USER PROFILE API
  Future<Map<String, dynamic>> getProfile() async {
    var token = await TokenStorage.getAccessToken();

    if (token == null || token.isEmpty) {
      throw Exception('Please login again.');
    }

    var response = await http.get(
      Uri.parse(ApiConstants.profile),
      headers: {
        'Authorization': 'Bearer $token',
        'Content-Type': 'application/json',
      },
    );

    // Refresh access token if expired
    if (response.statusCode == 401) {
      final refreshed = await refreshAccessToken();

      if (!refreshed) {
        throw Exception('Session expired. Please login again.');
      }

      token = await TokenStorage.getAccessToken();

      response = await http.get(
        Uri.parse(ApiConstants.profile),
        headers: {
          'Authorization': 'Bearer $token',
          'Content-Type': 'application/json',
        },
      );
    }

    if (response.statusCode == 200) {
      return Map<String, dynamic>.from(
        jsonDecode(response.body),
      );
    }

    throw Exception('Failed to load profile');
  }


  // GET CLIENT PROFILE PHOTO API
  Future<String?> getClientProfilePhoto() async {
    var token = await TokenStorage.getAccessToken();

    if (token == null || token.isEmpty) {
      throw Exception('Please login again.');
    }

    final url = Uri.parse(
      '${ApiConstants.baseUrl}client/profile-photo/',
    );

    var response = await http.get(
      url,
      headers: {
        'Authorization': 'Bearer $token',
        'Content-Type': 'application/json',
      },
    );

    // Refresh access token if expired
    if (response.statusCode == 401) {
      final refreshed = await refreshAccessToken();

      if (!refreshed) {
        throw Exception('Session expired. Please login again.');
      }

      token = await TokenStorage.getAccessToken();

      response = await http.get(
        url,
        headers: {
          'Authorization': 'Bearer $token',
          'Content-Type': 'application/json',
        },
      );
    }

    if (response.statusCode == 200) {
      final data = jsonDecode(response.body);

      final photo = data['profile_photo'];

      if (photo == null || photo.toString().isEmpty) {
        return null;
      }

      return photo.toString();
    }

    throw Exception(
      'Failed to load client profile photo. '
      'Status: ${response.statusCode}',
    );
  }


  // GET USER ROLES & PERMISSIONS API
  Future<Map<String, dynamic>> getRolesPermissions() async {
    var token = await TokenStorage.getAccessToken();

    if (token == null || token.isEmpty) {
      throw Exception('Please login again.');
    }

    var response = await http.get(
      Uri.parse(ApiConstants.rolesPermissions),
      headers: {
        'Authorization': 'Bearer $token',
        'Content-Type': 'application/json',
      },
    );

    // Refresh access token if expired
    if (response.statusCode == 401) {
      final refreshed = await refreshAccessToken();

      if (!refreshed) {
        throw Exception('Session expired. Please login again.');
      }

      token = await TokenStorage.getAccessToken();

      response = await http.get(
        Uri.parse(ApiConstants.rolesPermissions),
        headers: {
          'Authorization': 'Bearer $token',
          'Content-Type': 'application/json',
        },
      );
    }

    if (response.statusCode == 200) {
      return Map<String, dynamic>.from(
        jsonDecode(response.body),
      );
    }

    throw Exception('Failed to load roles and permissions');
  }

  // GET PROJECT LIST API
  Future<Map<String, dynamic>> getProjects() async {
    var token = await TokenStorage.getAccessToken();

    if (token == null || token.isEmpty) {
      throw Exception('Please login again.');
    }

    var response = await http.get(
      Uri.parse(ApiConstants.projects),
      headers: {
        'Authorization': 'Bearer $token',
        'Content-Type': 'application/json',
      },
    );

    // Refresh access token if expired
    if (response.statusCode == 401) {
      final refreshed = await refreshAccessToken();

      if (!refreshed) {
        throw Exception('Session expired. Please login again.');
      }

      token = await TokenStorage.getAccessToken();

      response = await http.get(
        Uri.parse(ApiConstants.projects),
        headers: {
          'Authorization': 'Bearer $token',
          'Content-Type': 'application/json',
        },
      );
    }

    if (response.statusCode == 200) {
      return Map<String, dynamic>.from(
        jsonDecode(response.body),
      );
    }

    throw Exception('Failed to load projects');
  }

  // GET PROJECT DETAIL API
  Future<Map<String, dynamic>> getProjectDetail(
    int projectId,
  ) async {
    var token = await TokenStorage.getAccessToken();

    if (token == null || token.isEmpty) {
      throw Exception('Please login again.');
    }

    final url = Uri.parse(
      '${ApiConstants.projects}$projectId/',
    );

    var response = await http.get(
      url,
      headers: {
        'Authorization': 'Bearer $token',
        'Content-Type': 'application/json',
      },
    );

    // Refresh access token if expired
    if (response.statusCode == 401) {
      final refreshed = await refreshAccessToken();

      if (!refreshed) {
        throw Exception(
          'Session expired. Please login again.',
        );
      }

      token = await TokenStorage.getAccessToken();

      response = await http.get(
        url,
        headers: {
          'Authorization': 'Bearer $token',
          'Content-Type': 'application/json',
        },
      );
    }

    if (response.statusCode == 200) {
      final data = jsonDecode(response.body);

      if (data is Map<String, dynamic>) {
        return data;
      }

      throw Exception('Invalid project details response.');
    }

    if (response.statusCode == 404) {
      throw Exception('Project not found.');
    }

    throw Exception(
      'Failed to load project details. '
      'Status: ${response.statusCode}',
    );
  }


    // GET PROJECT STAGES API
  Future<List<Map<String, dynamic>>> getProjectStages(
    int projectId,
  ) async {
    var token = await TokenStorage.getAccessToken();

    if (token == null || token.isEmpty) {
      throw Exception('Please login again.');
    }

    final url = Uri.parse(
      '${ApiConstants.baseUrl}stages/',
    );

    var response = await http.get(
      url,
      headers: {
        'Authorization': 'Bearer $token',
        'Content-Type': 'application/json',
      },
    );

    // Refresh access token if expired
    if (response.statusCode == 401) {
      final refreshed = await refreshAccessToken();

      if (!refreshed) {
        throw Exception('Session expired. Please login again.');
      }

      token = await TokenStorage.getAccessToken();

      if (token == null || token.isEmpty) {
        throw Exception('Please login again.');
      }

      response = await http.get(
        url,
        headers: {
          'Authorization': 'Bearer $token',
          'Content-Type': 'application/json',
        },
      );
    }

    if (response.statusCode == 200) {
      final data = jsonDecode(response.body);

      if (data is! Map || data['results'] is! List) {
        throw Exception('Invalid project stages response.');
      }

      final results = (data['results'] as List)
          .whereType<Map>()
          .map((item) => Map<String, dynamic>.from(item))
          .where((stage) {
            final project = stage['project'];

            if (project is! Map) return false;

            final stageProjectId = int.tryParse(
              project['id']?.toString() ?? '',
            );

            return stageProjectId == projectId &&
                stage['client_visible'] == true;
          })
          .toList();

      results.sort((a, b) {
        final orderA = int.tryParse(
              a['order']?.toString() ?? '',
            ) ??
            0;

        final orderB = int.tryParse(
              b['order']?.toString() ?? '',
            ) ??
            0;

        return orderA.compareTo(orderB);
      });

      return results;
    }

    throw Exception(_getApiError(response.body));
  }



  // GET PROJECT PROGRESS UPDATES API
  Future<List<Map<String, dynamic>>> getProjectProgressUpdates(
    int projectId,
  ) async {
    // Stage API already includes nested progress_updates.
    final stages = await getProjectStages(projectId);

    final List<Map<String, dynamic>> updates = [];

    for (final stage in stages) {
      final stageUpdates = stage['progress_updates'];

      if (stageUpdates is List) {
        for (final item in stageUpdates) {
          if (item is Map) {
            updates.add({
              ...Map<String, dynamic>.from(item),
              'stage_id': stage['id'],
              'stage_name': stage['name'],
            });
          }
        }
      }
    }

    // Latest updates first.
    updates.sort((a, b) {
      final dateA = a['update_date']?.toString() ?? '';
      final dateB = b['update_date']?.toString() ?? '';

      return dateB.compareTo(dateA);
    });

    return updates;
  }


  // GET PROJECT DOCUMENTS API

  // GET PROJECT DOCUMENTS API
  Future<List<Map<String, dynamic>>> getProjectDocuments(
    int projectId, {
    String? documentType,
  }) async {
    var token = await TokenStorage.getAccessToken();

    if (token == null || token.isEmpty) {
      throw Exception('Please login again.');
    }

    final url = Uri.parse(
      '${ApiConstants.baseUrl}documents/',
    );

    var response = await http.get(
      url,
      headers: {
        'Authorization': 'Bearer $token',
        'Content-Type': 'application/json',
      },
    );

    // Refresh access token if expired.
    if (response.statusCode == 401) {
      final refreshed = await refreshAccessToken();

      if (!refreshed) {
        throw Exception('Session expired. Please login again.');
      }

      token = await TokenStorage.getAccessToken();

      if (token == null || token.isEmpty) {
        throw Exception('Please login again.');
      }

      response = await http.get(
        url,
        headers: {
          'Authorization': 'Bearer $token',
          'Content-Type': 'application/json',
        },
      );
    }

    if (response.statusCode == 200) {
      final data = jsonDecode(response.body);

      if (data is! Map || data['results'] is! List) {
        throw Exception('Invalid documents response.');
      }

      return (data['results'] as List)
          .whereType<Map>()
          .map((item) => Map<String, dynamic>.from(item))
          .where((document) {
            final documentProjectId = int.tryParse(
              document['project']?.toString() ?? '',
            );

            final matchesProject =
                documentProjectId == projectId;

            final isClientVisible =
                document['client_visible'] == true;

            final matchesType = documentType == null ||
                document['document_type']
                        ?.toString()
                        .toLowerCase() ==
                    documentType.toLowerCase();

            return matchesProject &&
                isClientVisible &&
                matchesType;
          })
          .toList();
    }

    throw Exception(_getApiError(response.body));
  }



  // GET PROJECT MEDIA API
  Future<List<Map<String, dynamic>>> getProjectMedia(
    int projectId,
  ) async {
    var token = await TokenStorage.getAccessToken();

    if (token == null || token.isEmpty) {
      throw Exception('Please login again.');
    }

    final url = Uri.parse(
      '${ApiConstants.baseUrl}media/',
    );

    var response = await http.get(
      url,
      headers: {
        'Authorization': 'Bearer $token',
        'Content-Type': 'application/json',
      },
    );

    // Refresh access token if expired.
    if (response.statusCode == 401) {
      final refreshed = await refreshAccessToken();

      if (!refreshed) {
        throw Exception('Session expired. Please login again.');
      }

      token = await TokenStorage.getAccessToken();

      if (token == null || token.isEmpty) {
        throw Exception('Please login again.');
      }

      response = await http.get(
        url,
        headers: {
          'Authorization': 'Bearer $token',
          'Content-Type': 'application/json',
        },
      );
    }

    if (response.statusCode == 200) {
      final data = jsonDecode(response.body);

      if (data is! Map || data['results'] is! List) {
        throw Exception('Invalid media response.');
      }

      return (data['results'] as List)
          .whereType<Map>()
          .map((item) => Map<String, dynamic>.from(item))
          .where((media) {
            final mediaProjectId = int.tryParse(
              media['project']?.toString() ?? '',
            );

            return mediaProjectId == projectId &&
                media['client_visible'] == true;
          })
          .toList();
    }

    throw Exception(_getApiError(response.body));
  }


  // GET PROJECT MESSAGES API
  Future<Map<String, dynamic>> getProjectMessages(
    int projectId,
  ) async {
    var token = await TokenStorage.getAccessToken();

    if (token == null || token.isEmpty) {
      throw Exception('Please login again.');
    }

    final url = Uri.parse(
      '${ApiConstants.baseUrl}projects/$projectId/messages/',
    );

    var response = await http.get(
      url,
      headers: {
        'Authorization': 'Bearer $token',
        'Content-Type': 'application/json',
      },
    );

    // Refresh access token if expired
    if (response.statusCode == 401) {
      final refreshed = await refreshAccessToken();

      if (!refreshed) {
        throw Exception(
          'Session expired. Please login again.',
        );
      }

      token = await TokenStorage.getAccessToken();

      response = await http.get(
        url,
        headers: {
          'Authorization': 'Bearer $token',
          'Content-Type': 'application/json',
        },
      );
    }

    if (response.statusCode == 200) {
      final data = jsonDecode(response.body);

      if (data is Map<String, dynamic>) {
        return data;
      }

      throw Exception('Invalid messages response.');
    }

    throw Exception(
      _getApiError(response.body),
    );
  }

  // SEND PROJECT MESSAGE API
  Future<Map<String, dynamic>> sendProjectMessage(
    int projectId,
    String message,
  ) async {
    var token = await TokenStorage.getAccessToken();

    if (token == null || token.isEmpty) {
      throw Exception('Please login again.');
    }

    final url = Uri.parse(
      '${ApiConstants.baseUrl}projects/$projectId/messages/',
    );

    final requestBody = jsonEncode({
      'message': message,
    });

    var response = await http.post(
      url,
      headers: {
        'Authorization': 'Bearer $token',
        'Content-Type': 'application/json',
      },
      body: requestBody,
    );

    // Refresh access token if expired
    if (response.statusCode == 401) {
      final refreshed = await refreshAccessToken();

      if (!refreshed) {
        throw Exception(
          'Session expired. Please login again.',
        );
      }

      token = await TokenStorage.getAccessToken();

      response = await http.post(
        url,
        headers: {
          'Authorization': 'Bearer $token',
          'Content-Type': 'application/json',
        },
        body: requestBody,
      );
    }

    if (response.statusCode == 201) {
      final data = jsonDecode(response.body);

      if (data is Map<String, dynamic>) {
        return data;
      }

      throw Exception('Invalid send message response.');
    }

    throw Exception(
      _getApiError(response.body),
    );
  }



  // SEND PROJECT MESSAGE WITH ATTACHMENT API
  Future<Map<String, dynamic>> sendProjectMessageWithAttachment(
    int projectId, {
    String message = '',
    PlatformFile? attachment,
  }) async {
    var token = await TokenStorage.getAccessToken();

    if (token == null || token.isEmpty) {
      throw Exception('Please login again.');
    }

    final messageText = message.trim();

    // Validate empty message and attachment
    if (messageText.isEmpty && attachment == null) {
      throw Exception('Please enter a message or select a file.');
    }

    // Validate message length
    if (messageText.length > 2000) {
      throw Exception('Message cannot exceed 2000 characters.');
    }

    // Validate attachment
    if (attachment != null) {
      const allowedExtensions = [
        'pdf',
        'jpg',
        'jpeg',
        'png',
        'doc',
        'docx',
        'xls',
        'xlsx',
      ];

      final extension = attachment.name
          .split('.')
          .last
          .toLowerCase();

      if (!allowedExtensions.contains(extension)) {
        throw Exception('Unsupported attachment file type.');
      }

      if (attachment.size > 10 * 1024 * 1024) {
        throw Exception('Attachment cannot exceed 10 MB.');
      }

      if (attachment.bytes == null) {
        throw Exception('Unable to read the selected file.');
      }
    }

    final url = Uri.parse(
      '${ApiConstants.baseUrl}projects/$projectId/messages/',
    );

    // Create a new multipart request for each attempt.
    Future<http.Response> sendRequest(String accessToken) async {
      final request = http.MultipartRequest('POST', url);

      request.headers['Authorization'] = 'Bearer $accessToken';

      if (messageText.isNotEmpty) {
        request.fields['message'] = messageText;
      }

      if (attachment != null) {
        request.files.add(
          http.MultipartFile.fromBytes(
            'attachment',
            attachment.bytes!,
            filename: attachment.name,
          ),
        );
      }

      final streamedResponse = await request.send();

      return await http.Response.fromStream(streamedResponse);
    }

    var response = await sendRequest(token);

    // Refresh access token if expired
    if (response.statusCode == 401) {
      final refreshed = await refreshAccessToken();

      if (!refreshed) {
        throw Exception('Session expired. Please login again.');
      }

      token = await TokenStorage.getAccessToken();

      if (token == null || token.isEmpty) {
        throw Exception('Please login again.');
      }

      // Retry with a fresh multipart request
      response = await sendRequest(token);
    }

    if (response.statusCode == 201) {
      final data = jsonDecode(response.body);

      if (data is Map<String, dynamic>) {
        return data;
      }

      throw Exception('Invalid send message response.');
    }

    throw Exception(_getApiError(response.body));
  }


  // GET MESSAGE NOTIFICATIONS API
  Future<List<Map<String, dynamic>>> getMessageNotifications() async {
    var token = await TokenStorage.getAccessToken();

    if (token == null || token.isEmpty) {
      throw Exception('Please login again.');
    }

    final url = Uri.parse(
      '${ApiConstants.baseUrl}notifications/',
    );

    var response = await http.get(
      url,
      headers: {
        'Authorization': 'Bearer $token',
        'Content-Type': 'application/json',
      },
    );

    // Refresh access token if expired
    if (response.statusCode == 401) {
      final refreshed = await refreshAccessToken();

      if (!refreshed) {
        throw Exception(
          'Session expired. Please login again.',
        );
      }

      token = await TokenStorage.getAccessToken();

      response = await http.get(
        url,
        headers: {
          'Authorization': 'Bearer $token',
          'Content-Type': 'application/json',
        },
      );
    }

    if (response.statusCode == 200) {
      final data = jsonDecode(response.body);

      if (data is Map && data['results'] is List) {
        final results = data['results'] as List;

        return results
            .whereType<Map>()
            .map((item) => Map<String, dynamic>.from(item))
            .where(
              (item) =>
                  item['notification_type'] == 'message',
            )
            .toList();
      }

      throw Exception('Invalid notifications response.');
    }

    throw Exception(
      _getApiError(response.body),
    );
  }

  // GET UNREAD MESSAGE NOTIFICATION COUNT
  Future<int> getUnreadMessageNotificationCount() async {
    final notifications = await getMessageNotifications();

    return notifications.where((notification) {
      return notification['is_read'] == false;
    }).length;
  }

  // MARK NOTIFICATION AS READ API
  Future<void> markNotificationAsRead(
    int notificationId,
  ) async {
    var token = await TokenStorage.getAccessToken();

    if (token == null || token.isEmpty) {
      throw Exception('Please login again.');
    }

    final url = Uri.parse(
      '${ApiConstants.baseUrl}notifications/$notificationId/read/',
    );

    var response = await http.patch(
      url,
      headers: {
        'Authorization': 'Bearer $token',
        'Content-Type': 'application/json',
      },
    );

    // Refresh access token if expired
    if (response.statusCode == 401) {
      final refreshed = await refreshAccessToken();

      if (!refreshed) {
        throw Exception(
          'Session expired. Please login again.',
        );
      }

      token = await TokenStorage.getAccessToken();

      response = await http.patch(
        url,
        headers: {
          'Authorization': 'Bearer $token',
          'Content-Type': 'application/json',
        },
      );
    }

    if (response.statusCode == 200) {
      return;
    }

    throw Exception(
      _getApiError(response.body),
    );
  }



  // GET PROJECT INVOICES API
  Future<List<Map<String, dynamic>>> getProjectInvoices(
    int projectId,
  ) async {
    var token = await TokenStorage.getAccessToken();

    if (token == null || token.isEmpty) {
      throw Exception('Please login again.');
    }

    final url = Uri.parse(
      '${ApiConstants.baseUrl}invoices/',
    );

    var response = await http.get(
      url,
      headers: {
        'Authorization': 'Bearer $token',
        'Content-Type': 'application/json',
      },
    );

    if (response.statusCode == 401) {
      final refreshed = await refreshAccessToken();

      if (!refreshed) {
        throw Exception('Session expired. Please login again.');
      }

      token = await TokenStorage.getAccessToken();

      if (token == null || token.isEmpty) {
        throw Exception('Please login again.');
      }

      response = await http.get(
        url,
        headers: {
          'Authorization': 'Bearer $token',
          'Content-Type': 'application/json',
        },
      );
    }

    if (response.statusCode == 200) {
      final data = jsonDecode(response.body);

      if (data is! Map || data['results'] is! List) {
        throw Exception('Invalid invoices response.');
      }

      return (data['results'] as List)
          .whereType<Map>()
          .map((item) => Map<String, dynamic>.from(item))
          .where((invoice) {
            final project = invoice['project'];

            final invoiceProjectId = project is Map
                ? int.tryParse(project['id']?.toString() ?? '')
                : int.tryParse(project?.toString() ?? '');

            return invoiceProjectId == projectId;
          })
          .toList();
    }

    throw Exception(_getApiError(response.body));
  }


  // GET PROJECT BILLING SUMMARY API
  Future<Map<String, dynamic>> getProjectBillingSummary(
    int projectId,
  ) async {
    var token = await TokenStorage.getAccessToken();

    if (token == null || token.isEmpty) {
      throw Exception('Please login again.');
    }

    final url = Uri.parse(
      '${ApiConstants.baseUrl}projects/$projectId/billing/summary/',
    );

    var response = await http.get(
      url,
      headers: {
        'Authorization': 'Bearer $token',
        'Content-Type': 'application/json',
      },
    );

    if (response.statusCode == 401) {
      final refreshed = await refreshAccessToken();

      if (!refreshed) {
        throw Exception('Session expired. Please login again.');
      }

      token = await TokenStorage.getAccessToken();

      if (token == null || token.isEmpty) {
        throw Exception('Please login again.');
      }

      response = await http.get(
        url,
        headers: {
          'Authorization': 'Bearer $token',
          'Content-Type': 'application/json',
        },
      );
    }

    if (response.statusCode == 200) {
      final data = jsonDecode(response.body);

      if (data is Map<String, dynamic>) {
        return data;
      }

      throw Exception('Invalid billing summary response.');
    }

    throw Exception(_getApiError(response.body));
  }


  // GET INVOICE DETAILS API
  Future<Map<String, dynamic>> getInvoiceDetails(
    int invoiceId,
  ) async {
    var token = await TokenStorage.getAccessToken();

    if (token == null || token.isEmpty) {
      throw Exception('Please login again.');
    }

    final url = Uri.parse(
      '${ApiConstants.baseUrl}invoices/$invoiceId/',
    );

    var response = await http.get(
      url,
      headers: {
        'Authorization': 'Bearer $token',
        'Content-Type': 'application/json',
      },
    );

    if (response.statusCode == 401) {
      final refreshed = await refreshAccessToken();

      if (!refreshed) {
        throw Exception('Session expired. Please login again.');
      }

      token = await TokenStorage.getAccessToken();

      if (token == null || token.isEmpty) {
        throw Exception('Please login again.');
      }

      response = await http.get(
        url,
        headers: {
          'Authorization': 'Bearer $token',
          'Content-Type': 'application/json',
        },
      );
    }

    if (response.statusCode == 200) {
      final data = jsonDecode(response.body);

      if (data is Map<String, dynamic>) {
        return data;
      }

      throw Exception('Invalid invoice details response.');
    }

    throw Exception(_getApiError(response.body));
  }


  // GET INVOICE PAYMENT HISTORY API
  Future<Map<String, dynamic>> getInvoicePaymentHistory(
    int invoiceId,
  ) async {
    var token = await TokenStorage.getAccessToken();

    if (token == null || token.isEmpty) {
      throw Exception('Please login again.');
    }

    final url = Uri.parse(
      '${ApiConstants.baseUrl}invoices/$invoiceId/payments/history/',
    );

    var response = await http.get(
      url,
      headers: {
        'Authorization': 'Bearer $token',
        'Content-Type': 'application/json',
      },
    );

    if (response.statusCode == 401) {
      final refreshed = await refreshAccessToken();

      if (!refreshed) {
        throw Exception('Session expired. Please login again.');
      }

      token = await TokenStorage.getAccessToken();

      if (token == null || token.isEmpty) {
        throw Exception('Please login again.');
      }

      response = await http.get(
        url,
        headers: {
          'Authorization': 'Bearer $token',
          'Content-Type': 'application/json',
        },
      );
    }

    if (response.statusCode == 200) {
      final data = jsonDecode(response.body);

      if (data is Map<String, dynamic>) {
        return data;
      }

      throw Exception('Invalid payment history response.');
    }

    throw Exception(_getApiError(response.body));
  }




  // DOWNLOAD INVOICE PDF API
  Future<String> downloadInvoicePdf(int invoiceId) async {
    var token = await TokenStorage.getAccessToken();

    if (token == null || token.isEmpty) {
      throw Exception('Please login again.');
    }

    final url = Uri.parse(
      '${ApiConstants.baseUrl}invoices/$invoiceId/pdf/',
    );

    var response = await http.get(
      url,
      headers: {
        'Authorization': 'Bearer $token',
      },
    );

    if (response.statusCode == 401) {
      final refreshed = await refreshAccessToken();

      if (!refreshed) {
        throw Exception('Session expired. Please login again.');
      }

      token = await TokenStorage.getAccessToken();

      if (token == null || token.isEmpty) {
        throw Exception('Please login again.');
      }

      response = await http.get(
        url,
        headers: {
          'Authorization': 'Bearer $token',
        },
      );
    }

    if (response.statusCode == 200) {
      final directory = await getApplicationDocumentsDirectory();

      final file = File(
        '${directory.path}/invoice_$invoiceId.pdf',
      );

      await file.writeAsBytes(response.bodyBytes);

      return file.path;
    }

    throw Exception(_getApiError(response.body));
  }



  // REQUEST PASSWORD RESET API
  Future<String> requestPasswordReset(String email) async {
    final url = Uri.parse(
      '${ApiConstants.baseUrl}auth/password-reset/',
    );

    final response = await http.post(
      url,
      headers: {
        'Content-Type': 'application/json',
      },
      body: jsonEncode({
        'email': email.trim(),
      }),
    );

    if (response.statusCode == 200) {
      final data = jsonDecode(response.body);

      return data['message']?.toString() ??
          'Password reset request submitted.';
    }

    throw Exception(_getApiError(response.body));
  }


  // API ERROR HANDLER
  String _getApiError(String responseBody) {
    try {
      final data = jsonDecode(responseBody);

      if (data is Map) {
        return data['error']?.toString() ??
            data['detail']?.toString() ??
            data['message']?.toString() ??
            'Something went wrong.';
      }
    } catch (_) {
      // Ignore JSON parsing errors.
    }

    return 'Something went wrong. Please try again.';
  }

  // REFRESH ACCESS TOKEN API
  Future<bool> refreshAccessToken() async {
    final refreshToken = await TokenStorage.getRefreshToken();

    if (refreshToken == null || refreshToken.isEmpty) {
      return false;
    }

    final response = await http.post(
      Uri.parse(ApiConstants.refresh),
      headers: {
        'Content-Type': 'application/json',
      },
      body: jsonEncode({
        'refresh': refreshToken,
      }),
    );

    if (response.statusCode == 200) {
      final data = jsonDecode(response.body);

      await TokenStorage.saveTokens(
        access: data['access'],
        refresh: data['refresh'] ?? refreshToken,
      );

      return true;
    }

    await TokenStorage.clearTokens();
    return false;
  }

  // LOGOUT
  Future<void> logout() async {
    final refreshToken = await TokenStorage.getRefreshToken();

    if (refreshToken != null && refreshToken.isNotEmpty) {
      try {
        await http.post(
          Uri.parse(
            '${ApiConstants.baseUrl}token/blacklist/',
          ),
          headers: {
            'Content-Type': 'application/json',
          },
          body: jsonEncode({
            'refresh': refreshToken,
          }),
        );
      } catch (_) {
        // Continue logout even if blacklist request fails
      }
    }

    await TokenStorage.clearTokens();
  }
}
