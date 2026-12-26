import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import '../models/inventory_item.dart';
import '../services/api_service.dart';
import '../theme/app_theme.dart';
import '../utils/session_helper.dart';
import '../widgets/primary_button.dart';
import '../widgets/app_bottom_nav.dart';
import 'dashboard_screen.dart';
import 'receipt_scan_screen.dart';
import 'shopping_list_screen.dart';
import 'budget_screen.dart';
import 'profile_screen.dart';
import 'compare_screen.dart';

class ItemDetailScreen extends StatefulWidget {
  final InventoryItem item;

  const ItemDetailScreen({super.key, required this.item});

  @override
  State<ItemDetailScreen> createState() => _ItemDetailScreenState();
}

class _ItemDetailScreenState extends State<ItemDetailScreen> {
  final ApiService _apiService = ApiService();

  late String _storageStatus;
  late bool _isConsumed;
  late int _quantity;
  bool _isSaving = false;

  static const _storageOptions = ['Pantry', 'Fridge', 'Freezer'];

  @override
  void initState() {
    super.initState();
    _storageStatus = widget.item.storageStatus;
    _isConsumed = widget.item.isConsumed;
    _quantity = widget.item.quantity;
  }

  bool get _hasChanges =>
      _storageStatus != widget.item.storageStatus ||
      _isConsumed != widget.item.isConsumed ||
      _quantity != widget.item.quantity;

  Future<void> _save() async {
    if (!_hasChanges) {
      Navigator.of(context).pop();
      return;
    }

    setState(() => _isSaving = true);

    final updates = <String, dynamic>{};
    if (_storageStatus != widget.item.storageStatus) {
      updates['storage_status'] = _storageStatus;
    }
    if (_isConsumed != widget.item.isConsumed) {
      updates['is_consumed'] = _isConsumed;
    }
    if (_quantity != widget.item.quantity) {
      updates['quantity'] = _quantity;
    }

    try {
      await _apiService.patchInventoryItem(widget.item.id, updates);
      if (!mounted) return;
      Navigator.of(context).pop(true); // true tells Dashboard to refresh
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
      setState(() => _isSaving = false);
    }
  }

  Future<void> _confirmDelete() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        backgroundColor: AppColors.surface,
        title: const Text(
          'Delete Item?',
          style: TextStyle(color: AppColors.textPrimary),
        ),
        content: Text(
          'This will permanently remove "${widget.item.itemName}" from your inventory. This cannot be undone.',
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
              'Delete',
              style: TextStyle(color: AppColors.expiryUrgent),
            ),
          ),
        ],
      ),
    );

    if (confirmed == true) {
      await _deleteItem();
    }
  }

  Future<void> _deleteItem() async {
    setState(() => _isSaving = true);

    try {
      await _apiService.deleteInventoryItem(widget.item.id);
      if (!mounted) return;
      Navigator.of(context).pop(true); // tells Dashboard to refresh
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
      setState(() => _isSaving = false);
    }
  }

  IconData _storageIcon(String status) {
    switch (status) {
      case 'Fridge':
        return Icons.kitchen_outlined;
      case 'Freezer':
        return Icons.ac_unit;
      default:
        return Icons.inventory_2_outlined;
    }
  }

  @override
  Widget build(BuildContext context) {
    final item = widget.item;
    final dateFormat = DateFormat('MMM d, yyyy');

    return Scaffold(
      appBar: AppBar(
        title: Row(children: [const Text('Item Details')]),
        actions: [
          IconButton(
            icon: const Icon(
              Icons.delete_outline,
              color: AppColors.expiryUrgent,
            ),
            onPressed: _isSaving ? null : _confirmDelete,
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
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          _buildHeaderCard(item),
          const SizedBox(height: 20),
          _buildQuantitySection(),
          const SizedBox(height: 20),
          _buildStorageSection(),
          const SizedBox(height: 20),
          _buildDatesSection(item, dateFormat),
          const SizedBox(height: 20),
          _buildConsumedSection(),
          const SizedBox(height: 28),
          PrimaryButton(
            label: 'Save Changes',
            isLoading: _isSaving,
            onPressed: _save,
          ),
        ],
      ),
      bottomNavigationBar: AppBottomNav(
        currentIndex: 0,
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
              Navigator.of(
                context,
              ).push(MaterialPageRoute(builder: (_) => const CompareScreen()));
              break;
          }
        },
      ),
    );
  }

  Widget _buildHeaderCard(InventoryItem item) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(16),
      ),
      child: Row(
        children: [
          Container(
            width: 52,
            height: 52,
            decoration: BoxDecoration(
              color: AppColors.secondary.withOpacity(0.15),
              borderRadius: BorderRadius.circular(14),
            ),
            child: Icon(
              _storageIcon(_storageStatus),
              color: AppColors.secondary,
              size: 26,
            ),
          ),
          const SizedBox(width: 14),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  item.itemName,
                  style: const TextStyle(
                    color: AppColors.textPrimary,
                    fontSize: 17,
                    fontWeight: FontWeight.w700,
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  'PKR ${item.price.toStringAsFixed(0)}',
                  style: const TextStyle(
                    color: AppColors.textSecondary,
                    fontSize: 13,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _sectionLabel(String text) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Text(
        text,
        style: const TextStyle(
          color: AppColors.textSecondary,
          fontSize: 12.5,
          fontWeight: FontWeight.w600,
        ),
      ),
    );
  }

  Widget _buildQuantitySection() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        _sectionLabel('QUANTITY'),
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
          decoration: BoxDecoration(
            color: AppColors.surface,
            borderRadius: BorderRadius.circular(14),
          ),
          child: Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              const Text(
                'Amount',
                style: TextStyle(color: AppColors.textPrimary, fontSize: 14),
              ),
              Row(
                children: [
                  _stepperButton(Icons.remove, () {
                    if (_quantity > 1) setState(() => _quantity--);
                  }),
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 16),
                    child: Text(
                      '$_quantity',
                      style: const TextStyle(
                        color: AppColors.textPrimary,
                        fontSize: 16,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ),
                  _stepperButton(Icons.add, () => setState(() => _quantity++)),
                ],
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _stepperButton(IconData icon, VoidCallback onTap) {
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(20),
      child: Container(
        width: 32,
        height: 32,
        decoration: BoxDecoration(
          color: AppColors.background,
          borderRadius: BorderRadius.circular(20),
        ),
        child: Icon(icon, size: 16, color: AppColors.textPrimary),
      ),
    );
  }

  Widget _buildStorageSection() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        _sectionLabel('STORAGE LOCATION'),
        Row(
          children: _storageOptions.map((option) {
            final isSelected = _storageStatus == option;
            return Expanded(
              child: Padding(
                padding: EdgeInsets.only(
                  right: option != _storageOptions.last ? 8 : 0,
                ),
                child: InkWell(
                  onTap: () => setState(() => _storageStatus = option),
                  borderRadius: BorderRadius.circular(14),
                  child: Container(
                    padding: const EdgeInsets.symmetric(vertical: 14),
                    decoration: BoxDecoration(
                      color: isSelected ? AppColors.primary : AppColors.surface,
                      borderRadius: BorderRadius.circular(14),
                    ),
                    child: Column(
                      children: [
                        Icon(
                          _storageIcon(option),
                          size: 20,
                          color: isSelected
                              ? Colors.white
                              : AppColors.textSecondary,
                        ),
                        const SizedBox(height: 6),
                        Text(
                          option,
                          style: TextStyle(
                            color: isSelected
                                ? Colors.white
                                : AppColors.textSecondary,
                            fontSize: 12.5,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
            );
          }).toList(),
        ),
        if (_storageStatus != widget.item.storageStatus)
          Padding(
            padding: const EdgeInsets.only(top: 10),
            child: Text(
              'Expiry date will be recalculated for $_storageStatus storage.',
              style: const TextStyle(
                color: AppColors.tertiary,
                fontSize: 11.5,
                fontStyle: FontStyle.italic,
              ),
            ),
          ),
      ],
    );
  }

  Widget _buildDatesSection(InventoryItem item, DateFormat dateFormat) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        _sectionLabel('DATES'),
        Container(
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            color: AppColors.surface,
            borderRadius: BorderRadius.circular(14),
          ),
          child: Column(
            children: [
              _dateRow('Purchased', dateFormat.format(item.purchaseDate)),
              const Divider(height: 20, color: AppColors.divider),
              _dateRow(
                'Expires',
                item.expiryDate != null
                    ? dateFormat.format(item.expiryDate!)
                    : 'Not available',
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _dateRow(String label, String value) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      children: [
        Text(
          label,
          style: const TextStyle(
            color: AppColors.textSecondary,
            fontSize: 13.5,
          ),
        ),
        Text(
          value,
          style: const TextStyle(
            color: AppColors.textPrimary,
            fontSize: 13.5,
            fontWeight: FontWeight.w600,
          ),
        ),
      ],
    );
  }

  Widget _buildConsumedSection() {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(14),
      ),
      child: SwitchListTile(
        contentPadding: EdgeInsets.zero,
        activeColor: AppColors.secondary,
        title: const Text(
          'Mark as Consumed',
          style: TextStyle(
            color: AppColors.textPrimary,
            fontSize: 14,
            fontWeight: FontWeight.w600,
          ),
        ),
        subtitle: const Text(
          "Hides this item from your active pantry list",
          style: TextStyle(color: AppColors.textSecondary, fontSize: 12),
        ),
        value: _isConsumed,
        onChanged: (value) => setState(() => _isConsumed = value),
      ),
    );
  }
}
