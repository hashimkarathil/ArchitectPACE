class ApiConstants {
  static const String baseUrl = 'http://192.168.1.11:8000/api/';

  static const String login = '${baseUrl}token/';
  static const String refresh = '${baseUrl}token/refresh/';
  static const String profile = '${baseUrl}profile/';
  static const String rolesPermissions = '${baseUrl}roles-permissions/';

  static const String projects = '${baseUrl}projects/';
}