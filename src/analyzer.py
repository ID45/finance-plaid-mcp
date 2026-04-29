# src/analyzer.py
"""Analyze financial transactions"""

import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from collections import defaultdict


class TransactionAnalyzer:
    """Analyzes transaction data to provide financial insights"""
    
    def __init__(self, transactions: List[Dict] = None):
        """
        Initialize analyzer with transactions
        
        Args:
            transactions: List of transaction dictionaries from Plaid or sample data
        """
        self.transactions = transactions or []
        print(f"[INFO] Analyzer initialized with {len(self.transactions)} transactions")
    
    def load_from_file(self, filepath: str):
        """Load transactions from JSON file"""
        with open(filepath, 'r') as f:
            self.transactions = json.load(f)
        print(f"[File] Loaded {len(self.transactions)} transactions from {filepath}")
    
    def monthly_summary(self, month: str = None) -> Dict:
        """
        Get spending summary for a specific month
        
        Args:
            month: Month in YYYY-MM format (default: current month)
            
        Returns:
            Dictionary with income, expenses, net, and category breakdown
        """
        if month is None:
            month = datetime.now().strftime('%Y-%m')
        
        # Filter transactions for this month
        month_txns = [
            t for t in self.transactions 
            if t['date'].startswith(month)
        ]
        
        # Calculate totals
        income = sum(t['amount'] for t in month_txns if t['amount'] > 0)
        expenses = abs(sum(t['amount'] for t in month_txns if t['amount'] < 0))
        net = income - expenses
        
        # Group by category
        by_category = defaultdict(float)
        for txn in month_txns:
            if txn['amount'] < 0:  # Only expenses
                category = txn['category'][0] if txn['category'] else 'Uncategorized'
                by_category[category] += abs(txn['amount'])
        
        return {
            'month': month,
            'total_income': round(income, 2),
            'total_expenses': round(expenses, 2),
            'net': round(net, 2),
            'by_category': dict(by_category),
            'transaction_count': len(month_txns)
        }
    
    def find_subscriptions(self, min_occurrences: int = 2) -> List[Dict]:
        """
        Detect recurring charges (potential subscriptions)
        
        Args:
            min_occurrences: Minimum number of times to appear to be considered subscription
            
        Returns:
            List of subscription dictionaries
        """
        # Group by merchant name
        merchant_txns = defaultdict(list)
        for txn in self.transactions:
            if txn['amount'] < 0:  # Only expenses
                merchant_txns[txn['name']].append(txn)
        
        subscriptions = []
        
        for merchant, txns in merchant_txns.items():
            if len(txns) < min_occurrences:
                continue
            
            # Calculate average amount
            amounts = [abs(t['amount']) for t in txns]
            avg_amount = sum(amounts) / len(amounts)
            
            # Check if amounts are similar (within 20% variance)
            variance = max(amounts) - min(amounts)
            if variance / avg_amount > 0.2 and len(txns) < 5:
                continue  # Too much variance, probably not a subscription
            
            subscriptions.append({
                'merchant': merchant,
                'frequency': len(txns),
                'average_amount': round(avg_amount, 2),
                'total_spent': round(sum(amounts), 2),
                'category': txns[0]['category'][0] if txns[0]['category'] else 'Uncategorized'
            })
        
        # Sort by total spent
        subscriptions.sort(key=lambda x: x['total_spent'], reverse=True)
        return subscriptions
    
    def spending_trends(self, num_months: int = 3) -> Dict:
        """
        Analyze spending trends over time
        
        Args:
            num_months: Number of recent months to analyze
            
        Returns:
            Dictionary with monthly totals and category trends
        """
        # Get date range
        end_date = datetime.now()
        start_date = end_date - timedelta(days=num_months * 30)
        
        # Filter recent transactions
        recent = [
            t for t in self.transactions
            if datetime.strptime(t['date'], '%Y-%m-%d') >= start_date
        ]
        
        # Group by month
        monthly_totals = defaultdict(float)
        category_by_month = defaultdict(lambda: defaultdict(float))
        
        for txn in recent:
            if txn['amount'] < 0:  # Only expenses
                month = txn['date'][:7]  # YYYY-MM
                amount = abs(txn['amount'])
                monthly_totals[month] += amount
                
                category = txn['category'][0] if txn['category'] else 'Uncategorized'
                category_by_month[month][category] += amount
        
        # Calculate average
        avg_monthly = sum(monthly_totals.values()) / len(monthly_totals) if monthly_totals else 0
        
        return {
            'monthly_totals': dict(monthly_totals),
            'category_trends': {k: dict(v) for k, v in category_by_month.items()},
            'average_monthly': round(avg_monthly, 2)
        }
    
    def budget_check(self, budget_limits: Dict[str, float]) -> Dict:
        """
        Compare spending against budget limits
        
        Args:
            budget_limits: Dictionary of category: limit pairs
            
        Returns:
            Dictionary with budget status per category
        """
        current_month = datetime.now().strftime('%Y-%m')
        month_txns = [
            t for t in self.transactions 
            if t['date'].startswith(current_month) and t['amount'] < 0
        ]
        
        # Calculate spending by category
        spending = defaultdict(float)
        for txn in month_txns:
            category = txn['category'][0] if txn['category'] else 'Uncategorized'
            spending[category] += abs(txn['amount'])
        
        # Compare to budget
        results = {}
        for category, limit in budget_limits.items():
            spent = spending.get(category, 0)
            remaining = limit - spent
            percentage = (spent / limit * 100) if limit > 0 else 0
            
            results[category] = {
                'budget': limit,
                'spent': round(spent, 2),
                'remaining': round(remaining, 2),
                'percentage': round(percentage, 1),
                'over_budget': spent > limit
            }
        
        return results
    
    def top_expenses(self, limit: int = 10) -> List[Dict]:
        """Get largest expenses"""
        expenses = [t for t in self.transactions if t['amount'] < 0]
        expenses.sort(key=lambda x: x['amount'])  # Most negative first
        
        return [
            {
                'date': t['date'],
                'merchant': t['name'],
                'amount': abs(t['amount']),
                'category': t['category'][0] if t['category'] else 'Uncategorized'
            }
            for t in expenses[:limit]
        ]
    
    def search_transactions(self, query: str) -> List[Dict]:
        """Search transactions by merchant name or category"""
        query_lower = query.lower()
        
        matches = [
            t for t in self.transactions
            if query_lower in t['name'].lower() or
               any(query_lower in cat.lower() for cat in t.get('category', []))
        ]
        
        return [
            {
                'date': t['date'],
                'merchant': t['name'],
                'amount': t['amount'],
                'category': t['category'][0] if t['category'] else 'Uncategorized'
            }
            for t in matches
        ]


# Test function
if __name__ == "__main__":
    # Load sample data
    analyzer = TransactionAnalyzer()
    analyzer.load_from_file('data/sample_transactions.json')
    
    # Test monthly summary
    print("\n[info] MONTHLY SUMMARY:")
    summary = analyzer.monthly_summary()
    print(f"Month: {summary['month']}")
    print(f"Income: ${summary['total_income']:,.2f}")
    print(f"Expenses: ${summary['total_expenses']:,.2f}")
    print(f"Net: ${summary['net']:,.2f}")
    
    print("\n[Refresh] SUBSCRIPTIONS:")
    subs = analyzer.find_subscriptions()
    for sub in subs[:5]:
        print(f"  {sub['merchant']:30s} - ${sub['average_amount']:>8.2f} x {sub['frequency']} = ${sub['total_spent']:>8.2f}")
    
    print("\n[Expenses] TOP EXPENSES:")
    top = analyzer.top_expenses(5)
    for expense in top:
        print(f"  {expense['date']} | {expense['merchant']:30s} | ${expense['amount']:>8.2f}")