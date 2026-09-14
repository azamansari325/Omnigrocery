class Budget {
  final double monthlyLimit;
  final double currentMonthSpent;
  final double remaining;
  final double percentUsed;
  final String alertLevel;

  Budget({
    required this.monthlyLimit,
    required this.currentMonthSpent,
    required this.remaining,
    required this.percentUsed,
    required this.alertLevel,
  });

  factory Budget.fromJson(Map<String, dynamic> json) {
    return Budget(
      monthlyLimit: (json['monthly_limit'] ?? 0).toDouble(),
      currentMonthSpent: (json['current_month_spent'] ?? 0).toDouble(),
      remaining: (json['remaining'] ?? 0).toDouble(),
      percentUsed: (json['percent_used'] ?? 0).toDouble(),
      alertLevel: json['alert_level'] ?? 'safe',
    );
  }
}

class CategorySpending {
  final String category;
  final double amount;

  CategorySpending({required this.category, required this.amount});

  factory CategorySpending.fromJson(Map<String, dynamic> json) {
    return CategorySpending(
      category: json['category'] ?? 'Uncategorized',
      amount: (json['amount'] ?? 0).toDouble(),
    );
  }
}