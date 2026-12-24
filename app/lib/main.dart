
import 'package:flutter/material.dart';
import 'services/pandemi_api.dart';
import 'pages/xai_sayfasi.dart';
import 'package:webview_flutter/webview_flutter.dart';
import 'package:url_launcher/url_launcher.dart'; // ← YENİ EKLEME!

// global API nesne
final pandemiApi = PandemiApi();

void main() {
  runApp(const PandemiApp());
}

class PandemiApp extends StatelessWidget {
  const PandemiApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'COVID-19 Pandemi Simülasyonu',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        useMaterial3: true,
        brightness: Brightness.light,
        colorScheme: ColorScheme.fromSeed(
          seedColor: const Color(0xFF2196F3),
          brightness: Brightness.light,
        ),

        cardTheme: const CardThemeData(
          elevation: 2,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.all(Radius.circular(16)),
          ),
        ),

        elevatedButtonTheme: ElevatedButtonThemeData(
          style: ElevatedButton.styleFrom(
            elevation: 2,
            padding: const EdgeInsets.symmetric(horizontal: 32, vertical: 16),
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(12),
            ),
          ),
        ),
      ),
      home: const AnaMenuEkrani(),
    );
  }
}

/// ---------------------------------------------------------------------------
/// ana menüdür.
/// ---------------------------------------------------------------------------
class AnaMenuEkrani extends StatelessWidget {
  const AnaMenuEkrani({super.key});

  void _goTo(BuildContext context, Widget page) {
    Navigator.of(context).push(
      MaterialPageRoute(builder: (_) => page),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Container(
        decoration: BoxDecoration(
          gradient: LinearGradient(
            begin: Alignment.topLeft,
            end: Alignment.bottomRight,
            colors: [
              Colors.blue.shade50,
              Colors.purple.shade50,
            ],
          ),
        ),
        child: SafeArea(
          child: Column(
            children: [

              Padding(
                padding: const EdgeInsets.all(24),
                child: Column(
                  children: [
                    Container(
                      padding: const EdgeInsets.all(16),
                      decoration: BoxDecoration(
                        color: Colors.white,
                        shape: BoxShape.circle,
                        boxShadow: [
                          BoxShadow(
                            color: Colors.blue.withOpacity(0.2),
                            blurRadius: 20,
                            spreadRadius: 5,
                          ),
                        ],
                      ),
                      child: const Icon(
                        Icons.coronavirus,
                        size: 48,
                        color: Color(0xFF2196F3),
                      ),
                    ),
                    const SizedBox(height: 16),
                    const Text(
                      'COVID-19',
                      style: TextStyle(
                        fontSize: 32,
                        fontWeight: FontWeight.bold,
                        color: Color(0xFF1976D2),
                      ),
                    ),
                    const Text(
                      'Pandemi Simülasyonu & AI Analizi',
                      style: TextStyle(
                        fontSize: 14,
                        color: Colors.grey,
                        fontWeight: FontWeight.w500,
                      ),
                    ),
                  ],
                ),
              ),


              Expanded(
                child: ListView(
                  padding: const EdgeInsets.all(16),
                  children: [
                    ModernMenuCard(
                      title: 'Veri Analizi',
                      description: 'Veri seti istatistikleri ve ölüm oranı',
                      icon: Icons.analytics,
                      gradient: const LinearGradient(
                        colors: [Color(0xFF6366F1), Color(0xFF8B5CF6)],
                      ),
                      onTap: () => _goTo(context, const VeriAnaliziSayfasi()),
                    ),
                    const SizedBox(height: 12),

                    ModernMenuCard(
                      title: 'AI Simülasyonu',
                      description: '4711 kişilik animasyonlu yayılım',
                      icon: Icons.play_circle_filled,
                      gradient: const LinearGradient(
                        colors: [Color(0xFF10B981), Color(0xFF14B8A6)],
                      ),
                      onTap: () => _goTo(context, const SimulasyonSayfasi()),
                    ),
                    const SizedBox(height: 12),

                    ModernMenuCard(
                      title: 'XAI Analizi',
                      description: 'SHAP + LIME açıklanabilir AI',
                      icon: Icons.insights,
                      gradient: const LinearGradient(
                        colors: [Color(0xFFF59E0B), Color(0xFFEF4444)],
                      ),
                      onTap: () => _goTo(context, const XaiSayfasi()),
                    ),
                    const SizedBox(height: 12),

                    ModernMenuCard(
                      title: 'Sistem Kontrol',
                      description: 'Veri dosyaları ve model durumu',
                      icon: Icons.settings_suggest,
                      gradient: const LinearGradient(
                        colors: [Color(0xFF64748B), Color(0xFF475569)],
                      ),
                      onTap: () => _goTo(context, const SistemKontrolSayfasi()),
                    ),
                  ],
                ),
              ),

              // Footer
              Padding(
                padding: const EdgeInsets.all(16),
                child: Text(
                  'v1.0.0 • Developed with Flutter',
                  style: TextStyle(
                    fontSize: 12,
                    color: Colors.grey.shade600,
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

/// Card Widgetları
class ModernMenuCard extends StatelessWidget {
  final String title;
  final String description;
  final IconData icon;
  final Gradient gradient;
  final VoidCallback onTap;

  const ModernMenuCard({
    super.key,
    required this.title,
    required this.description,
    required this.icon,
    required this.gradient,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(16),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.1),
            blurRadius: 10,
            offset: const Offset(0, 4),
          ),
        ],
      ),
      child: Material(
        color: Colors.transparent,
        child: InkWell(
          onTap: onTap,
          borderRadius: BorderRadius.circular(16),
          child: Container(
            padding: const EdgeInsets.all(20),
            decoration: BoxDecoration(
              gradient: gradient,
              borderRadius: BorderRadius.circular(16),
            ),
            child: Row(
              children: [
                Container(
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: Colors.white.withOpacity(0.2),
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: Icon(
                    icon,
                    size: 32,
                    color: Colors.white,
                  ),
                ),
                const SizedBox(width: 16),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        title,
                        style: const TextStyle(
                          fontSize: 18,
                          fontWeight: FontWeight.bold,
                          color: Colors.white,
                        ),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        description,
                        style: TextStyle(
                          fontSize: 13,
                          color: Colors.white.withOpacity(0.9),
                        ),
                      ),
                    ],
                  ),
                ),
                const Icon(
                  Icons.arrow_forward_ios,
                  color: Colors.white,
                  size: 20,
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

/// ---------------------------------------------------------------------------
/// 1) veri analizi buton1
/// ---------------------------------------------------------------------------
class VeriAnaliziSayfasi extends StatefulWidget {
  const VeriAnaliziSayfasi({super.key});

  @override
  State<VeriAnaliziSayfasi> createState() => _VeriAnaliziSayfasiState();
}

class _VeriAnaliziSayfasiState extends State<VeriAnaliziSayfasi> {
  bool _loading = true;
  String? _error;
  Map<String, dynamic>? _data;

  @override
  void initState() {
    super.initState();
    _loadAnalyze();
  }

  Future<void> _loadAnalyze() async {
    if (!mounted) return;

    setState(() {
      _loading = true;
      _error = null;
    });

    try {
      final result = await pandemiApi.analyze();
      if (!mounted) return;

      setState(() {
        _data = result;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;

      setState(() {
        _error = e.toString();
        _loading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.grey.shade50,
      appBar: AppBar(
        title: const Text('Veri Analizi'),
        backgroundColor: const Color(0xFF6366F1),
        foregroundColor: Colors.white,
        actions: [
          IconButton(
            onPressed: _loadAnalyze,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _error != null
          ? Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            const Icon(Icons.error_outline, size: 64, color: Colors.red),
            const SizedBox(height: 16),
            Text('Hata: $_error'),
          ],
        ),
      )
          : _buildContent(),
    );
  }

  Widget _buildContent() {
    final toplamKisi = _data!['total_rows'] ?? 0;
    final sutunSayisi = _data!['total_cols'] ?? 0;
    final olumOraniHam = (_data!['death_rate'] ?? 0.0) as num;
    final olumOraniYuzde = (olumOraniHam * 100).toStringAsFixed(2);

    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'Genel İstatistikler',
            style: TextStyle(
              fontSize: 24,
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 16),

          StatCard(
            icon: Icons.people,
            title: 'Toplam Kişi',
            value: toplamKisi.toString(),
            color: const Color(0xFF6366F1),
          ),
          const SizedBox(height: 12),

          StatCard(
            icon: Icons.table_chart,
            title: 'Sütun Sayısı',
            value: sutunSayisi.toString(),
            color: const Color(0xFF8B5CF6),
          ),
          const SizedBox(height: 12),

          StatCard(
            icon: Icons.coronavirus,
            title: 'Ölüm Oranı',
            value: '%$olumOraniYuzde',
            color: const Color(0xFFEF4444),
          ),

          const SizedBox(height: 24),
          Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: Colors.blue.shade50,
              borderRadius: BorderRadius.circular(12),
            ),
            child: Row(
              children: [
                const Icon(Icons.info_outline, color: Color(0xFF2196F3)),
                const SizedBox(width: 12),
                Expanded(
                  child: Text(
                    'Bu istatistikler Python backend\'inden canlı olarak çekilmektedir.',
                    style: TextStyle(fontSize: 13, color: Colors.grey.shade700),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class StatCard extends StatelessWidget {
  final IconData icon;
  final String title;
  final String value;
  final Color color;

  const StatCard({
    super.key,
    required this.icon,
    required this.title,
    required this.value,
    required this.color,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.05),
            blurRadius: 10,
            offset: const Offset(0, 2),
          ),
        ],
      ),
      child: Row(
        children: [
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: color.withOpacity(0.1),
              borderRadius: BorderRadius.circular(12),
            ),
            child: Icon(icon, size: 32, color: color),
          ),
          const SizedBox(width: 16),
          Expanded(
            child: Text(
              title,
              style: const TextStyle(
                fontSize: 16,
                fontWeight: FontWeight.w600,
              ),
            ),
          ),
          Text(
            value,
            style: TextStyle(
              fontSize: 24,
              fontWeight: FontWeight.bold,
              color: color,
            ),
          ),
        ],
      ),
    );
  }
}

/// ---------------------------------------------------------------------------
/// 2) AI sim- webview
/// ---------------------------------------------------------------------------
class SimulasyonSayfasi extends StatefulWidget {
  const SimulasyonSayfasi({super.key});

  @override
  State<SimulasyonSayfasi> createState() => _SimulasyonSayfasiState();
}

class _SimulasyonSayfasiState extends State<SimulasyonSayfasi> {
  static const String _baseUrl = 'http://172.20.10.2:8000';
  bool _isLoading = false;
  String? _message;
  String? _simulationUrl;


  Future<void> _openInBrowser() async {
    final url = Uri.parse('$_baseUrl/static/simulation.html');

    try {
      if (await canLaunchUrl(url)) {
        await launchUrl(url, mode: LaunchMode.externalApplication);

        if (!mounted) return;
        setState(() {
          _message = '✅ Simülasyon tarayıcıda açıldı!';
        });
      } else {
        if (!mounted) return;
        setState(() {
          _message = '❌ Tarayıcı açılamadı';
        });
      }
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _message = '❌ Hata: $e';
      });
    }
  }

  Future<void> _startSimulation() async {
    setState(() {
      _isLoading = true;
      _message = '⏳ Simülasyon başlatılıyor...';
      _simulationUrl = null;
    });

    try {
      // Sim başlatan metot
      await pandemiApi.runSimulation();

      if (!mounted) return;

      setState(() {
        _message = '⏳ Simülasyon oluşturuluyor... (30 saniye bekleyin)';
      });

      // 30 sn bekle
      await Future.delayed(const Duration(seconds: 30));

      if (!mounted) return;


      final htmlUrl = '$_baseUrl/simulasyon/html';

      setState(() {
        _simulationUrl = htmlUrl;
        _message = '✅ Simülasyon hazır!';
      });
    } catch (e) {
      if (!mounted) return;

      setState(() {
        _message = '❌ Hata: $e';
      });
    } finally {
      if (!mounted) return;

      setState(() {
        _isLoading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.grey.shade50,
      appBar: AppBar(
        title: const Text('COVID-19 Simülasyonu'),
        backgroundColor: const Color(0xFFEF4444),
        foregroundColor: Colors.white,
      ),
      body: _simulationUrl == null
          ? _buildStartScreen()
          : _SimulationWebView(url: _simulationUrl!),
    );
  }

  Widget _buildStartScreen() {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          const SizedBox(height: 40),
          Container(
            padding: const EdgeInsets.all(24),
            decoration: BoxDecoration(
              gradient: const LinearGradient(
                colors: [Color(0xFFEF4444), Color(0xFFF59E0B)],
              ),
              borderRadius: BorderRadius.circular(16),
              boxShadow: [
                BoxShadow(
                  color: Colors.red.withOpacity(0.3),
                  blurRadius: 10,
                  offset: const Offset(0, 4),
                ),
              ],
            ),
            child: Column(
              children: [
                Container(
                  padding: const EdgeInsets.all(20),
                  decoration: BoxDecoration(
                    color: Colors.white.withOpacity(0.2),
                    shape: BoxShape.circle,
                  ),
                  child: const Icon(
                    Icons.coronavirus,
                    size: 64,
                    color: Colors.white,
                  ),
                ),
                const SizedBox(height: 16),
                const Text(
                  'COVID-19 Simülasyonu',
                  textAlign: TextAlign.center,
                  style: TextStyle(
                    fontSize: 24,
                    fontWeight: FontWeight.bold,
                    color: Colors.white,
                  ),
                ),
                const SizedBox(height: 12),
                const Text(
                  '🦠 4711 kişi ile gerçekçi simülasyon\n'
                      '🏥 Hastaneler ve sağlık çalışanları\n'
                      '📊 Gerçek zamanlı istatistikler\n'
                      '🗺️ Türkiye haritası üzerinde',
                  textAlign: TextAlign.center,
                  style: TextStyle(
                    fontSize: 14,
                    color: Colors.white,
                    height: 1.5,
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 32),


          if (!_isLoading) ...[
            // Sim başlt buton
            SizedBox(
              width: double.infinity,
              height: 56,
              child: ElevatedButton.icon(
                onPressed: _startSimulation,
                icon: const Icon(Icons.play_circle, size: 32),
                label: const Text(
                  'Simülasyonu Başlat',
                  style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
                ),
                style: ElevatedButton.styleFrom(
                  backgroundColor: const Color(0xFFEF4444),
                  foregroundColor: Colors.white,
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                  ),
                ),
              ),
            ),
            const SizedBox(height: 12),

            // Tarayıcı ac
            SizedBox(
              width: double.infinity,
              height: 56,
              child: ElevatedButton.icon(
                onPressed: _openInBrowser,
                icon: const Icon(Icons.open_in_browser, size: 28),
                label: const Text(
                  'Tarayıcıda Aç',
                  style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
                ),
                style: ElevatedButton.styleFrom(
                  backgroundColor: const Color(0xFF2196F3),
                  foregroundColor: Colors.white,
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                  ),
                ),
              ),
            ),
          ],

          if (_isLoading) const CircularProgressIndicator(),

          if (_message != null) ...[
            const SizedBox(height: 16),
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: _message!.contains('✅')
                    ? Colors.green.shade50
                    : _message!.contains('⏳')
                    ? Colors.blue.shade50
                    : Colors.red.shade50,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(
                  color: _message!.contains('✅')
                      ? Colors.green
                      : _message!.contains('⏳')
                      ? Colors.blue
                      : Colors.red,
                  width: 2,
                ),
              ),
              child: Row(
                children: [
                  Icon(
                    _message!.contains('✅')
                        ? Icons.check_circle
                        : _message!.contains('⏳')
                        ? Icons.hourglass_empty
                        : Icons.error,
                    color: _message!.contains('✅')
                        ? Colors.green
                        : _message!.contains('⏳')
                        ? Colors.blue
                        : Colors.red,
                  ),
                  const SizedBox(width: 12),
                  Expanded(child: Text(_message!)),
                ],
              ),
            ),
          ],
        ],
      ),
    );
  }
}


class _SimulationWebView extends StatefulWidget {
  final String url;
  const _SimulationWebView({required this.url});

  @override
  State<_SimulationWebView> createState() => _SimulationWebViewState();
}

class _SimulationWebViewState extends State<_SimulationWebView> {
  late final WebViewController _controller;
  bool _isLoading = true;

  @override
  void initState() {
    super.initState();
    _controller = WebViewController()
      ..setJavaScriptMode(JavaScriptMode.unrestricted)
      ..setBackgroundColor(Colors.white)
      ..enableZoom(true)
      ..setNavigationDelegate(
        NavigationDelegate(
          onPageStarted: (_) {
            if (mounted) setState(() => _isLoading = true);
          },
          onPageFinished: (_) {
            if (mounted) {
              setState(() => _isLoading = false);
              // ← YENİ: Viewport ayarla
              _controller.runJavaScript('''
              var meta = document.createElement('meta');
              meta.name = 'viewport';
              meta.content = 'width=device-width, initial-scale=1.0, maximum-scale=5.0, user-scalable=yes';
              document.getElementsByTagName('head')[0].appendChild(meta);
            ''');
            }
          },
        ),
      )
      ..loadRequest(Uri.parse(widget.url));
  }

  @override
  Widget build(BuildContext context) {
    return Stack(
      children: [
        WebViewWidget(controller: _controller),
        if (_isLoading)
          const Center(child: CircularProgressIndicator()),
      ],
    );
  }
}


/// ---------------------------------------------------------------------------
/// 4) Sist kontrol 4.buton
/// ---------------------------------------------------------------------------
class SistemKontrolSayfasi extends StatefulWidget {
  const SistemKontrolSayfasi({super.key});

  @override
  State<SistemKontrolSayfasi> createState() => _SistemKontrolSayfasiState();
}

class _SistemKontrolSayfasiState extends State<SistemKontrolSayfasi> {
  bool _loading = true;
  bool _apiOk = false;
  bool _filesOk = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _loadStatus();
  }

  Future<void> _loadStatus() async {
    if (!mounted) return;

    setState(() {
      _loading = true;
      _error = null;
    });

    try {
      final apiStatus = await pandemiApi.checkHealth();
      final filesJson = await pandemiApi.checkFiles();

      if (!mounted) return;

      setState(() {
        _apiOk = apiStatus['status'] == 'ok';
        _filesOk = filesJson['ok'] == true;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;

      setState(() {
        _error = e.toString();
        _loading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.grey.shade50,
      appBar: AppBar(
        title: const Text('Sistem Kontrol'),
        backgroundColor: const Color(0xFF64748B),
        foregroundColor: Colors.white,
        actions: [
          IconButton(
            onPressed: _loadStatus,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _error != null
          ? Center(child: Text('Hata: $_error'))
          : Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          children: [
            StatusCard(
              title: 'API Durumu',
              isOk: _apiOk,
              okText: 'Çalışıyor',
              errorText: 'Ulaşılamıyor',
            ),
            const SizedBox(height: 16),
            StatusCard(
              title: 'Dosya Durumu',
              isOk: _filesOk,
              okText: 'Tüm dosyalar hazır',
              errorText: 'Eksik dosya var',
            ),
          ],
        ),
      ),
    );
  }
}

class StatusCard extends StatelessWidget {
  final String title;
  final bool isOk;
  final String okText;
  final String errorText;

  const StatusCard({
    super.key,
    required this.title,
    required this.isOk,
    required this.okText,
    required this.errorText,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(
          color: isOk ? Colors.green : Colors.red,
          width: 2,
        ),
      ),
      child: Row(
        children: [
          Icon(
            isOk ? Icons.check_circle : Icons.error,
            color: isOk ? Colors.green : Colors.red,
            size: 32,
          ),
          const SizedBox(width: 16),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  title,
                  style: const TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.bold,
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  isOk ? okText : errorText,
                  style: TextStyle(
                    fontSize: 14,
                    color: Colors.grey.shade600,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}