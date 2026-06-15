import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';
import 'package:share_plus/share_plus.dart';
import 'package:url_launcher/url_launcher.dart';

const String defaultApiBase = 'http://10.0.2.2:8000/api/v1';

void main() {
  runApp(const KesiwaApp());
}

class KesiwaApp extends StatelessWidget {
  const KesiwaApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Kesiwa Scam Shield',
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: Colors.deepPurple),
        useMaterial3: true,
      ),
      home: const SplashScreen(),
      debugShowCheckedModeBanner: false,
    );
  }
}

class SplashScreen extends StatefulWidget {
  const SplashScreen({super.key});

  @override
  State<SplashScreen> createState() => _SplashScreenState();
}

class _SplashScreenState extends State<SplashScreen> {
  @override
  void initState() {
    super.initState();
    Future.delayed(const Duration(seconds: 2), () {
      Navigator.pushReplacement(
        context,
        MaterialPageRoute(builder: (context) => const HomeScreen()),
      );
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Container(
        decoration: const BoxDecoration(
          gradient: LinearGradient(
            begin: Alignment.topLeft,
            end: Alignment.bottomRight,
            colors: [Color(0xFF667eea), Color(0xFF764ba2)],
          ),
        ),
        child: const Center(
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Icon(Icons.shield_outlined, size: 96, color: Colors.white),
              SizedBox(height: 24),
              Text(
                'Kesiwa',
                style: TextStyle(
                  fontSize: 48,
                  fontWeight: FontWeight.bold,
                  color: Colors.white,
                ),
              ),
              SizedBox(height: 8),
              Text(
                'Protecting Kenya from scams',
                style: TextStyle(fontSize: 18, color: Colors.white70),
              ),
              SizedBox(height: 32),
              CircularProgressIndicator(color: Colors.white),
            ],
          ),
        ),
      ),
    );
  }
}

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> with SingleTickerProviderStateMixin {
  final TextEditingController _identifierController = TextEditingController();
  final TextEditingController _messageController = TextEditingController();
  final TextEditingController _reportController = TextEditingController();
  final TextEditingController _reportMessageController = TextEditingController();

  String _selectedType = 'phone';
  String _selectedScamType = 'investment';
  bool _isLoading = false;
  Map<String, dynamic>? _result;
  Map<String, dynamic>? _stats;
  String _apiBase = defaultApiBase;
  late TabController _tabController;

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 3, vsync: this);
    _loadApiBase();
    _loadStats();
  }

  @override
  void dispose() {
    _identifierController.dispose();
    _messageController.dispose();
    _reportController.dispose();
    _reportMessageController.dispose();
    _tabController.dispose();
    super.dispose();
  }

  Future<void> _loadApiBase() async {
    final prefs = await SharedPreferences.getInstance();
    setState(() {
      _apiBase = prefs.getString('api_base') ?? defaultApiBase;
    });
  }

  Future<void> _loadStats() async {
    try {
      final response = await http.get(Uri.parse('$_apiBase/stats')).timeout(const Duration(seconds: 5));
      if (response.statusCode == 200) {
        setState(() {
          _stats = json.decode(response.body);
        });
      }
    } catch (error) {
      if (!mounted) return;
      _showSnackBar('Unable to load statistics. Check API connection.');
    }
  }

  Future<void> _checkIdentifier() async {
    if (_identifierController.text.trim().isEmpty) {
      _showSnackBar('Enter a phone number, Paybill, Till, or URL.');
      return;
    }

    setState(() {
      _isLoading = true;
      _result = null;
    });

    try {
      final response = await http.post(
        Uri.parse('$_apiBase/check'),
        headers: {'Content-Type': 'application/json'},
        body: json.encode({
          'identifier': _identifierController.text.trim(),
          'identifier_type': _selectedType,
          'message_text': _messageController.text.trim().isEmpty ? null : _messageController.text.trim(),
        }),
      ).timeout(const Duration(seconds: 10));

      if (response.statusCode == 200) {
        setState(() {
          _result = json.decode(response.body);
        });
        if (_result!['is_scam'] == true) {
          _showScamAlert(_result!);
        }
      } else {
        _showSnackBar('Check failed: ${response.statusCode}');
      }
    } catch (error) {
      _showSnackBar('Network error. Check the API base URL.');
    } finally {
      if (mounted) {
        setState(() {
          _isLoading = false;
        });
      }
    }
  }

  Future<void> _analyzeMessage() async {
    final text = _messageController.text.trim();
    if (text.isEmpty) {
      _showSnackBar('Paste a message first.');
      return;
    }

    setState(() {
      _isLoading = true;
      _result = null;
    });

    try {
      final response = await http.post(
        Uri.parse('$_apiBase/analyze-message'),
        headers: {'Content-Type': 'application/json'},
        body: json.encode({'text': text}),
      ).timeout(const Duration(seconds: 10));

      if (response.statusCode == 200) {
        setState(() {
          _result = json.decode(response.body);
        });
        if (_result!['is_scam'] == true) {
          _showScamAlert(_result!);
        }
      } else {
        _showSnackBar('Analysis failed: ${response.statusCode}');
      }
    } catch (error) {
      _showSnackBar('Network error. Check the API base URL.');
    } finally {
      if (mounted) {
        setState(() {
          _isLoading = false;
        });
      }
    }
  }

  Future<void> _checkMpesaTransaction() async {
    if (_identifierController.text.trim().isEmpty) {
      _showSnackBar('Enter recipient phone number.');
      return;
    }

    setState(() {
      _isLoading = true;
      _result = null;
    });

    try {
      final response = await http.post(
        Uri.parse('$_apiBase/mpesa/check'),
        headers: {'Content-Type': 'application/json'},
        body: json.encode({
          'phone_number': _identifierController.text.trim(),
          'amount': 1000,
        }),
      ).timeout(const Duration(seconds: 10));

      if (response.statusCode == 200) {
        setState(() {
          _result = json.decode(response.body);
        });
      } else {
        _showSnackBar('M-Pesa check failed: ${response.statusCode}');
      }
    } catch (error) {
      _showSnackBar('Network error. Check the API base URL.');
    } finally {
      if (mounted) {
        setState(() {
          _isLoading = false;
        });
      }
    }
  }

  Future<void> _submitReport() async {
    if (_reportController.text.trim().isEmpty) {
      _showSnackBar('Enter the scam identifier.');
      return;
    }

    setState(() {
      _isLoading = true;
    });

    try {
      final response = await http.post(
        Uri.parse('$_apiBase/report'),
        headers: {'Content-Type': 'application/json'},
        body: json.encode({
          'identifier': _reportController.text.trim(),
          'identifier_type': _selectedType,
          'scam_type': _selectedScamType,
          'description': 'Reported from mobile app',
          'evidence_message': _reportMessageController.text.trim().isEmpty
              ? null
              : _reportMessageController.text.trim(),
          'reporter_id': await _getDeviceId(),
        }),
      );

      if (response.statusCode == 200) {
        _showSnackBar('Report submitted successfully.');
        _reportController.clear();
        _reportMessageController.clear();
        _loadStats();
      } else {
        _showSnackBar('Report failed: ${response.statusCode}');
      }
    } catch (error) {
      _showSnackBar('Network error. Check the API base URL.');
    } finally {
      if (mounted) {
        setState(() {
          _isLoading = false;
        });
      }
    }
  }

  Future<String> _getDeviceId() async {
    final prefs = await SharedPreferences.getInstance();
    String? deviceId = prefs.getString('device_id');
    if (deviceId == null) {
      deviceId = DateTime.now().millisecondsSinceEpoch.toString();
      await prefs.setString('device_id', deviceId);
    }
    return deviceId;
  }

  void _showScamAlert(Map<String, dynamic> data) {
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Scam Alert'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Risk level: ${data['risk_level'] ?? 'HIGH'}'),
            Text('Reports: ${data['report_count'] ?? 0}'),
            if (data['confidence'] != null)
              Text('Confidence: ${(double.parse(data['confidence'].toString()) * 100).toInt()}%'),
            const SizedBox(height: 12),
            const Text('Safety tips:', style: TextStyle(fontWeight: FontWeight.bold)),
            ...List.generate(
              (data['safety_tips'] as List?)?.length ?? 0,
              (index) => Padding(
                padding: const EdgeInsets.only(top: 4),
                child: Text('- ${(data['safety_tips'] as List)[index]}'),
              ),
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('OK'),
          ),
          ElevatedButton(
            onPressed: () {
              Navigator.pop(context);
              _showReportDialog();
            },
            child: const Text('Report'),
          ),
        ],
      ),
    );
  }

  void _showReportDialog() {
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Report a Scam'),
        content: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextField(
                controller: _reportController,
                decoration: const InputDecoration(
                  labelText: 'Scammer phone, Paybill, Till, or URL',
                  border: OutlineInputBorder(),
                ),
              ),
              const SizedBox(height: 12),
              DropdownButtonFormField<String>(
                value: _selectedScamType,
                decoration: const InputDecoration(
                  labelText: 'Scam Type',
                  border: OutlineInputBorder(),
                ),
                items: const [
                  DropdownMenuItem(value: 'investment', child: Text('Investment')),
                  DropdownMenuItem(value: 'sim_swap', child: Text('SIM Swap')),
                  DropdownMenuItem(value: 'phishing', child: Text('Phishing')),
                  DropdownMenuItem(value: 'romance', child: Text('Romance')),
                  DropdownMenuItem(value: 'prize', child: Text('Prize')),
                  DropdownMenuItem(value: 'employment', child: Text('Employment')),
                  DropdownMenuItem(value: 'mpesa_fraud', child: Text('M-Pesa Fraud')),
                  DropdownMenuItem(value: 'extortion', child: Text('Extortion')),
                  DropdownMenuItem(value: 'other', child: Text('Other')),
                ],
                onChanged: (value) {
                  setState(() {
                    _selectedScamType = value!;
                  });
                },
              ),
              const SizedBox(height: 12),
              TextField(
                controller: _reportMessageController,
                decoration: const InputDecoration(
                  labelText: 'Evidence message',
                  border: OutlineInputBorder(),
                ),
                maxLines: 3,
              ),
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Cancel'),
          ),
          ElevatedButton(
            onPressed: () {
              Navigator.pop(context);
              _submitReport();
            },
            child: const Text('Submit'),
          ),
        ],
      ),
    );
  }

  void _showSnackBar(String message) {
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));
  }

  void _shareApp() {
    Share.share('Check out Kesiwa, Kenya\'s scam protection app.');
  }

  Future<void> _callPolice() async {
    final uri = Uri.parse('tel:999');
    if (await canLaunchUrl(uri)) {
      await launchUrl(uri);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Kesiwa Shield'),
        actions: [
          IconButton(
            icon: const Icon(Icons.settings),
            onPressed: () {
              Navigator.push(
                context,
                MaterialPageRoute(builder: (context) => SettingsScreen(apiBase: _apiBase)),
              ).then((_) => _loadApiBase());
            },
          ),
          IconButton(icon: const Icon(Icons.share), onPressed: _shareApp),
        ],
      ),
      body: Column(
        children: [
          TabBar(
            controller: _tabController,
            tabs: const [
              Tab(text: 'Check'),
              Tab(text: 'Report'),
              Tab(text: 'Stats'),
            ],
          ),
          Expanded(
            child: TabBarView(
              controller: _tabController,
              children: [
                _buildCheckTab(),
                _buildReportTab(),
                _buildStatsTab(),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildCheckTab() {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const Text('Check Phone Number, Paybill, Till, or URL',
                      style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
                  const SizedBox(height: 16),
                  DropdownButtonFormField<String>(
                    value: _selectedType,
                    decoration: const InputDecoration(
                      labelText: 'Identifier Type',
                      border: OutlineInputBorder(),
                    ),
                    items: const [
                      DropdownMenuItem(value: 'phone', child: Text('Phone Number')),
                      DropdownMenuItem(value: 'paybill', child: Text('Paybill')),
                      DropdownMenuItem(value: 'till', child: Text('Till Number')),
                      DropdownMenuItem(value: 'url', child: Text('URL')),
                    ],
                    onChanged: (value) {
                      setState(() {
                        _selectedType = value!;
                        _identifierController.clear();
                        _result = null;
                      });
                    },
                  ),
                  const SizedBox(height: 12),
                  TextField(
                    controller: _identifierController,
                    decoration: InputDecoration(
                      hintText: _selectedType == 'phone'
                          ? '0712345678'
                          : _selectedType == 'url'
                              ? 'https://example.com'
                              : '123456',
                      border: const OutlineInputBorder(),
                      prefixIcon: const Icon(Icons.search),
                    ),
                    keyboardType: TextInputType.text,
                  ),
                  const SizedBox(height: 12),
                  TextField(
                    controller: _messageController,
                    decoration: const InputDecoration(
                      labelText: 'Paste suspicious message',
                      border: OutlineInputBorder(),
                      prefixIcon: Icon(Icons.message),
                    ),
                    maxLines: 3,
                  ),
                  const SizedBox(height: 16),
                  ElevatedButton.icon(
                    onPressed: _isLoading ? null : _checkIdentifier,
                    icon: const Icon(Icons.security),
                    label: Text(_isLoading ? 'Checking' : 'Check Identifier'),
                  ),
                  const SizedBox(height: 8),
                  OutlinedButton.icon(
                    onPressed: _isLoading ? null : _analyzeMessage,
                    icon: const Icon(Icons.analytics_outlined),
                    label: const Text('Analyze Message Only'),
                  ),
                  const SizedBox(height: 8),
                  OutlinedButton.icon(
                    onPressed: _isLoading ? null : _checkMpesaTransaction,
                    icon: const Icon(Icons.payments),
                    label: const Text('M-Pesa Transaction Check'),
                  ),
                ],
              ),
            ),
          ),
          if (_result != null) _buildResultCard(_result!),
        ],
      ),
    );
  }

  Widget _buildReportTab() {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Card(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const Text('Report a Scam',
                  style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
              const SizedBox(height: 16),
              TextField(
                controller: _reportController,
                decoration: const InputDecoration(
                  labelText: 'Identifier',
                  hintText: '0712345678 or Paybill 123456',
                  border: OutlineInputBorder(),
                ),
              ),
              const SizedBox(height: 12),
              DropdownButtonFormField<String>(
                value: _selectedScamType,
                decoration: const InputDecoration(
                  labelText: 'Scam Type',
                  border: OutlineInputBorder(),
                ),
                items: const [
                  DropdownMenuItem(value: 'investment', child: Text('Investment')),
                  DropdownMenuItem(value: 'sim_swap', child: Text('SIM Swap')),
                  DropdownMenuItem(value: 'phishing', child: Text('Phishing')),
                  DropdownMenuItem(value: 'romance', child: Text('Romance')),
                  DropdownMenuItem(value: 'prize', child: Text('Prize')),
                  DropdownMenuItem(value: 'employment', child: Text('Employment')),
                  DropdownMenuItem(value: 'mpesa_fraud', child: Text('M-Pesa Fraud')),
                  DropdownMenuItem(value: 'extortion', child: Text('Extortion')),
                  DropdownMenuItem(value: 'other', child: Text('Other')),
                ],
                onChanged: (value) {
                  setState(() {
                    _selectedScamType = value!;
                  });
                },
              ),
              const SizedBox(height: 12),
              TextField(
                controller: _reportMessageController,
                decoration: const InputDecoration(
                  labelText: 'Evidence message',
                  border: OutlineInputBorder(),
                ),
                maxLines: 4,
              ),
              const SizedBox(height: 16),
              ElevatedButton.icon(
                onPressed: _isLoading ? null : _submitReport,
                icon: const Icon(Icons.report_problem),
                label: const Text('Submit Report'),
              ),
              const SizedBox(height: 16),
              OutlinedButton.icon(
                onPressed: _callPolice,
                icon: const Icon(Icons.phone),
                label: const Text('Call Police Emergency 999'),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildStatsTab() {
    return FutureBuilder<http.Response>(
      future: http.get(Uri.parse('$_apiBase/stats')).timeout(const Duration(seconds: 5)),
      builder: (context, snapshot) {
        if (snapshot.connectionState == ConnectionState.waiting) {
          return const Center(child: CircularProgressIndicator());
        }
        if (snapshot.hasError || snapshot.data == null || snapshot.data!.statusCode != 200) {
          return const Center(child: Text('Unable to load statistics.'));
        }

        final data = json.decode(snapshot.data!.body) as Map<String, dynamic>;
        final byType = List<Map<String, dynamic>>.from(data['by_type'] ?? []);
        final byRisk = List<Map<String, dynamic>>.from(data['by_risk'] ?? []);

        return SingleChildScrollView(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              _metricCard('Blocked identifiers', data['total_scammers'].toString()),
              const SizedBox(height: 12),
              _metricCard('Total reports', data['total_reports'].toString()),
              const SizedBox(height: 24),
              if (byType.isNotEmpty)
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: byType
                          .map(
                            (item) => Padding(
                              padding: const EdgeInsets.symmetric(vertical: 4),
                              child: Text('${item['type']}: ${item['count']}'),
                            ),
                          )
                          .toList(),
                    ),
                  ),
                ),
              if (byRisk.isNotEmpty)
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: byRisk
                          .map(
                            (item) => Padding(
                              padding: const EdgeInsets.symmetric(vertical: 4),
                              child: Text('${item['level']}: ${item['count']}'),
                            ),
                          )
                          .toList(),
                    ),
                  ),
                ),
            ],
          ),
        );
      },
    );
  }

  Widget _buildResultCard(Map<String, dynamic> data) {
    final isScam = data['is_scam'] == true;
    return Card(
      color: isScam ? Colors.red.shade50 : Colors.green.shade50,
      margin: const EdgeInsets.only(top: 16),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(
                  isScam ? Icons.warning : Icons.check_circle,
                  color: isScam ? Colors.red : Colors.green,
                ),
                const SizedBox(width: 8),
                Text(
                  isScam ? 'Scam Alert' : 'Appears Safe',
                  style: const TextStyle(fontSize: 22, fontWeight: FontWeight.bold),
                ),
              ],
            ),
            const SizedBox(height: 12),
            Text('Risk: ${data['risk_level'] ?? 'UNKNOWN'}'),
            Text('Confidence: ${data['confidence'] ?? 0}'),
            Text('Reports: ${data['report_count'] ?? 0}'),
            if (data['message'] != null) Text(data['message']),
            if (data['indicators'] != null)
              Padding(
                padding: const EdgeInsets.only(top: 8),
                child: Text('Indicators: ${(data['indicators'] as List).join(', ')}'),
              ),
          ],
        ),
      ),
    );
  }

  Widget _metricCard(String label, String value) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(label, style: const TextStyle(color: Colors.grey)),
            const SizedBox(height: 8),
            Text(value,
                style: const TextStyle(fontSize: 40, fontWeight: FontWeight.bold)),
          ],
        ),
      ),
    );
  }
}

class SettingsScreen extends StatefulWidget {
  final String apiBase;

  const SettingsScreen({super.key, required this.apiBase});

  @override
  State<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends State<SettingsScreen> {
  late TextEditingController _controller;

  @override
  void initState() {
    super.initState();
    _controller = TextEditingController(text: widget.apiBase);
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  Future<void> _save() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString('api_base', _controller.text.trim());
    if (mounted) {
      Navigator.pop(context);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Settings')),
      body: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Text('API Base URL'),
            const SizedBox(height: 8),
            TextField(
              controller: _controller,
              decoration: const InputDecoration(
                hintText: defaultApiBase,
                border: OutlineInputBorder(),
              ),
            ),
            const SizedBox(height: 12),
            const Text('For Android emulator use http://10.0.2.2:8000/api/v1.'),
            const Spacer(),
            ElevatedButton(onPressed: _save, child: const Text('Save')),
          ],
        ),
      ),
    );
  }
}
