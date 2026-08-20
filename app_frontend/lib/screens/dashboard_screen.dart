import 'package:flutter/material.dart';
import '../models/inventory_item.dart';
import '../services/api_service.dart';
import '../theme/app_theme.dart';
import '../widgets/app_bottom_nav.dart';
import '../widgets/inventory_item_card.dart';
import 'receipt_scan_screen.dart';
import 'coming_soon_screen.dart';

class DashboardScreen extends StatefulWidget {
  const DashboardScreen({super.key});

  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  final ApiService _apiService = ApiService();
  final TextEditingController _searchController = TextEditingController();

  List<InventoryItem> _allItems = [];
  List<InventoryItem> _filteredItems = [];
  bool _isLoading = true;
  String? _errorMessage;

  @override
  void initState() {
    super.initState();
    _loadInventory();
    _searchController.addListener(_applySearchFilter);
  }

  Future<void> _loadInventory() async {
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });

    try {
      final data = await _apiService.getInventory();
      final items = data.map((json) => InventoryItem.fromJson(json)).toList();

      // Soonest-expiring first (backend already sorts this way, but keep
      // it consistent client-side too in case of local re-filtering)
      items.sort((a, b) {
        if (a.expiryDate == null) return 1;
        if (b.expiryDate == null) return -1;
        return a.expiryDate!.compareTo(b.expiryDate!);
      });

      setState(() {
        _allItems = items;
        _filteredItems = items;
        _isLoading = false;
      });
    } catch (e) {
      setState(() {
        _errorMessage = e.toString().replaceFirst('ApiException: ', '');
        _isLoading = false;
      });
    }
  }

  void _applySearchFilter() {
    final query = _searchController.text.trim().toLowerCase();
    setState(() {
      _filteredItems = query.isEmpty
          ? _allItems
          : _allItems
                .where((item) => item.itemName.toLowerCase().contains(query))
                .toList();
    });
  }

  int get _expiringSoonCount => _allItems.where((item) {
    final days = item.daysUntilExpiry;
    return days != null && days <= 3;
  }).length;

  double get _totalInventoryValue =>
      _allItems.fold(0.0, (sum, item) => sum + (item.price * item.quantity));

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Row(
          children: [
            Image.asset('assets/images/logo.png', width: 90, height: 90),
            const SizedBox(width: 10),
            const Text('OmniGrocery'),
          ],
        ),
        actions: [
          IconButton(
            icon: const Icon(Icons.account_circle_outlined, size: 26),
            onPressed: () {
              // TODO: navigate to a real Profile screen once it's built
              Navigator.of(context).push(
                MaterialPageRoute(
                  builder: (_) => const ComingSoonScreen(
                    title: 'Profile',
                    icon: Icons.person_outline,
                  ),
                ),
              );
            },
          ),
          const SizedBox(width: 8),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: _loadInventory,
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
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () async {
          final uploaded = await Navigator.of(
            context,
          ).push(MaterialPageRoute(builder: (_) => const ReceiptScanScreen()));
          if (uploaded == true) _loadInventory();
        },
        icon: const Icon(Icons.add),
        label: const Text('Add New Item'),
      ),
      bottomNavigationBar: AppBottomNav(
        currentIndex: 0,
        onTap: (index) async {
          switch (index) {
            case 0:
              // Already on Dashboard -- nothing to do
              break;
            case 1:
              final uploaded = await Navigator.of(context).push(
                MaterialPageRoute(builder: (_) => const ReceiptScanScreen()),
              );
              if (uploaded == true) _loadInventory();
              break;
            case 2:
              // TODO: replace with real shopping List screen once built
              Navigator.of(context).push(
                MaterialPageRoute(
                  builder: (_) => const ComingSoonScreen(
                    title: 'List',
                    icon: Icons.shopping_cart_outlined,
                  ),
                ),
              );
              break;
            case 3:
              // TODO: replace with real Budget screen once built
              Navigator.of(context).push(
                MaterialPageRoute(
                  builder: (_) => const ComingSoonScreen(
                    title: 'Budget',
                    icon: Icons.show_chart,
                  ),
                ),
              );
              break;
            case 4:
              // TODO: replace with real Compare screen once built
              Navigator.of(context).push(
                MaterialPageRoute(
                  builder: (_) => const ComingSoonScreen(
                    title: 'Compare',
                    icon: Icons.compare_arrows,
                  ),
                ),
              );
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
            textAlign: TextAlign.center,
            style: const TextStyle(color: AppColors.textSecondary),
          ),
        ),
        const SizedBox(height: 16),
        Center(
          child: TextButton(
            onPressed: _loadInventory,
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
    return ListView(
      padding: const EdgeInsets.fromLTRB(16, 12, 16, 100),
      children: [
        _buildStatsCard(),
        const SizedBox(height: 20),
        _buildSearchBar(),
        const SizedBox(height: 16),
        if (_filteredItems.isEmpty)
          _buildEmptyState()
        else
          ..._filteredItems.map((item) => InventoryItemCard(item: item)),
      ],
    );
  }

  Widget _buildStatsCard() {
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: AppColors.primary,
        borderRadius: BorderRadius.circular(20),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'Inventory Status',
            style: TextStyle(color: Colors.white70, fontSize: 13),
          ),
          const SizedBox(height: 6),
          Text(
            '$_expiringSoonCount items expiring soon',
            style: const TextStyle(
              color: Colors.white,
              fontSize: 20,
              fontWeight: FontWeight.w700,
            ),
          ),
          const SizedBox(height: 18),
          Row(
            children: [
              Expanded(
                child: _statColumn(
                  'Est. Value',
                  'PKR ${_totalInventoryValue.toStringAsFixed(0)}',
                ),
              ),
              Container(width: 1, height: 32, color: Colors.white24),
              Expanded(
                child: _statColumn('Total Items', '${_allItems.length}'),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _statColumn(String label, String value) {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 8),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            label,
            style: const TextStyle(color: Colors.white70, fontSize: 11),
          ),
          const SizedBox(height: 2),
          Text(
            value,
            style: const TextStyle(
              color: Colors.white,
              fontSize: 15,
              fontWeight: FontWeight.w600,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildSearchBar() {
    return Row(
      children: [
        Expanded(
          child: TextField(
            controller: _searchController,
            style: const TextStyle(color: AppColors.textPrimary, fontSize: 14),
            decoration: const InputDecoration(
              hintText: 'Search pantry...',
              prefixIcon: Icon(Icons.search, color: AppColors.textSecondary),
            ),
          ),
        ),
        const SizedBox(width: 10),
        Container(
          decoration: BoxDecoration(
            color: AppColors.surface,
            borderRadius: BorderRadius.circular(12),
          ),
          child: IconButton(
            icon: const Icon(Icons.tune, color: AppColors.textSecondary),
            onPressed: () {
              // TODO: wire up storage_status / expiring_within_days filter sheet
            },
          ),
        ),
      ],
    );
  }

  Widget _buildEmptyState() {
    return Padding(
      padding: const EdgeInsets.only(top: 60),
      child: Column(
        children: [
          Icon(
            Icons.inventory_2_outlined,
            size: 48,
            color: AppColors.textSecondary,
          ),
          const SizedBox(height: 12),
          const Text(
            'Your pantry is empty',
            style: TextStyle(color: AppColors.textSecondary, fontSize: 14),
          ),
          const SizedBox(height: 4),
          const Text(
            'Scan a receipt to get started',
            style: TextStyle(color: AppColors.textSecondary, fontSize: 12.5),
          ),
        ],
      ),
    );
  }
}
