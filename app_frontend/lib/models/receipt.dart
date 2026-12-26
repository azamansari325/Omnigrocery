import 'inventory_item.dart';

class Receipt {
  final int id;
  final String? shopName;
  final double totalAmount;
  final DateTime scannedAt;
  final String? imagePath;
  final List<InventoryItem> items;

  Receipt({
    required this.id,
    this.shopName,
    required this.totalAmount,
    required this.scannedAt,
    this.imagePath,
    required this.items,
  });

  factory Receipt.fromJson(Map<String, dynamic> json) {
    return Receipt(
      id: json['id'],
      shopName: json['shop_name'],
      totalAmount: (json['total_amount'] ?? 0).toDouble(),
      scannedAt: DateTime.parse(json['scanned_at']),
      imagePath: json['image_path'],
      items: (json['items'] as List<dynamic>? ?? [])
          .map((j) => InventoryItem.fromJson(j))
          .toList(),
    );
  }
}
