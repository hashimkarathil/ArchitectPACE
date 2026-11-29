import 'invoice_details_screen.dart';
import 'package:flutter/material.dart';

import '../../../services/auth_service.dart';

class BillingScreen extends StatefulWidget {
  final int projectId;
  final String projectName;

  const BillingScreen({
    super.key,
    required this.projectId,
    required this.projectName,
  });

  @override
  State<BillingScreen> createState() => _BillingScreenState();
}

class _BillingScreenState extends State<BillingScreen> {
  final AuthService _authService = AuthService();

  Map<String, dynamic>? _billingSummary;
  List<Map<String, dynamic>> _invoices = [];

  bool _isLoading = true;
  String? _errorMessage;

  @override
  void initState() {
    super.initState();
    _loadBilling();
  }

  Future<void> _loadBilling() async {
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });

    try {
      final results = await Future.wait([
        _authService.getProjectBillingSummary(widget.projectId),
        _authService.getProjectInvoices(widget.projectId),
      ]);

      if (!mounted) return;

      setState(() {
        _billingSummary =
            Map<String, dynamic>.from(results[0] as Map);

        _invoices = List<Map<String, dynamic>>.from(
          results[1] as List,
        );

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

  String _formatCurrency(dynamic value) {
    final amount = _toDouble(value);

    return '₹${amount.toStringAsFixed(2)}';
  }

  String _formatDate(dynamic value) {
    final date = DateTime.tryParse(value?.toString() ?? '');

    if (date == null) return 'Date unavailable';

    final localDate = date.toLocal();

    return '${localDate.day.toString().padLeft(2, '0')}/'
        '${localDate.month.toString().padLeft(2, '0')}/'
        '${localDate.year}';
  }

  String _formatStatus(String? status) {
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
      case 'draft':
        return const Color(0xFF788493);
      default:
        return const Color(0xFF788493);
    }
  }

  Widget _buildSummaryCard({
    required String title,
    required String amount,
    required IconData icon,
    required Color color,
  }) {
    return Container(
      padding: const EdgeInsets.all(15),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(
          color: const Color(0xFFE3E7ED),
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(icon, color: color, size: 21),
              const SizedBox(width: 7),
              Expanded(
                child: Text(
                  title,
                  style: const TextStyle(
                    fontSize: 12,
                    color: Color(0xFF687586),
                    fontWeight: FontWeight.w500,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 13),
          FittedBox(
            fit: BoxFit.scaleDown,
            alignment: Alignment.centerLeft,
            child: Text(
              amount,
              style: const TextStyle(
                fontSize: 19,
                fontWeight: FontWeight.bold,
                color: Color(0xFF243247),
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildHeader() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: const Color(0xFF172B4D),
        borderRadius: BorderRadius.circular(16),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Icon(
            Icons.account_balance_wallet_outlined,
            color: Colors.white70,
            size: 30,
          ),
          const SizedBox(height: 14),
          const Text(
            'Project Billing',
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
            '${_invoices.length} invoice${_invoices.length == 1 ? '' : 's'} available',
            style: const TextStyle(
              color: Colors.white,
              fontSize: 13,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildSummary() {
    final summary = _billingSummary ?? {};

    final invoiced = summary['total_invoiced'];
    final paid = summary['total_paid'];
    final balance = summary['total_balance'];

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text(
          'Financial Overview',
          style: TextStyle(
            fontSize: 17,
            fontWeight: FontWeight.bold,
            color: Color(0xFF243247),
          ),
        ),
        const SizedBox(height: 12),
        _buildSummaryCard(
          title: 'Total Invoiced',
          amount: _formatCurrency(invoiced),
          icon: Icons.receipt_long_outlined,
          color: const Color(0xFF3569A8),
        ),
        const SizedBox(height: 10),
        Row(
          children: [
            Expanded(
              child: _buildSummaryCard(
                title: 'Amount Paid',
                amount: _formatCurrency(paid),
                icon: Icons.check_circle_outline,
                color: const Color(0xFF16845B),
              ),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: _buildSummaryCard(
                title: 'Outstanding',
                amount: _formatCurrency(balance),
                icon: Icons.pending_actions_outlined,
                color: const Color(0xFFB7791F),
              ),
            ),
          ],
        ),
      ],
    );
  }

  
  Widget _buildInvoiceCard(Map<String, dynamic> invoice) {
    final invoiceNumber =
        invoice['invoice_number']?.toString() ?? 'Invoice';

    final status = invoice['status']?.toString() ?? '';

    final total = invoice['total_amount'];
    final paid = invoice['amount_paid'];
    final balance = invoice['balance_due'];

    final invoiceDate = _formatDate(invoice['invoice_date']);
    final statusColor = _statusColor(status);

    return Card(
      margin: const EdgeInsets.only(bottom: 13),
      elevation: 0,
      color: Colors.white,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
        side: const BorderSide(
          color: Color(0xFFE3E7ED),
        ),
      ),
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: () {
          final invoiceId = int.tryParse(
            invoice['id']?.toString() ?? '',
          );

          if (invoiceId == null) {
            ScaffoldMessenger.of(context).showSnackBar(
              const SnackBar(
                content: Text('Invalid invoice ID.'),
              ),
            );
            return;
          }

          Navigator.push(
            context,
            MaterialPageRoute(
              builder: (context) => InvoiceDetailsScreen(
                invoiceId: invoiceId,
              ),
            ),
          );
        },
        child: Padding(
          padding: const EdgeInsets.all(15),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Container(
                    width: 43,
                    height: 43,
                    decoration: BoxDecoration(
                      color: const Color(0xFFEAF0F8),
                      borderRadius: BorderRadius.circular(9),
                    ),
                    child: const Icon(
                      Icons.receipt_long_outlined,
                      color: Color(0xFF25446D),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          invoiceNumber,
                          style: const TextStyle(
                            fontSize: 15,
                            fontWeight: FontWeight.w700,
                            color: Color(0xFF243247),
                          ),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          'Invoice Date: $invoiceDate',
                          style: const TextStyle(
                            fontSize: 11,
                            color: Color(0xFF8993A1),
                          ),
                        ),
                      ],
                    ),
                  ),
                  Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 9,
                      vertical: 5,
                    ),
                    decoration: BoxDecoration(
                      color: statusColor.withValues(alpha: 0.10),
                      borderRadius: BorderRadius.circular(5),
                    ),
                    child: Text(
                      _formatStatus(status),
                      style: TextStyle(
                        fontSize: 10,
                        fontWeight: FontWeight.w700,
                        color: statusColor,
                      ),
                    ),
                  ),
                ],
              ),
              const Divider(height: 25),
              _buildInvoiceAmountRow('Invoice Amount', total),
              const SizedBox(height: 9),
              _buildInvoiceAmountRow('Amount Paid', paid),
              const SizedBox(height: 9),
              _buildInvoiceAmountRow(
                'Balance Due',
                balance,
                valueColor: _toDouble(balance) > 0
                    ? const Color(0xFFB7791F)
                    : const Color(0xFF16845B),
                isBold: true,
              ),
              const SizedBox(height: 12),
              const Align(
                alignment: Alignment.centerRight,
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Text(
                      'View Details',
                      style: TextStyle(
                        fontSize: 11,
                        color: Color(0xFF25446D),
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                    SizedBox(width: 5),
                    Icon(
                      Icons.arrow_forward_ios,
                      size: 11,
                      color: Color(0xFF25446D),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }


  Widget _buildInvoiceAmountRow(
    String label,
    dynamic amount, {
    Color? valueColor,
    bool isBold = false,
  }) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      children: [
        Text(
          label,
          style: TextStyle(
            fontSize: 12,
            color: const Color(0xFF687586),
            fontWeight: isBold ? FontWeight.w600 : FontWeight.normal,
          ),
        ),
        Text(
          _formatCurrency(amount),
          style: TextStyle(
            fontSize: 13,
            color: valueColor ?? const Color(0xFF243247),
            fontWeight: isBold ? FontWeight.bold : FontWeight.w600,
          ),
        ),
      ],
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
                'Unable to load billing information',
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
                onPressed: _loadBilling,
                icon: const Icon(Icons.refresh),
                label: const Text('Try Again'),
              ),
            ],
          ),
        ),
      );
    }

    return RefreshIndicator(
      onRefresh: _loadBilling,
      child: ListView(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.fromLTRB(16, 16, 16, 25),
        children: [
          _buildHeader(),
          const SizedBox(height: 22),
          _buildSummary(),
          const SizedBox(height: 25),
          const Text(
            'Invoices',
            style: TextStyle(
              fontSize: 17,
              fontWeight: FontWeight.bold,
              color: Color(0xFF243247),
            ),
          ),
          const SizedBox(height: 12),
          if (_invoices.isEmpty)
            const Padding(
              padding: EdgeInsets.symmetric(vertical: 35),
              child: Column(
                children: [
                  Icon(
                    Icons.receipt_long_outlined,
                    size: 50,
                    color: Colors.grey,
                  ),
                  SizedBox(height: 12),
                  Text(
                    'No invoices available yet',
                    style: TextStyle(
                      color: Colors.grey,
                      fontSize: 14,
                    ),
                  ),
                ],
              ),
            )
          else
            ..._invoices.map(_buildInvoiceCard),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF5F7FA),
      appBar: AppBar(
        title: const Text('Billing'),
        backgroundColor: const Color(0xFF172B4D),
        foregroundColor: Colors.white,
        elevation: 0,
      ),
      body: _buildBody(),
    );
  }
}
