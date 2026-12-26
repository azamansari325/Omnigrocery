import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import '../models/compare_result.dart';
import '../services/api_service.dart';
import '../theme/app_theme.dart';
import '../utils/session_helper.dart';
import '../widgets/app_bottom_nav.dart';
import 'dashboard_screen.dart';
import 'receipt_scan_screen.dart';
import 'shopping_list_screen.dart';
import 'budget_screen.dart';
import 'profile_screen.dart';

class CompareScreen extends StatefulWidget {
  final List<int>? selectedItemIds;
  const CompareScreen({super.key, this.selectedItemIds});

  @override
  State<CompareScreen> createState() => _CompareScreenState();
}

class _CompareScreenState extends State<CompareScreen> {
  final ApiService _apiService = ApiService();

  CompareResult? _result;
  bool _isLoading = true;
  String? _errorMessage;

  @override
  void initState() {
    super.initState();
    _loadComparison();
  }

  Future<void> _loadComparison() async {
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });

    try {
      final data = await _apiService.getComparison(
        selectedItemIds: widget.selectedItemIds,
      );
      setState(() {
        _result = CompareResult.fromJson(data);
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

  Future<void> _confirmBuyNow(CompareStoreResult store) async {
    if (store.itemsFound == 0) return;

    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        backgroundColor: AppColors.surface,
        title: Text(
          'Buy from ${store.storeName}?',
          style: const TextStyle(color: AppColors.textPrimary),
        ),
        content: Text(
          'This adds ${store.itemsFound} item(s) to your inventory for PKR ${store.total.toStringAsFixed(0)}. '
          '${store.itemsMissing > 0 ? "${store.itemsMissing} item(s) not available here will stay on your list." : ""}',
          style: const TextStyle(color: AppColors.textSecondary),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(false),
            child: const Text(
              'Cancel',
              style: TextStyle(color: AppColors.textSecondary),
            ),
          ),
          TextButton(
            onPressed: () => Navigator.of(context).pop(true),
            child: const Text(
              'Buy Now',
              style: TextStyle(color: AppColors.secondary),
            ),
          ),
        ],
      ),
    );

    if (confirmed != true) return;

    try {
      final response = await _apiService.buyNow(
        store.storeName,
        selectedItemIds: widget.selectedItemIds,
      );

      // Show success message
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(response['message'] ?? 'Purchase successful!')),
      );

      // Pop back to the Shopping List screen and pass true to signal a refresh
      Navigator.pop(context, true);
    } catch (e) {
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text('Purchase failed: $e')));
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Row(children: [const Text('Compare Prices')]),
        actions: [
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
      body: _isLoading
          ? const Center(
              child: CircularProgressIndicator(color: AppColors.primary),
            )
          : _errorMessage != null
          ? _buildErrorState()
          : _buildContent(),
      bottomNavigationBar: AppBottomNav(
        currentIndex: 4,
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
              Navigator.of(
                context,
              ).push(MaterialPageRoute(builder: (_) => const BudgetScreen()));
              break;
            case 4:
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
            onPressed: _loadComparison,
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
    final result = _result!;
    final stores = [...result.stores]
      ..sort((a, b) => a.total.compareTo(b.total));

    return RefreshIndicator(
      onRefresh: _loadComparison,
      color: AppColors.primary,
      backgroundColor: AppColors.surface,
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          _buildRefreshBar(result),
          const SizedBox(height: 20),
          if (stores.isEmpty)
            _buildEmptyState()
          else
            ...stores.map(
              (store) => _buildStoreCard(
                store,
                isCheapest: store.storeName == result.cheapestStore,
              ),
            ),
        ],
      ),
    );
  }

  Widget _buildRefreshBar(CompareResult result) {
    final lastRefreshedText = result.lastRefreshed != null
        ? DateFormat('MMM d, h:mm a').format(result.lastRefreshed!)
        : 'Never';

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(16),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'Prices for your shopping list',
            style: TextStyle(
              color: AppColors.textPrimary,
              fontSize: 13.5,
              fontWeight: FontWeight.w600,
            ),
          ),
          const SizedBox(height: 3),
          Text(
            'Prices last updated: $lastRefreshedText',
            style: const TextStyle(
              color: AppColors.textSecondary,
              fontSize: 11.5,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildEmptyState() {
    return Padding(
      padding: const EdgeInsets.only(top: 60),
      child: Column(
        children: [
          Icon(
            Icons.storefront_outlined,
            size: 48,
            color: AppColors.textSecondary,
          ),
          const SizedBox(height: 12),
          const Text(
            'No price data yet',
            style: TextStyle(
              color: AppColors.textPrimary,
              fontSize: 14,
              fontWeight: FontWeight.w600,
            ),
          ),
          const SizedBox(height: 4),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 32),
            child: Text(
              'No price data available for your shopping list yet.',
              textAlign: TextAlign.center,
              style: const TextStyle(
                color: AppColors.textSecondary,
                fontSize: 12.5,
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildStoreCard(CompareStoreResult store, {required bool isCheapest}) {
    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(16),
        border: isCheapest
            ? Border.all(color: AppColors.secondary, width: 1.5)
            : null,
      ),
      child: Column(
        children: [
          Theme(
            data: Theme.of(context).copyWith(dividerColor: Colors.transparent),
            child: ExpansionTile(
              tilePadding: const EdgeInsets.symmetric(
                horizontal: 16,
                vertical: 6,
              ),
              childrenPadding: const EdgeInsets.fromLTRB(16, 0, 16, 12),
              iconColor: AppColors.textSecondary,
              collapsedIconColor: AppColors.textSecondary,
              title: Row(
                children: [
                  Expanded(
                    child: Text(
                      store.storeName,
                      style: const TextStyle(
                        color: AppColors.textPrimary,
                        fontSize: 15,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ),
                  if (isCheapest)
                    Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 8,
                        vertical: 3,
                      ),
                      margin: const EdgeInsets.only(right: 8),
                      decoration: BoxDecoration(
                        color: AppColors.secondary.withOpacity(0.15),
                        borderRadius: BorderRadius.circular(10),
                      ),
                      child: const Text(
                        'Best Price',
                        style: TextStyle(
                          color: AppColors.secondary,
                          fontSize: 10.5,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                    ),
                ],
              ),
              subtitle: Padding(
                padding: const EdgeInsets.only(top: 4),
                child: Text(
                  '${store.itemsFound} found · ${store.itemsMissing} not available',
                  style: const TextStyle(
                    color: AppColors.textSecondary,
                    fontSize: 12,
                  ),
                ),
              ),
              trailing: Text(
                'PKR ${store.total.toStringAsFixed(0)}',
                style: TextStyle(
                  color: isCheapest
                      ? AppColors.secondary
                      : AppColors.textPrimary,
                  fontSize: 16,
                  fontWeight: FontWeight.w700,
                ),
              ),
              children: store.items.map((item) => _buildItemRow(item)).toList(),
            ),
          ),
          if (store.itemsFound > 0)
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 0, 16, 14),
              child: SizedBox(
                width: double.infinity,
                child: ElevatedButton(
                  onPressed: () => _confirmBuyNow(store),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: AppColors.secondary,
                  ),
                  child: const Text('Buy Now'),
                ),
              ),
            ),
        ],
      ),
    );
  }

  Widget _buildItemRow(CompareItemResult item) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 6),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(
            item.found
                ? Icons.check_circle_outline
                : Icons.remove_circle_outline,
            size: 16,
            color: item.found ? AppColors.secondary : AppColors.textSecondary,
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  item.itemName,
                  style: const TextStyle(
                    color: AppColors.textPrimary,
                    fontSize: 13,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                if (item.found && item.matchedProduct != null)
                  Text(
                    item.matchedProduct!,
                    style: const TextStyle(
                      color: AppColors.textSecondary,
                      fontSize: 11.5,
                    ),
                  )
                else if (!item.found)
                  const Text(
                    'Not available at this store',
                    style: TextStyle(
                      color: AppColors.textSecondary,
                      fontSize: 11.5,
                    ),
                  ),
              ],
            ),
          ),
          if (item.found && item.price != null)
            Text(
              'PKR ${item.price!.toStringAsFixed(0)}',
              style: const TextStyle(
                color: AppColors.textPrimary,
                fontSize: 12.5,
                fontWeight: FontWeight.w600,
              ),
            ),
        ],
      ),
    );
  }
}
