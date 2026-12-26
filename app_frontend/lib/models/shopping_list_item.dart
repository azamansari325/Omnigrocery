class ShoppingListItem {
  final int id;
  final String itemName;
  final int quantity;
  final String? notes;
  final bool isPurchased;
  final bool isSuggested;

  ShoppingListItem({
    required this.id,
    required this.itemName,
    required this.quantity,
    this.notes,
    required this.isPurchased,
    required this.isSuggested,
  });

  factory ShoppingListItem.fromJson(Map<String, dynamic> json) {
    return ShoppingListItem(
      id: json['id'],
      itemName: json['item_name'] ?? '',
      quantity: json['quantity'] ?? 1,
      notes: json['notes'],
      isPurchased: json['is_purchased'] ?? false,
      isSuggested: json['is_suggested'] ?? false,
    );
  }
}
