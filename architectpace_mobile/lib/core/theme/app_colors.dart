import 'package:flutter/material.dart';

/// ArchitectPACE colour system, built on a calm "deep ocean" blue palette.
///
/// The seven base swatches come straight from the brand palette. Every other
/// token is derived from them, and every previous name (olive, terracotta,
/// bronze, sage ...) is kept as an alias, so existing screens pick up the new
/// look without any code changes.
class AppColors {
  AppColors._();

  // ---------------------------------------------------------------------------
  // BASE PALETTE (the seven brand swatches)
  // ---------------------------------------------------------------------------
  static const Color navy = Color(0xFF001D39); //      001D39
  static const Color deepBlue = Color(0xFF0A4174); //   0A4174
  static const Color steelBlue = Color(0xFF49769F); //  49769F
  static const Color teal = Color(0xFF4E8EA2); //       4E8EA2
  static const Color seaBlue = Color(0xFF6EA2B3); //    6EA2B3
  static const Color skyBlue = Color(0xFF7BBDE8); //    7BBDE8
  static const Color paleBlue = Color(0xFFBDD8E9); //   BDD8E9

  // ---------------------------------------------------------------------------
  // BRAND ROLES
  // ---------------------------------------------------------------------------
  static const Color ink = navy; //                 app bar, headings
  static const Color primary = deepBlue; //         buttons, selected states
  static const Color primaryDark = Color(0xFF062F58);
  static const Color primaryLight = steelBlue;
  static const Color primaryTint = Color(0xFFE4EEF7);

  static const Color accent = teal; //              secondary highlights
  static const Color accentDark = Color(0xFF3A7284);
  static const Color accentTint = Color(0xFFE3F0F4);

  // ---------------------------------------------------------------------------
  // BACKGROUND & SURFACES
  // ---------------------------------------------------------------------------
  static const Color background = Color(0xFFF2F6FA);
  static const Color surface = Color(0xFFFFFFFF);
  static const Color surfaceMuted = Color(0xFFF8FAFC);
  static const Color sand = Color(0xFFE6EEF5); //   soft blue-grey fill

  // ---------------------------------------------------------------------------
  // TEXT
  // ---------------------------------------------------------------------------
  static const Color textPrimary = navy;
  static const Color textSecondary = Color(0xFF5E7389);
  static const Color textMuted = Color(0xFF8FA2B5);
  static const Color textWhite = Color(0xFFFFFFFF);

  // ---------------------------------------------------------------------------
  // BORDERS & ICONS
  // ---------------------------------------------------------------------------
  static const Color border = Color(0xFFDCE6EF);
  static const Color borderStrong = Color(0xFFC3D4E3);
  static const Color icon = steelBlue;

  // ---------------------------------------------------------------------------
  // STATUS
  // ---------------------------------------------------------------------------
  static const Color error = Color(0xFFC0453F);
  static const Color success = Color(0xFF2E8B6E);
  static const Color warning = Color(0xFFC98A1B);
  static const Color info = steelBlue;

  // Project statuses (single source of truth for chips, bars and charts)
  static const Color statusOngoing = teal;
  static const Color statusPlanning = textMuted;
  static const Color statusOnHold = warning;
  static const Color statusCompleted = success;

  // ---------------------------------------------------------------------------
  // LEGACY ALIASES (existing screens keep working, now in blue)
  // ---------------------------------------------------------------------------
  static const Color olive = primary;
  static const Color oliveDark = primaryDark;
  static const Color oliveLight = primaryLight;
  static const Color oliveTint = primaryTint;

  static const Color terracotta = accent;
  static const Color bronze = accent;
  static const Color bronzeDark = accentDark;
  static const Color bronzeTint = accentTint;

  static const Color charcoal = ink;
  static const Color sage = primary;

  // ---------------------------------------------------------------------------
  // GRADIENTS
  // ---------------------------------------------------------------------------
  static const LinearGradient oliveGradient = LinearGradient(
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
    colors: [deepBlue, navy],
  );

  static const LinearGradient primaryGradient = oliveGradient;

  static const LinearGradient inkGradient = LinearGradient(
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
    colors: [Color(0xFF0A2C4E), navy],
  );

  static const LinearGradient bronzeGradient = LinearGradient(
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
    colors: [teal, accentDark],
  );

  static const LinearGradient skyGradient = LinearGradient(
    begin: Alignment.topCenter,
    end: Alignment.bottomCenter,
    colors: [paleBlue, background],
  );

  // ---------------------------------------------------------------------------
  // SHADOWS (soft, navy-tinted, never harsh)
  // ---------------------------------------------------------------------------
  static const List<BoxShadow> cardShadow = [
    BoxShadow(
      color: Color(0x0F001D39),
      blurRadius: 16,
      offset: Offset(0, 4),
    ),
  ];

  static const List<BoxShadow> floatingShadow = [
    BoxShadow(
      color: Color(0x26001D39),
      blurRadius: 28,
      offset: Offset(0, 10),
    ),
    BoxShadow(
      color: Color(0x0A001D39),
      blurRadius: 6,
      offset: Offset(0, 2),
    ),
  ];

  // ---------------------------------------------------------------------------
  // HELPERS
  // ---------------------------------------------------------------------------

  /// Soft tinted background for icon tiles and chips.
  static Color tint(Color color, [double alpha = 0.12]) =>
      color.withValues(alpha: alpha);

  /// Colour for a project status string coming from the API.
  static Color forStatus(String? status) {
    switch (status) {
      case 'ongoing':
        return statusOngoing;
      case 'on_hold':
        return statusOnHold;
      case 'completed':
        return statusCompleted;
      case 'planning':
        return statusPlanning;
      default:
        return textSecondary;
    }
  }
}