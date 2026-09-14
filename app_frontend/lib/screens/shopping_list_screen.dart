import 'package:flutter/material.dart';
import '../models/shopping_list_item.dart';
import '../services/api_service.dart';
import '../theme/app_theme.dart';
import '../utils/session_helper.dart';

class ShoppingListScreen extends StatefulWidget {
  const ShoppingListScreen({super.key});

  @override
  State<ShoppingListScreen> createState() => _ShoppingListScreenState();
}

class _ShoppingListScreenState extends State<ShoppingListScreen> {
  final ApiService _apiService = ApiService();
  final TextEditingController _addController = TextEditingController();

  List<ShoppingListItem> _items = [];
  bool _isLoading = true;
  bool _isAdding = false;
  String? _errorMessage;

  @override
  void initState() {
    super.initState();
    _loadList();
  }

  Future<void> _loadList() async {
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });

    try {
      final data = await _apiService.getShoppingList();
      setState(() {
        _items = data.map((json) => ShoppingListItem.fromJson(json)).toList();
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

  Future<void> _addItem() async {
    final name = _addController.text.trim();
    if (name.isEmpty) return;

    setState(() => _isAdding = true);
    _addController.clear();

    try {
      await _apiService.addShoppingListItem(name);
      await _loadList();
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
    } finally {
      if (mounted) setState(() => _isAdding = false);
    }
  }

  Future<void> _togglePurchased(ShoppingListItem item) async {
    // Optimistic update -- flip it locally first so the UI feels instant,
    // then confirm with the server.
    setState(() {
      final index = _items.indexWhere((i) => i.id == item.id);
      _items[index] = ShoppingListItem(
        id: item.id,
        itemName: item.itemName,
        quantity: item.quantity,
        notes: item.notes,
        isPurchased: !item.isPurchased,
        isSuggested: item.isSuggested,
      );
    });

    try {
      await _apiService.patchShoppingListItem(item.id, {
        'is_purchased': !item.isPurchased,
      });
    } on AuthException {
      if (!mounted) return;
      await handleSessionExpired(context);
    } catch (e) {
      // Revert on failure
      await _loadList();
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(e.toString().replaceFirst('ApiException: ', '')),
        ),
      );
    }
  }

  Future<void> _deleteItem(ShoppingListItem item) async {
    try {
      await _apiService.deleteShoppingListItem(item.id);
      setState(() => _items.removeWhere((i) => i.id == item.id));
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

  @override
  void dispose() {
    _addController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final toBuy = _items.where((i) => !i.isPurchased).toList();
    final purchased = _items.where((i) => i.isPurchased).toList();

    return Scaffold(
      appBar: AppBar(title: const Text('Shopping List')),
      body: Column(
        children: [
          _buildAddBar(),
          Expanded(
            child: RefreshIndicator(
              onRefresh: _loadList,
              color: AppColors.primary,
              backgroundColor: AppColors.surface,
              child: _isLoading
                  ? const Center(
                      child: CircularProgressIndicator(
                        color: AppColors.primary,
                      ),
                    )
                  : _errorMessage != null
                  ? _buildErrorState()
                  : _buildListContent(toBuy, purchased),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildAddBar() {
    return Padding(
      padding: const EdgeInsets.all(16),
      child: Row(
        children: [
          Expanded(
            child: TextField(
              controller: _addController,
              style: const TextStyle(
                color: AppColors.textPrimary,
                fontSize: 14,
              ),
              decoration: const InputDecoration(
                hintText: 'Add an item...',
                prefixIcon: Icon(Icons.add, color: AppColors.textSecondary),
              ),
              onSubmitted: (_) => _addItem(),
            ),
          ),
          const SizedBox(width: 10),
          Container(
            decoration: BoxDecoration(
              color: AppColors.primary,
              borderRadius: BorderRadius.circular(12),
            ),
            child: IconButton(
              icon: _isAdding
                  ? const SizedBox(
                      width: 18,
                      height: 18,
                      child: CircularProgressIndicator(
                        strokeWidth: 2,
                        color: Colors.white,
                      ),
                    )
                  : const Icon(Icons.arrow_upward, color: Colors.white),
              onPressed: _isAdding ? null : _addItem,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildErrorState() {
    return ListView(
      children: [
        const SizedBox(height: 80),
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
            onPressed: _loadList,
            child: const Text(
              'Retry',
              style: TextStyle(color: AppColors.primary),
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildListContent(
    List<ShoppingListItem> toBuy,
    List<ShoppingListItem> purchased,
  ) {
    if (toBuy.isEmpty && purchased.isEmpty) {
      return ListView(
        children: [
          const SizedBox(height: 80),
          Icon(
            Icons.shopping_cart_outlined,
            size: 48,
            color: AppColors.textSecondary,
          ),
          const SizedBox(height: 12),
          const Center(
            child: Text(
              'Your shopping list is empty',
              style: TextStyle(color: AppColors.textSecondary, fontSize: 14),
            ),
          ),
        ],
      );
    }

    return ListView(
      padding: const EdgeInsets.fromLTRB(16, 0, 16, 24),
      children: [
        ...toBuy.map((item) => _buildItemTile(item)),
        if (purchased.isNotEmpty) ...[
          const SizedBox(height: 12),
          Text(
            'PURCHASED (${purchased.length})',
            style: const TextStyle(
              color: AppColors.textSecondary,
              fontSize: 11.5,
              fontWeight: FontWeight.w600,
            ),
          ),
          const SizedBox(height: 8),
          ...purchased.map((item) => _buildItemTile(item)),
        ],
      ],
    );
  }

  Widget _buildItemTile(ShoppingListItem item) {
    return Dismissible(
      key: ValueKey(item.id),
      direction: DismissDirection.endToStart,
      background: Container(
        alignment: Alignment.centerRight,
        padding: const EdgeInsets.only(right: 20),
        margin: const EdgeInsets.only(bottom: 10),
        decoration: BoxDecoration(
          color: AppColors.expiryUrgent.withOpacity(0.15),
          borderRadius: BorderRadius.circular(14),
        ),
        child: const Icon(Icons.delete_outline, color: AppColors.expiryUrgent),
      ),
      onDismissed: (_) => _deleteItem(item),
      child: Container(
        margin: const EdgeInsets.only(bottom: 10),
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
        decoration: BoxDecoration(
          color: AppColors.surface,
          borderRadius: BorderRadius.circular(14),
        ),
        child: CheckboxListTile(
          contentPadding: EdgeInsets.zero,
          activeColor: AppColors.secondary,
          controlAffinity: ListTileControlAffinity.leading,
          value: item.isPurchased,
          onChanged: (_) => _togglePurchased(item),
          title: Row(
            children: [
              Expanded(
                child: Text(
                  item.itemName,
                  style: TextStyle(
                    color: item.isPurchased
                        ? AppColors.textSecondary
                        : AppColors.textPrimary,
                    fontSize: 14.5,
                    fontWeight: FontWeight.w600,
                    decoration: item.isPurchased
                        ? TextDecoration.lineThrough
                        : null,
                  ),
                ),
              ),
              if (item.isSuggested && !item.isPurchased)
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 8,
                    vertical: 3,
                  ),
                  decoration: BoxDecoration(
                    color: AppColors.tertiary.withOpacity(0.15),
                    borderRadius: BorderRadius.circular(10),
                  ),
                  child: const Text(
                    'Suggested',
                    style: TextStyle(
                      color: AppColors.tertiary,
                      fontSize: 10,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ),
            ],
          ),
          subtitle: item.notes != null
              ? Text(
                  item.notes!,
                  style: const TextStyle(
                    color: AppColors.textSecondary,
                    fontSize: 12,
                  ),
                )
              : (item.quantity > 1
                    ? Text(
                        'Qty ${item.quantity}',
                        style: const TextStyle(
                          color: AppColors.textSecondary,
                          fontSize: 12,
                        ),
                      )
                    : null),
        ),
      ),
    );
  }
}
