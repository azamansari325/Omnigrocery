class InventoryItem {
  final int id;
  final String itemName;
  final int quantity;
  final double price;
  final String storageStatus;
  final DateTime purchaseDate;
  final DateTime? expiryDate;
  final bool isConsumed;

  InventoryItem({
    required this.id,
    required this.itemName,
    required this.quantity,
    required this.price,
    required this.storageStatus,
    required this.purchaseDate,
    this.expiryDate,
    required this.isConsumed,
  });

  factory InventoryItem.fromJson(Map<String, dynamic> json) {
    return InventoryItem(
      id: json['id'],
      itemName: json['item_name'] ?? '',
      quantity: json['quantity'] ?? 1,
      price: (json['price'] ?? 0).toDouble(),
      storageStatus: json['storage_status'] ?? 'Pantry',
      purchaseDate: DateTime.parse(json['purchase_date']),
      expiryDate: json['expiry_date'] != null
          ? DateTime.parse(json['expiry_date'])
          : null,
      isConsumed: json['is_consumed'] ?? false,
    );
  }

  /// Days remaining until expiry. Null if no expiry date is known.
  int? get daysUntilExpiry {
    if (expiryDate == null) return null;
    final today = DateTime.now();
    final todayDateOnly = DateTime(today.year, today.month, today.day);
    return expiryDate!.difference(todayDateOnly).inDays;
  }
}
