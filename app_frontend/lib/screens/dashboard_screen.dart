import 'package:flutter/material.dart';
import '../models/inventory_item.dart';
import '../services/api_service.dart';
import '../theme/app_theme.dart';
import '../widgets/app_bottom_nav.dart';
import '../widgets/inventory_item_card.dart';
import 'receipt_scan_screen.dart';
import '../utils/session_helper.dart';
import 'item_detail_screen.dart';
import 'shopping_list_screen.dart';
import 'budget_screen.dart';
import 'profile_screen.dart';
import 'compare_screen.dart';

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
  String? _selectedStorageStatus;
  int? _selectedExpiringWithinDays;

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
      final data = await _apiService.getInventory(
        storageStatus: _selectedStorageStatus,
        expiringWithinDays: _selectedExpiringWithinDays,
      );
      final items = data.map((json) => InventoryItem.fromJson(json)).where((
        item,
      ) {
        final days = item.daysUntilExpiry;
        return days == null || days >= 0; // hide already-expired items
      }).toList();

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

  bool get _hasActiveFilters =>
      _selectedStorageStatus != null || _selectedExpiringWithinDays != null;

  Future<void> _openFilterSheet() async {
    String? tempStorage = _selectedStorageStatus;
    int? tempExpiring = _selectedExpiringWithinDays;

    await showModalBottomSheet(
      context: context,
      backgroundColor: AppColors.surface,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (context) {
        return StatefulBuilder(
          builder: (context, setModalState) {
            return Padding(
              padding: const EdgeInsets.all(20),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'Filter Inventory',
                    style: TextStyle(
                      color: AppColors.textPrimary,
                      fontSize: 16,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  const SizedBox(height: 20),
                  const Text(
                    'STORAGE LOCATION',
                    style: TextStyle(
                      color: AppColors.textSecondary,
                      fontSize: 11.5,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                  const SizedBox(height: 10),
                  Wrap(
                    spacing: 8,
                    children: [null, 'Pantry', 'Fridge', 'Freezer'].map((
                      option,
                    ) {
                      final label = option ?? 'All';
                      final isSelected = tempStorage == option;
                      return ChoiceChip(
                        label: Text(label),
                        selected: isSelected,
                        onSelected: (_) =>
                            setModalState(() => tempStorage = option),
                        backgroundColor: AppColors.background,
                        selectedColor: AppColors.primary,
                        labelStyle: TextStyle(
                          color: isSelected
                              ? Colors.white
                              : AppColors.textSecondary,
                          fontSize: 12.5,
                        ),
                        side: BorderSide.none,
                      );
                    }).toList(),
                  ),
                  const SizedBox(height: 20),
                  const Text(
                    'EXPIRING WITHIN',
                    style: TextStyle(
                      color: AppColors.textSecondary,
                      fontSize: 11.5,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                  const SizedBox(height: 10),
                  Wrap(
                    spacing: 8,
                    children:
                        [
                          {'label': 'Any time', 'value': null},
                          {'label': '3 days', 'value': 3},
                          {'label': '7 days', 'value': 7},
                          {'label': '30 days', 'value': 30},
                        ].map((option) {
                          final isSelected = tempExpiring == option['value'];
                          return ChoiceChip(
                            label: Text(option['label'] as String),
                            selected: isSelected,
                            onSelected: (_) => setModalState(
                              () => tempExpiring = option['value'] as int?,
                            ),
                            backgroundColor: AppColors.background,
                            selectedColor: AppColors.primary,
                            labelStyle: TextStyle(
                              color: isSelected
                                  ? Colors.white
                                  : AppColors.textSecondary,
                              fontSize: 12.5,
                            ),
                            side: BorderSide.none,
                          );
                        }).toList(),
                  ),
                  const SizedBox(height: 24),
                  Row(
                    children: [
                      Expanded(
                        child: TextButton(
                          onPressed: () {
                            setModalState(() {
                              tempStorage = null;
                              tempExpiring = null;
                            });
                          },
                          child: const Text(
                            'Reset',
                            style: TextStyle(color: AppColors.textSecondary),
                          ),
                        ),
                      ),
                      Expanded(
                        flex: 2,
                        child: ElevatedButton(
                          onPressed: () {
                            setState(() {
                              _selectedStorageStatus = tempStorage;
                              _selectedExpiringWithinDays = tempExpiring;
                            });
                            Navigator.of(context).pop();
                            _loadInventory();
                          },
                          child: const Text('Apply'),
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            );
          },
        );
      },
    );
  }

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        automaticallyImplyLeading: false,
        title: Row(
          children: [
            ClipRRect(
              borderRadius: BorderRadius.circular(8),
              child: Image.asset(
                'assets/images/logo.png',
                width: 40,
                height: 40,
                fit: BoxFit.cover,
              ),
            ),
            const SizedBox(width: 10),
            const Text('OmniGrocery'),
          ],
        ),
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
      floatingActionButton: FloatingActionButton(
        onPressed: () async {
          final uploaded = await Navigator.of(
            context,
          ).push(MaterialPageRoute(builder: (_) => const ReceiptScanScreen()));
          if (uploaded == true) _loadInventory();
        },
        child: const Icon(Icons.add),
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
              Navigator.of(context).push(
                MaterialPageRoute(builder: (_) => const ShoppingListScreen()),
              );
              _loadInventory();
              break;
            case 3:
              Navigator.of(
                context,
              ).push(MaterialPageRoute(builder: (_) => const BudgetScreen()));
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
        Icon(Icons.no_food_outlined, size: 48, color: AppColors.textSecondary),
        const SizedBox(height: 12),
        Center(
          child: Text(
            'Items not found!',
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
          ..._filteredItems.map(
            (item) => InventoryItemCard(
              item: item,
              onTap: () async {
                final updated = await Navigator.of(context).push(
                  MaterialPageRoute(
                    builder: (_) => ItemDetailScreen(item: item),
                  ),
                );
                if (updated == true) _loadInventory();
              },
            ),
          ),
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
            icon: Icon(
              Icons.tune,
              color: _hasActiveFilters
                  ? AppColors.primary
                  : AppColors.textSecondary,
            ),
            onPressed: _openFilterSheet,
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
