import 'package:flutter/material.dart';
import '../auth/login_screen.dart';

class OnboardingScreen extends StatefulWidget {
  const OnboardingScreen({super.key});

  @override
  State<OnboardingScreen> createState() => _OnboardingScreenState();
}

class _OnboardingScreenState extends State<OnboardingScreen> {
  final PageController _pageController = PageController();

  int currentPage = 0;


final List<Map<String, dynamic>> pages = [
  {
    'image':
        'https://images.pexels.com/photos/6285159/pexels-photo-6285159.jpeg?auto=compress&cs=tinysrgb&w=1000',
    'title': 'Design Your Vision',
    'description':
        'Transform architectural ideas into well-planned projects with drawings, designs and smart project documentation.',
    'accent': 'primary',
  },
  {
    'image':
        'https://images.pexels.com/photos/30719069/pexels-photo-30719069.jpeg?auto=compress&cs=tinysrgb&w=1000',
    'title': 'Manage Every Project',
    'description':
        'Coordinate teams, manage construction stages, assign tasks and monitor project progress from one platform.',
    'accent': 'secondary',
  },
  {
    'image':
        'https://images.pexels.com/photos/8962800/pexels-photo-8962800.jpeg?auto=compress&cs=tinysrgb&w=1000',
    'title': 'Keep Clients Connected',
    'description':
        'Give clients a transparent project experience with progress updates, documents, photos and direct communication.',
    'accent': 'primary',
  },
];


  void nextPage() {
    if (currentPage < pages.length - 1) {
      _pageController.nextPage(
        duration: const Duration(milliseconds: 400),
        curve: Curves.easeInOut,
      );
    } else {
      Navigator.pushReplacement(
        context,
        MaterialPageRoute(
          builder: (context) => const LoginScreen(),
        ),
      );
    }
  }


  void skipPages() {
    Navigator.pushReplacement(
      context,
      MaterialPageRoute(
        builder: (context) => const LoginScreen(),
      ),
    );
  }


  @override
  void dispose() {
    _pageController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colorScheme = theme.colorScheme;

    return Scaffold(
      backgroundColor: theme.scaffoldBackgroundColor,
      body: SafeArea(
        child: Column(
          children: [
            Align(
              alignment: Alignment.centerRight,
              child: currentPage == pages.length - 1
                  ? const SizedBox(height: 48)
                  : TextButton(
                      onPressed: skipPages,
                      child: const Text('Skip'),
                    ),
            ),

            Expanded(
              child: PageView.builder(
                controller: _pageController,
                itemCount: pages.length,
                onPageChanged: (index) {
                  setState(() {
                    currentPage = index;
                  });
                },
                itemBuilder: (context, index) {
                  final page = pages[index];

                  final bool isSecondary =
                      page['accent'] == 'secondary';

                  final accentColor = isSecondary
                      ? colorScheme.secondary
                      : colorScheme.primary;

                  return Padding(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 30,
                    ),
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        Container(
                          width: 210,
                          height: 210,
                          decoration: BoxDecoration(
                            color: accentColor.withValues(alpha: 0.10),
                            borderRadius: BorderRadius.circular(35),
                          ),


                              child: ClipRRect(
                                borderRadius: BorderRadius.circular(24),
                                child: Image.network(
                                  page['image'] as String,
                                  width: 280,
                                  height: 210,
                                  fit: BoxFit.cover,
                                  loadingBuilder: (context, child, progress) {
                                    if (progress == null) return child;

                                    return SizedBox(
                                      width: 280,
                                      height: 210,
                                      child: Center(
                                        child: CircularProgressIndicator(
                                          color: accentColor,
                                        ),
                                      ),
                                    );
                                  },
                                  errorBuilder: (context, error, stackTrace) {
                                    return SizedBox(
                                      width: 280,
                                      height: 210,
                                      child: Icon(
                                        Icons.image_not_supported_outlined,
                                        size: 60,
                                        color: accentColor,
                                      ),
                                    );
                                  },
                                ),
                              ),


                        ),

                        const SizedBox(height: 55),

                        Text(
                          page['title'] as String,
                          textAlign: TextAlign.center,
                          style: theme.textTheme.headlineSmall?.copyWith(
                            fontSize: 25,
                            fontWeight: FontWeight.bold,
                            color: colorScheme.onSurface,
                          ),
                        ),

                        const SizedBox(height: 18),

                        Text(
                          page['description'] as String,
                          textAlign: TextAlign.center,
                          style: theme.textTheme.bodyMedium?.copyWith(
                            fontSize: 15,
                            height: 1.7,
                            color: colorScheme.onSurfaceVariant,
                          ),
                        ),
                      ],
                    ),
                  );
                },
              ),
            ),

            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: List.generate(
                pages.length,
                (index) => AnimatedContainer(
                  duration: const Duration(milliseconds: 250),
                  margin: const EdgeInsets.symmetric(horizontal: 4),
                  width: currentPage == index ? 25 : 8,
                  height: 8,
                  decoration: BoxDecoration(
                    color: currentPage == index
                        ? colorScheme.primary
                        : colorScheme.outlineVariant,
                    borderRadius: BorderRadius.circular(10),
                  ),
                ),
              ),
            ),

            const SizedBox(height: 35),

            Padding(
              padding: const EdgeInsets.fromLTRB(28, 0, 28, 25),
              child: SizedBox(
                width: double.infinity,
                height: 52,
                child: ElevatedButton(
                  onPressed: nextPage,

                    child: Text(
                      currentPage == pages.length - 1
                          ? 'Get Started'
                          : 'Next',
                      style: theme.textTheme.labelLarge?.copyWith(
                        fontSize: 16,
                        fontWeight: FontWeight.w600,
                        color: const Color.fromARGB(255, 211, 211, 211),
                      ),
                    ),

                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
