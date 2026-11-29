import 'package:flutter/material.dart';
import 'package:open_filex/open_filex.dart';
import 'payment_history_screen.dart';
import '../../../services/auth_service.dart';

class InvoiceDetailsScreen extends StatefulWidget {
  final int invoiceId;

  const InvoiceDetailsScreen({
    super.key,
    required this.invoiceId,
  });

  @override
  State<InvoiceDetailsScreen> createState() =>
      _InvoiceDetailsScreenState();
}

class _InvoiceDetailsScreenState extends State<InvoiceDetailsScreen> {
  final AuthService _authService = AuthService();

  Map<String, dynamic>? _invoice;
  bool _isLoading = true;
  bool _isDownloading = false;
  String? _errorMessage;

  @override
  void initState() {
    super.initState();
    _loadInvoice();
  }

  Future<void> _loadInvoice() async {
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });

    try {
      final invoice = await _authService.getInvoiceDetails(
        widget.invoiceId,
      );

      if (!mounted) return;

      setState(() {
        _invoice = invoice;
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

  double _toDouble(dynamic value) {
    return double.tryParse(value?.toString() ?? '') ?? 0;
  }

  String _currency(dynamic value) {
    return '₹${_toDouble(value).toStringAsFixed(2)}';
  }

  String _date(dynamic value) {
    final parsed = DateTime.tryParse(value?.toString() ?? '');

    if (parsed == null) return 'Not available';

    final d = parsed.toLocal();

    return '${d.day.toString().padLeft(2, '0')}/'
        '${d.month.toString().padLeft(2, '0')}/'
        '${d.year}';
  }

  String _statusText(String? status) {
    if (status == null || status.isEmpty) return 'Unknown';

    return status
        .split('_')
        .map((word) => word.isEmpty
            ? word
            : '${word[0].toUpperCase()}${word.substring(1)}')
        .join(' ');
  }

  Color _statusColor(String? status) {
    switch (status?.toLowerCase()) {
      case 'paid':
        return const Color(0xFF16845B);
      case 'partially_paid':
        return const Color(0xFFB7791F);
      case 'overdue':
        return const Color(0xFFCC4545);
      case 'sent':
        return const Color(0xFF3569A8);
      default:
        return const Color(0xFF788493);
    }
  }

  Future<void> _downloadPdf() async {
    if (_isDownloading) return;

    setState(() {
      _isDownloading = true;
    });

    try {
      final filePath = await _authService.downloadInvoicePdf(
        widget.invoiceId,
      );

      if (!mounted) return;

      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Invoice PDF downloaded successfully.'),
        ),
      );

      await OpenFilex.open(filePath);
    } catch (e) {
      if (!mounted) return;

      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Unable to download invoice: $e'),
        ),
      );
    } finally {
      if (mounted) {
        setState(() {
          _isDownloading = false;
        });
      }
    }
  }


  void _openPaymentHistory() {
    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (context) => PaymentHistoryScreen(
          invoiceId: widget.invoiceId,
        ),
      ),
    );
  }


  Widget _sectionTitle(String title) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 12, top: 20),
      child: Text(
        title,
        style: const TextStyle(
          fontSize: 16,
          fontWeight: FontWeight.bold,
          color: Color(0xFF243247),
        ),
      ),
    );
  }

  Widget _infoRow(
    String label,
    dynamic value, {
    bool bold = false,
    Color? valueColor,
  }) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 7),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Expanded(
            child: Text(
              label,
              style: const TextStyle(
                fontSize: 13,
                color: Color(0xFF687586),
              ),
            ),
          ),
          const SizedBox(width: 12),
          Flexible(
            child: Text(
              value?.toString().isNotEmpty == true
                  ? value.toString()
                  : 'Not available',
              textAlign: TextAlign.right,
              style: TextStyle(
                fontSize: 13,
                fontWeight: bold ? FontWeight.bold : FontWeight.w600,
                color: valueColor ?? const Color(0xFF243247),
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildInvoiceHeader() {
    final invoice = _invoice!;
    final status = invoice['status']?.toString() ?? '';
    final color = _statusColor(status);

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(19),
      decoration: BoxDecoration(
        color: const Color(0xFF172B4D),
        borderRadius: BorderRadius.circular(14),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Icon(
            Icons.receipt_long_outlined,
            color: Colors.white70,
            size: 30,
          ),
          const SizedBox(height: 13),
          Text(
            invoice['invoice_number']?.toString() ?? 'Invoice',
            style: const TextStyle(
              color: Colors.white,
              fontSize: 21,
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 10),
          Container(
            padding: const EdgeInsets.symmetric(
              horizontal: 10,
              vertical: 6,
            ),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(5),
            ),
            child: Text(
              _statusText(status),
              style: TextStyle(
                color: color,
                fontSize: 11,
                fontWeight: FontWeight.bold,
              ),
            ),
          ),
          const SizedBox(height: 14),
          Text(
            'Total Amount: ${_currency(invoice['total_amount'])}',
            style: const TextStyle(
              color: Colors.white,
              fontSize: 17,
              fontWeight: FontWeight.w600,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildBasicDetails() {
    final invoice = _invoice!;

    return Container(
      padding: const EdgeInsets.all(15),
      decoration: _cardDecoration(),
      child: Column(
        children: [
          _infoRow('Invoice Number', invoice['invoice_number']),
          _infoRow('Project', invoice['project_name']),
          _infoRow('Client', invoice['client_name']),
          _infoRow('Invoice Date', _date(invoice['invoice_date'])),
          _infoRow('Due Date', _date(invoice['due_date'])),
          _infoRow('Created By', invoice['created_by_username']),
        ],
      ),
    );
  }

  Widget _buildItems() {
    final items = _invoice!['items'];

    if (items is! List || items.isEmpty) {
      return Container(
        padding: const EdgeInsets.all(15),
        decoration: _cardDecoration(),
        child: const Text(
          'No invoice items available.',
          style: TextStyle(color: Colors.grey),
        ),
      );
    }

    return Container(
      padding: const EdgeInsets.all(14),
      decoration: _cardDecoration(),
      child: Column(
        children: [
          ...items.whereType<Map>().map((item) {
            return Container(
              padding: const EdgeInsets.symmetric(vertical: 11),
              decoration: const BoxDecoration(
                border: Border(
                  bottom: BorderSide(color: Color(0xFFE3E7ED)),
                ),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    item['description']?.toString() ?? 'Item',
                    style: const TextStyle(
                      fontSize: 13,
                      fontWeight: FontWeight.w600,
                      color: Color(0xFF243247),
                    ),
                  ),
                  const SizedBox(height: 7),
                  _infoRow(
                    'Quantity',
                    item['quantity'],
                  ),
                  _infoRow(
                    'Unit Price',
                    _currency(item['unit_price']),
                  ),
                  _infoRow(
                    'Amount',
                    _currency(item['amount']),
                    bold: true,
                  ),
                ],
              ),
            );
          }),
        ],
      ),
    );
  }

  Widget _buildFinancialDetails() {
    final invoice = _invoice!;

    return Container(
      padding: const EdgeInsets.all(15),
      decoration: _cardDecoration(),
      child: Column(
        children: [
          _infoRow('Subtotal', _currency(invoice['subtotal'])),
          _infoRow(
            'Tax (${invoice['tax_percentage'] ?? 0}%)',
            _currency(invoice['tax_amount']),
          ),
          _infoRow('Discount', _currency(invoice['discount'])),
          const Divider(height: 22),
          _infoRow(
            'Total Amount',
            _currency(invoice['total_amount']),
            bold: true,
          ),
          _infoRow(
            'Amount Paid',
            _currency(invoice['amount_paid']),
            bold: true,
            valueColor: const Color(0xFF16845B),
          ),
          _infoRow(
            'Balance Due',
            _currency(invoice['balance_due']),
            bold: true,
            valueColor: const Color(0xFFB7791F),
          ),
        ],
      ),
    );
  }


Widget _buildPaymentHistoryButton() {
  return SizedBox(
    height: 49,
    child: OutlinedButton.icon(
      onPressed: _openPaymentHistory,
      style: OutlinedButton.styleFrom(
        foregroundColor: const Color(0xFF172B4D),
        side: const BorderSide(
          color: Color(0xFF172B4D),
        ),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(9),
        ),
      ),
      icon: const Icon(Icons.history),
      label: const Text(
        'View Payment History',
        style: TextStyle(
          fontWeight: FontWeight.w600,
        ),
      ),
    ),
  );
}


  BoxDecoration _cardDecoration() {
    return BoxDecoration(
      color: Colors.white,
      borderRadius: BorderRadius.circular(12),
      border: Border.all(
        color: const Color(0xFFE3E7ED),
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
                'Unable to load invoice',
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
                onPressed: _loadInvoice,
                icon: const Icon(Icons.refresh),
                label: const Text('Try Again'),
              ),
            ],
          ),
        ),
      );
    }

    return RefreshIndicator(
      onRefresh: _loadInvoice,
      child: ListView(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.all(16),
        children: [
          _buildInvoiceHeader(),
          _sectionTitle('Invoice Information'),
          _buildBasicDetails(),
          _sectionTitle('Invoice Items'),
          _buildItems(),
          _sectionTitle('Payment Summary'),
          _buildFinancialDetails(),
          const SizedBox(height: 16),
          _buildPaymentHistoryButton(),
          const SizedBox(height: 22),
          SizedBox(
            height: 49,
            child: ElevatedButton.icon(
              onPressed: _isDownloading ? null : _downloadPdf,
              style: ElevatedButton.styleFrom(
                backgroundColor: const Color(0xFF172B4D),
                foregroundColor: Colors.white,
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(9),
                ),
              ),
              icon: _isDownloading
                  ? const SizedBox(
                      width: 19,
                      height: 19,
                      child: CircularProgressIndicator(
                        strokeWidth: 2,
                        color: Colors.white,
                      ),
                    )
                  : const Icon(Icons.download_outlined),
              label: Text(
                _isDownloading
                    ? 'Downloading...'
                    : 'Download Invoice PDF',
              ),
            ),
          ),
          const SizedBox(height: 20),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF5F7FA),
      appBar: AppBar(
        title: const Text('Invoice Details'),
        backgroundColor: const Color(0xFF172B4D),
        foregroundColor: Colors.white,
        elevation: 0,
      ),
      body: _buildBody(),
    );
  }
}
