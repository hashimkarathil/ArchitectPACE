
import 'package:flutter/material.dart';

import '../../../core/theme/app_colors.dart';
import '../../../services/auth_service.dart';
import '../../auth/login_screen.dart';

class ClientProfileScreen extends StatefulWidget {
  final Map<String, dynamic> profile;

  const ClientProfileScreen({
    super.key,
    required this.profile,
  });

  @override
  State<ClientProfileScreen> createState() =>
      _ClientProfileScreenState();
}

class _ClientProfileScreenState
    extends State<ClientProfileScreen> {

  final AuthService _authService = AuthService();

  String? photoUrl;
  bool isPhotoLoading = true;
  bool isLoggingOut = false;

  @override
  void initState() {
    super.initState();
    _loadProfilePhoto();
  }

  // GET CLIENT PROFILE PHOTO API
  Future<void> _loadProfilePhoto() async {
    try {
      final photo = await _authService.getClientProfilePhoto();

      if (!mounted) return;

      setState(() {
        photoUrl = photo;
        isPhotoLoading = false;
      });
    } catch (e) {
      debugPrint('CLIENT PROFILE PHOTO ERROR: $e');

      if (!mounted) return;

      setState(() {
        photoUrl = null;
        isPhotoLoading = false;
      });
    }
  }

  String _getValue(String key) {
    final value = widget.profile[key];

    if (value == null || value.toString().trim().isEmpty) {
      return 'Not available';
    }

    return value.toString();
  }

  String _formatDate(dynamic value) {
    if (value == null || value.toString().isEmpty) {
      return 'Not available';
    }

    try {
      final date = DateTime.parse(value.toString()).toLocal();

      const months = [
        'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
        'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'
      ];

      return '${date.day.toString().padLeft(2, '0')} '
          '${months[date.month - 1]} ${date.year}';
    } catch (_) {
      return value.toString();
    }
  }

  // LOGOUT CONFIRMATION
  Future<void> _confirmLogout() async {
    final confirm = await showDialog<bool>(
      context: context,
      builder: (dialogContext) {
        return AlertDialog(
          title: const Text('Logout'),
          content: const Text(
            'Are you sure you want to logout '
            'from your ArchitectPACE account?',
          ),
          actions: [
            TextButton(
              onPressed: () {
                Navigator.pop(dialogContext, false);
              },
              child: const Text('Cancel'),
            ),
            ElevatedButton.icon(
              onPressed: () {
                Navigator.pop(dialogContext, true);
              },
              icon: const Icon(Icons.logout, size: 18),
              label: const Text('Logout'),
              style: ElevatedButton.styleFrom(
                backgroundColor: AppColors.error,
                foregroundColor: Colors.white,
              ),
            ),
          ],
        );
      },
    );

    if (confirm == true) {
      await _logout();
    }
  }

  // LOGOUT
  Future<void> _logout() async {
    if (isLoggingOut) return;

    setState(() {
      isLoggingOut = true;
    });

    try {
      await _authService.logout();

      if (!mounted) return;

      Navigator.of(context).pushAndRemoveUntil(
        MaterialPageRoute(
          builder: (_) => const LoginScreen(),
        ),
        (route) => false,
      );
    } catch (e) {
      debugPrint('LOGOUT ERROR: $e');

      if (!mounted) return;

      setState(() {
        isLoggingOut = false;
      });

      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Unable to logout. Please try again.'),
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final firstName = _getValue('first_name');
    final lastName = _getValue('last_name');

    final name = [
      if (firstName != 'Not available') firstName,
      if (lastName != 'Not available') lastName,
    ].join(' ');

    final email = _getValue('email');
    final username = _getValue('username');

    final initials = name.isEmpty
        ? 'C'
        : name[0].toUpperCase();

    final roles = widget.profile['roles'];

    final roleText = roles is List
        ? roles.join(', ')
        : 'Client';

    return Scaffold(
      backgroundColor: AppColors.background,

      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.fromLTRB(20, 20, 20, 30),
          children: [

            // PAGE TITLE
            const Text(
              'My Profile',
              style: TextStyle(
                fontSize: 26,
                fontWeight: FontWeight.w700,
                color: AppColors.ink,
              ),
            ),

            const SizedBox(height: 6),

            const Text(
              'Manage your personal information and account details.',
              style: TextStyle(
                fontSize: 13,
                color: AppColors.textSecondary,
              ),
            ),

            const SizedBox(height: 26),

            // PROFILE HEADER
            Container(
              padding: const EdgeInsets.all(20),
              decoration: BoxDecoration(
                color: AppColors.surface,
                borderRadius: BorderRadius.circular(16),
                border: Border.all(
                  color: AppColors.border,
                ),
              ),
              child: Column(
                children: [

                  Container(
                    width: 100,
                    height: 100,
                    decoration: BoxDecoration(
                      shape: BoxShape.circle,
                      color: AppColors.primaryTint,
                      border: Border.all(
                        color: AppColors.border,
                        width: 3,
                      ),
                    ),
                    child: ClipOval(
                      child: _buildProfilePhoto(initials),
                    ),
                  ),

                  const SizedBox(height: 16),

                  Text(
                    name.isEmpty ? 'Client' : name,
                    style: const TextStyle(
                      fontSize: 22,
                      fontWeight: FontWeight.w700,
                      color: AppColors.ink,
                    ),
                  ),

                  const SizedBox(height: 6),

                  Text(
                    email,
                    style: const TextStyle(
                      fontSize: 13,
                      color: AppColors.textSecondary,
                    ),
                  ),

                  const SizedBox(height: 14),

                  Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 14,
                      vertical: 7,
                    ),
                    decoration: BoxDecoration(
                      color: Colors.green.withValues(alpha: 0.10),
                      borderRadius: BorderRadius.circular(30),
                    ),
                    child: const Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(
                          Icons.verified,
                          color: Colors.green,
                          size: 16,
                        ),
                        SizedBox(width: 6),
                        Text(
                          'Active Client',
                          style: TextStyle(
                            color: Colors.green,
                            fontWeight: FontWeight.w600,
                            fontSize: 12,
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),

            const SizedBox(height: 28),

            // PERSONAL INFORMATION
            _sectionTitle(
              'Personal Information',
              'Your registered personal details',
              Icons.person_outline,
            ),

            _profileRow('First Name', firstName),
            _profileRow('Last Name', lastName),
            _profileRow('Email Address', email),
            _profileRow('Username', username),
            _profileRow('Phone', _getValue('phone')),
            _profileRow('Role', roleText),

            const SizedBox(height: 24),

            // ACCOUNT ACTIVITY
            _sectionTitle(
              'Account Activity',
              'Your account activity information',
              Icons.timeline,
            ),

            _profileRow(
              'Member Since',
              _formatDate(
                widget.profile['date_joined'] ??
                widget.profile['created_at'],
              ),
            ),

            _profileRow(
              'Last Login',
              _formatDate(
                widget.profile['last_login'],
              ),
            ),

            _profileRow(
              'Account Status',
              _getValue('account_status'),
            ),

            const SizedBox(height: 24),

            // ACCOUNT SETTINGS
            _sectionTitle(
              'Account Settings',
              'Important account information',
              Icons.settings_outlined,
            ),

            _expandableSection(
              icon: Icons.shield_outlined,
              title: 'Account Security',
              subtitle: 'Keep your account secure',
              content:
                  'Your account is protected by your login credentials. '
                  'Never share your password with anyone.',
            ),

            _expandableSection(
              icon: Icons.manage_accounts_outlined,
              title: 'Account Settings',
              subtitle: 'Your account preferences',
              content:
                  'Your registered account information is managed '
                  'by your project administrator. '
                  'Contact your administrator if any information '
                  'needs to be corrected.',
            ),

            _menuTile(
              icon: Icons.description_outlined,
              title: 'Terms & Conditions',
              subtitle: 'Read the terms of using ArchitectPACE',
              onTap: _openTerms,
            ),

            _expandableSection(
              icon: Icons.info_outline,
              title: 'About ArchitectPACE',
              subtitle: 'About your project management portal',
              content:
                  'ArchitectPACE is your project management portal. '
                  'Stay connected with your project team and follow '
                  'your project progress from one place.\n\n'
                  '• Project progress updates\n'
                  '• Project documents and media\n'
                  '• Invoices and payment history\n'
                  '• Communication with your team',
            ),

            _expandableSection(
              icon: Icons.support_agent,
              title: 'Need Assistance?',
              subtitle: 'We are here to help',
              content:
                  'If your registered information needs to be corrected '
                  'or you need assistance with your account, '
                  'please contact your project administrator.',
            ),

            const SizedBox(height: 28),

            // LOGOUT BUTTON
            SizedBox(
              height: 52,
              child: OutlinedButton.icon(
                onPressed: isLoggingOut ? null : _confirmLogout,
                icon: isLoggingOut
                    ? const SizedBox(
                        width: 18,
                        height: 18,
                        child: CircularProgressIndicator(
                          strokeWidth: 2,
                        ),
                      )
                    : const Icon(Icons.logout),
                label: Text(
                  isLoggingOut ? 'Logging out...' : 'Logout',
                ),
                style: OutlinedButton.styleFrom(
                  foregroundColor: AppColors.error,
                  side: BorderSide(
                    color: AppColors.error.withValues(alpha: 0.5),
                  ),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                  ),
                ),
              ),
            ),

            const SizedBox(height: 20),

            const Center(
              child: Text(
                'ARCHITECTPACE • PROJECT MANAGEMENT',
                style: TextStyle(
                  fontSize: 10,
                  letterSpacing: 1.1,
                  color: AppColors.textSecondary,
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  // PROFILE PHOTO
  Widget _buildProfilePhoto(String initials) {
    if (isPhotoLoading) {
      return const Center(
        child: CircularProgressIndicator(
          strokeWidth: 2,
          color: AppColors.primary,
        ),
      );
    }

    if (photoUrl == null || photoUrl!.isEmpty) {
      return _buildInitials(initials);
    }

    return Image.network(
      photoUrl!,
      width: 100,
      height: 100,
      fit: BoxFit.cover,
      errorBuilder: (context, error, stackTrace) {
        return _buildInitials(initials);
      },
    );
  }

  Widget _buildInitials(String initials) {
    return Center(
      child: Text(
        initials,
        style: const TextStyle(
          fontSize: 34,
          color: AppColors.primary,
          fontWeight: FontWeight.w700,
        ),
      ),
    );
  }

  // SECTION TITLE
  Widget _sectionTitle(
    String title,
    String subtitle,
    IconData icon,
  ) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 14),
      child: Row(
        children: [
          Icon(
            icon,
            color: AppColors.primary,
            size: 22,
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  title,
                  style: const TextStyle(
                    fontSize: 17,
                    fontWeight: FontWeight.w700,
                    color: AppColors.ink,
                  ),
                ),
                const SizedBox(height: 3),
                Text(
                  subtitle,
                  style: const TextStyle(
                    fontSize: 12,
                    color: AppColors.textSecondary,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  // PROFILE ROW
  Widget _profileRow(String title, String value) {
    return Container(
      margin: const EdgeInsets.only(bottom: 10),
      padding: const EdgeInsets.all(15),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(
          color: AppColors.border,
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            title,
            style: const TextStyle(
              fontSize: 12,
              color: AppColors.textSecondary,
            ),
          ),
          const SizedBox(height: 6),
          Text(
            value,
            style: const TextStyle(
              fontSize: 14,
              fontWeight: FontWeight.w600,
              color: AppColors.ink,
            ),
          ),
        ],
      ),
    );
  }

  // EXPANDABLE SECTION
  Widget _expandableSection({
    required IconData icon,
    required String title,
    required String subtitle,
    required String content,
  }) {
    return Container(
      margin: const EdgeInsets.only(bottom: 10),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(
          color: AppColors.border,
        ),
      ),
      child: ExpansionTile(
        leading: Icon(
          icon,
          color: AppColors.primary,
        ),
        title: Text(
          title,
          style: const TextStyle(
            fontSize: 14,
            fontWeight: FontWeight.w600,
            color: AppColors.ink,
          ),
        ),
        subtitle: Text(
          subtitle,
          style: const TextStyle(
            fontSize: 11,
            color: AppColors.textSecondary,
          ),
        ),
        childrenPadding: const EdgeInsets.fromLTRB(
          16, 0, 16, 16,
        ),
        children: [
          Align(
            alignment: Alignment.centerLeft,
            child: Text(
              content,
              style: const TextStyle(
                fontSize: 13,
                height: 1.6,
                color: AppColors.textSecondary,
              ),
            ),
          ),
        ],
      ),
    );
  }

  // MENU TILE
  Widget _menuTile({
    required IconData icon,
    required String title,
    required String subtitle,
    required VoidCallback onTap,
  }) {
    return Container(
      margin: const EdgeInsets.only(bottom: 10),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(
          color: AppColors.border,
        ),
      ),
      child: ListTile(
        leading: Icon(
          icon,
          color: AppColors.primary,
        ),
        title: Text(
          title,
          style: const TextStyle(
            fontSize: 14,
            fontWeight: FontWeight.w600,
            color: AppColors.ink,
          ),
        ),
        subtitle: Text(
          subtitle,
          style: const TextStyle(fontSize: 11),
        ),
        trailing: const Icon(
          Icons.chevron_right,
        ),
        onTap: onTap,
      ),
    );
  }

  // TERMS & CONDITIONS PAGE
  void _openTerms() {
    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (_) => const ClientTermsScreen(),
      ),
    );
  }
}

// TERMS & CONDITIONS SCREEN
class ClientTermsScreen extends StatelessWidget {
  const ClientTermsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppColors.background,
      appBar: AppBar(
        title: const Text('Terms & Conditions'),
        backgroundColor: AppColors.background,
        foregroundColor: AppColors.ink,
        elevation: 0,
      ),
      body: const SafeArea(
        child: SingleChildScrollView(
          padding: EdgeInsets.all(24),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'ArchitectPACE Terms & Conditions',
                style: TextStyle(
                  fontSize: 21,
                  fontWeight: FontWeight.w700,
                  color: AppColors.ink,
                ),
              ),
              SizedBox(height: 18),
              Text(
                '1. Account Access\n\n'
                'Your ArchitectPACE account is provided for '
                'accessing your assigned project information.\n\n'
                '2. Account Security\n\n'
                'You are responsible for keeping your login '
                'credentials confidential.\n\n'
                '3. Project Information\n\n'
                'Project progress, documents, media and other '
                'information are provided through the portal '
                'by the authorized project team.\n\n'
                '4. Communication\n\n'
                'Use the project communication features '
                'for communication with your project team.\n\n'
                '5. Account Assistance\n\n'
                'Contact your project administrator if you need '
                'help with your account or registered information.',
                style: TextStyle(
                  fontSize: 14,
                  height: 1.7,
                  color: AppColors.textSecondary,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
