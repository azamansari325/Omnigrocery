class CompareItemResult {
  final String itemName;
  final String? matchedProduct;
  final double? price;
  final bool found;

  CompareItemResult({
    required this.itemName,
    this.matchedProduct,
    this.price,
    required this.found,
  });

  factory CompareItemResult.fromJson(Map<String, dynamic> json) {
    return CompareItemResult(
      itemName: json['item_name'] ?? '',
      matchedProduct: json['matched_product'],
      price: json['price'] != null ? (json['price'] as num).toDouble() : null,
      found: json['found'] ?? false,
    );
  }
}

class CompareStoreResult {
  final String storeName;
  final double total;
  final int itemsFound;
  final int itemsMissing;
  final List<CompareItemResult> items;

  CompareStoreResult({
    required this.storeName,
    required this.total,
    required this.itemsFound,
    required this.itemsMissing,
    required this.items,
  });

  factory CompareStoreResult.fromJson(Map<String, dynamic> json) {
    return CompareStoreResult(
      storeName: json['store_name'] ?? '',
      total: (json['total'] ?? 0).toDouble(),
      itemsFound: json['items_found'] ?? 0,
      itemsMissing: json['items_missing'] ?? 0,
      items: (json['items'] as List<dynamic>? ?? [])
          .map((j) => CompareItemResult.fromJson(j))
          .toList(),
    );
  }
}

class CompareResult {
  final List<CompareStoreResult> stores;
  final String? cheapestStore;
  final DateTime? lastRefreshed;

  CompareResult({required this.stores, this.cheapestStore, this.lastRefreshed});

  factory CompareResult.fromJson(Map<String, dynamic> json) {
    return CompareResult(
      stores: (json['stores'] as List<dynamic>? ?? [])
          .map((j) => CompareStoreResult.fromJson(j))
          .toList(),
      cheapestStore: json['cheapest_store'],
      lastRefreshed: json['last_refreshed'] != null
          ? DateTime.parse(json['last_refreshed'])
          : null,
    );
  }
}
