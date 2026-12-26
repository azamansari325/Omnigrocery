import 'package:flutter/material.dart';
import '../models/budget.dart';
import '../services/api_service.dart';
import '../theme/app_theme.dart';
import '../utils/session_helper.dart';
import '../widgets/app_bottom_nav.dart';
import 'dashboard_screen.dart';
import 'receipt_scan_screen.dart';
import 'shopping_list_screen.dart';
import 'profile_screen.dart';
import 'compare_screen.dart';

class BudgetScreen extends StatefulWidget {
  const BudgetScreen({super.key});

  @override
  State<BudgetScreen> createState() => _BudgetScreenState();
}

class _BudgetScreenState extends State<BudgetScreen> {
  final ApiService _apiService = ApiService();

  Budget? _budget;
  List<CategorySpending> _breakdown = [];
  bool _isLoading = true;
  String? _errorMessage;

  @override
  void initState() {
    super.initState();
    _loadData();
  }

  Future<void> _loadData() async {
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });

    try {
      final budgetJson = await _apiService.getBudget();
      final breakdownJson = await _apiService.getBudgetBreakdown();

      setState(() {
        _budget = Budget.fromJson(budgetJson);
        _breakdown = breakdownJson
            .map((j) => CategorySpending.fromJson(j))
            .toList();
        _isLoading = false;
      });
    } on AuthException {
      if (!mounted) return;
      await handleSessionExpired(context);
    } catch (e) {
      setState(() {
        _errorMessage = e.toString().replaceFirst('ApiException: ', '');
        _isLoading = false;
      });
    }
  }

  Color _alertColor(String level) {
    switch (level) {
      case 'exceeded':
        return AppColors.expiryUrgent;
      case 'warning':
        return AppColors.tertiary;
      default:
        return AppColors.secondary;
    }
  }

  String _alertMessage(String level) {
    switch (level) {
      case 'exceeded':
        return "You've gone over your monthly budget.";
      case 'warning':
        return "You're approaching your monthly budget.";
      default:
        return "You're on track this month.";
    }
  }

  Future<void> _showSetBudgetDialog() async {
    final controller = TextEditingController(
      text: _budget != null && _budget!.monthlyLimit > 0
          ? _budget!.monthlyLimit.toStringAsFixed(0)
          : '',
    );

    final result = await showDialog<double>(
      context: context,
      builder: (context) => AlertDialog(
        backgroundColor: AppColors.surface,
        title: const Text(
          'Set Monthly Budget',
          style: TextStyle(color: AppColors.textPrimary),
        ),
        content: TextField(
          controller: controller,
          autofocus: true,
          keyboardType: TextInputType.number,
          style: const TextStyle(color: AppColors.textPrimary),
          decoration: const InputDecoration(
            prefixText: 'PKR ',
            hintText: 'e.g. 15000',
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(),
            child: const Text(
              'Cancel',
              style: TextStyle(color: AppColors.textSecondary),
            ),
          ),
          TextButton(
            onPressed: () {
              final value = double.tryParse(controller.text.trim());
              Navigator.of(context).pop(value);
            },
            child: const Text(
              'Save',
              style: TextStyle(color: AppColors.primary),
            ),
          ),
        ],
      ),
    );

    if (result != null && result >= 0) {
      try {
        await _apiService.setBudget(result);
        await _loadData();
      } on AuthException {
        if (!mounted) return;
        await handleSessionExpired(context);
      } catch (e) {
        if (!mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(e.toString().replaceFirst('ApiException: ', '')),
          ),
        );
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Row(children: [const Text('Budget')]),
        actions: [
          IconButton(
            icon: const Icon(Icons.edit_outlined),
            onPressed: _showSetBudgetDialog,
          ),
          IconButton(
            icon: const Icon(Icons.account_circle_outlined, size: 26),
            onPressed: () {
              Navigator.of(
                context,
              ).push(MaterialPageRoute(builder: (_) => const ProfileScreen()));
            },
          ),
          const SizedBox(width: 8),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: _loadData,
        color: AppColors.primary,
        backgroundColor: AppColors.surface,
        child: _isLoading
            ? const Center(
                child: CircularProgressIndicator(color: AppColors.primary),
              )
            : _errorMessage != null
            ? _buildErrorState()
            : _buildContent(),
      ),
      bottomNavigationBar: AppBottomNav(
        currentIndex: 3,
        onTap: (index) async {
          switch (index) {
            case 0:
              Navigator.of(context).push(
                MaterialPageRoute(builder: (_) => const DashboardScreen()),
              );
              break;
            case 1:
              Navigator.of(context).push(
                MaterialPageRoute(builder: (_) => const ReceiptScanScreen()),
              );
              break;
            case 2:
              Navigator.of(context).push(
                MaterialPageRoute(builder: (_) => const ShoppingListScreen()),
              );
              break;
            case 3:
              break;
            case 4:
              Navigator.of(
                context,
              ).push(MaterialPageRoute(builder: (_) => const CompareScreen()));
              break;
          }
        },
      ),
    );
  }

  Widget _buildErrorState() {
    return ListView(
      children: [
        const SizedBox(height: 100),
        Icon(Icons.wifi_off, size: 48, color: AppColors.textSecondary),
        const SizedBox(height: 12),
        Center(
          child: Text(
            _errorMessage!,
            style: const TextStyle(color: AppColors.textSecondary),
            textAlign: TextAlign.center,
          ),
        ),
        const SizedBox(height: 16),
        Center(
          child: TextButton(
            onPressed: _loadData,
            child: const Text(
              'Retry',
              style: TextStyle(color: AppColors.primary),
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildContent() {
    final budget = _budget!;
    final hasLimit = budget.monthlyLimit > 0;
    final alertColor = _alertColor(budget.alertLevel);
    final progress = hasLimit
        ? (budget.percentUsed / 100).clamp(0.0, 1.0)
        : 0.0;

    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Container(
          padding: const EdgeInsets.all(20),
          decoration: BoxDecoration(
            color: AppColors.surface,
            borderRadius: BorderRadius.circular(20),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'This Month',
                style: TextStyle(color: AppColors.textSecondary, fontSize: 13),
              ),
              const SizedBox(height: 6),
              Text(
                'PKR ${budget.currentMonthSpent.toStringAsFixed(0)}',
                style: const TextStyle(
                  color: AppColors.textPrimary,
                  fontSize: 26,
                  fontWeight: FontWeight.w700,
                ),
              ),
              if (hasLimit) ...[
                Text(
                  'of PKR ${budget.monthlyLimit.toStringAsFixed(0)} budget',
                  style: const TextStyle(
                    color: AppColors.textSecondary,
                    fontSize: 12.5,
                  ),
                ),
                const SizedBox(height: 16),
                ClipRRect(
                  borderRadius: BorderRadius.circular(8),
                  child: LinearProgressIndicator(
                    value: progress,
                    minHeight: 10,
                    backgroundColor: AppColors.background,
                    color: alertColor,
                  ),
                ),
                const SizedBox(height: 10),
                Row(
                  children: [
                    Icon(
                      budget.alertLevel == 'exceeded'
                          ? Icons.error_outline
                          : budget.alertLevel == 'warning'
                          ? Icons.warning_amber_outlined
                          : Icons.check_circle_outline,
                      size: 16,
                      color: alertColor,
                    ),
                    const SizedBox(width: 6),
                    Expanded(
                      child: Text(
                        _alertMessage(budget.alertLevel),
                        style: TextStyle(
                          color: alertColor,
                          fontSize: 12.5,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 4),
                Text(
                  budget.remaining >= 0
                      ? 'PKR ${budget.remaining.toStringAsFixed(0)} remaining'
                      : 'PKR ${(-budget.remaining).toStringAsFixed(0)} over budget',
                  style: const TextStyle(
                    color: AppColors.textSecondary,
                    fontSize: 12,
                  ),
                ),
              ] else ...[
                const SizedBox(height: 12),
                GestureDetector(
                  onTap: _showSetBudgetDialog,
                  child: const Text(
                    'Set a monthly budget to track your spending →',
                    style: TextStyle(
                      color: AppColors.primary,
                      fontSize: 13,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ),
              ],
            ],
          ),
        ),
        const SizedBox(height: 24),
        if (_breakdown.isNotEmpty) ...[
          const Text(
            'Spending by Category',
            style: TextStyle(
              color: AppColors.textPrimary,
              fontSize: 15,
              fontWeight: FontWeight.w700,
            ),
          ),
          const SizedBox(height: 12),
          ..._buildBreakdownRows(),
        ] else
          Padding(
            padding: const EdgeInsets.only(top: 40),
            child: Center(
              child: Column(
                children: [
                  Icon(
                    Icons.pie_chart_outline,
                    size: 40,
                    color: AppColors.textSecondary,
                  ),
                  const SizedBox(height: 10),
                  const Text(
                    'No spending recorded this month yet',
                    style: TextStyle(
                      color: AppColors.textSecondary,
                      fontSize: 13,
                    ),
                  ),
                ],
              ),
            ),
          ),
      ],
    );
  }

  List<Widget> _buildBreakdownRows() {
    final maxAmount = _breakdown
        .map((c) => c.amount)
        .reduce((a, b) => a > b ? a : b);

    return _breakdown.map((category) {
      final ratio = maxAmount > 0 ? category.amount / maxAmount : 0.0;
      return Container(
        margin: const EdgeInsets.only(bottom: 12),
        padding: const EdgeInsets.all(14),
        decoration: BoxDecoration(
          color: AppColors.surface,
          borderRadius: BorderRadius.circular(14),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text(
                  category.category,
                  style: const TextStyle(
                    color: AppColors.textPrimary,
                    fontSize: 13.5,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                Text(
                  'PKR ${category.amount.toStringAsFixed(0)}',
                  style: const TextStyle(
                    color: AppColors.textPrimary,
                    fontSize: 13.5,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            ClipRRect(
              borderRadius: BorderRadius.circular(6),
              child: LinearProgressIndicator(
                value: ratio,
                minHeight: 6,
                backgroundColor: AppColors.background,
                color: AppColors.primary,
              ),
            ),
          ],
        ),
      );
    }).toList();
  }
}
