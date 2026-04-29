# generate_sample_data.py
"""Generate sample transaction data for testing"""

import json
import random
from datetime import datetime, timedelta
import os

# Sample data
merchants = {
    'Dining': ['Starbucks', 'McDonald\'s', 'Chipotle', 'Pizza Hut', 'Subway', 'Panera'],
    'Transportation': ['Uber', 'Lyft', 'Shell Gas', 'Chevron', 'BP Gas Station'],
    'Entertainment': ['Netflix', 'Spotify', 'Amazon Prime', 'Movie Theater', 'Xbox Live'],
    'Groceries': ['Walmart', 'Target', 'Whole Foods', 'Trader Joe\'s', 'Safeway'],
    'Utilities': ['Electric Bill', 'Water Bill', 'Internet Comcast', 'Phone Bill Verizon'],
    'Shopping': ['Amazon', 'Nike', 'Zara', 'Best Buy', 'Apple Store', 'IKEA'],
    'Health': ['CVS Pharmacy', 'Walgreens', 'Gym Membership', 'Doctor Visit'],
    'Income': ['Salary Deposit', 'Freelance Payment', 'Bonus']
}

def generate_transactions(num_days=90, transactions_per_day=3):
    """Generate sample transactions"""
    transactions = []
    start_date = datetime.now() - timedelta(days=num_days)
    
    for day in range(num_days):
        date = start_date + timedelta(days=day)
        
        # Generate random number of transactions per day
        for _ in range(random.randint(1, transactions_per_day)):
            category = random.choice(list(merchants.keys()))
            merchant = random.choice(merchants[category])
            
            # Generate amount based on category
            if category == 'Income':
                amount = random.choice([3000, 5000, 500, 1000, 2000])  # Positive
            elif category == 'Utilities':
                amount = -random.randint(50, 200)
            elif category == 'Groceries':
                amount = -random.uniform(30, 150)
            elif category == 'Dining':
                amount = -random.uniform(5, 50)
            elif category == 'Shopping':
                amount = -random.uniform(20, 300)
            elif category == 'Transportation':
                amount = -random.uniform(5, 80)
            elif category == 'Entertainment':
                amount = -random.uniform(10, 60)
            else:
                amount = -random.uniform(10, 100)
            
            transaction = {
                'transaction_id': f'txn_{len(transactions) + 1}',
                'date': date.strftime('%Y-%m-%d'),
                'name': merchant,
                'amount': round(amount, 2),
                'category': [category],
                'pending': False,
                'institution': 'Sample Bank'
            }
            
            transactions.append(transaction)
    
    return transactions

def main():
    print("🎲 Generating sample transaction data...\n")
    
    # Generate transactions
    transactions = generate_transactions(num_days=90, transactions_per_day=3)
    
    # Create data directory if it doesn't exist
    os.makedirs('data', exist_ok=True)
    
    # Save to JSON file
    output_file = 'data/sample_transactions.json'
    with open(output_file, 'w') as f:
        json.dump(transactions, f, indent=2)
    
    # Show statistics
    income = sum(t['amount'] for t in transactions if t['amount'] > 0)
    expenses = abs(sum(t['amount'] for t in transactions if t['amount'] < 0))
    
    print(f"✅ Generated {len(transactions)} sample transactions")
    print(f"📅 Date range: {transactions[0]['date']} to {transactions[-1]['date']}")
    print(f"💰 Total income: ${income:,.2f}")
    print(f"💸 Total expenses: ${expenses:,.2f}")
    print(f"📈 Net: ${income - expenses:,.2f}")
    print(f"\n📁 Saved to: {output_file}")
    
    # Show sample transactions
    print(f"\n📋 Sample transactions:")
    for txn in transactions[:5]:
        sign = '+' if txn['amount'] > 0 else ''
        print(f"  {txn['date']} | {txn['name']:30s} | {sign}${txn['amount']:>8.2f} | {txn['category'][0]}")

if __name__ == "__main__":
    main()