# src/server.py
"""MCP Server for Financial Tracking"""

import asyncio
import json
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

from analyzer import TransactionAnalyzer
from plaid_client import PlaidClient

# Initialize server
app = Server("finance-tracker")

# Initialize components
plaid_client = PlaidClient()
analyzer = TransactionAnalyzer()

# Load sample data by default
# Load sample data by default
try:
       analyzer.load_from_file(r'C:\Users\iudoe\OneDrive\Desktop\finance-plaid-mcp\data\sample_transactions.json')
except FileNotFoundError:
       pass  # No sample data
except Exception as e:
       pass  # Error loading data


@app.list_tools()
async def list_tools() -> list[Tool]:
    """List available financial tools"""
    return [
        Tool(
            name="monthly_summary",
            description="Get spending summary for a specific month",
            inputSchema={
                "type": "object",
                "properties": {
                    "month": {
                        "type": "string",
                        "description": "Month in YYYY-MM format (e.g., 2025-04). Leave empty for current month."
                    }
                }
            }
        ),
        Tool(
            name="find_subscriptions",
            description="Detect recurring charges and potential subscriptions",
            inputSchema={
                "type": "object",
                "properties": {}
            }
        ),
        Tool(
            name="spending_trends",
            description="Analyze spending trends over the last few months",
            inputSchema={
                "type": "object",
                "properties": {
                    "num_months": {
                        "type": "integer",
                        "description": "Number of months to analyze (default: 3)",
                        "default": 3
                    }
                }
            }
        ),
        Tool(
            name="budget_check",
            description="Check spending against budget limits",
            inputSchema={
                "type": "object",
                "properties": {
                    "budget_limits": {
                        "type": "object",
                        "description": "Budget limits by category (e.g., {'Dining': 500, 'Shopping': 300})"
                    }
                },
                "required": ["budget_limits"]
            }
        ),
        Tool(
            name="top_expenses",
            description="Get the largest expenses",
            inputSchema={
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "description": "Number of top expenses to return (default: 10)",
                        "default": 10
                    }
                }
            }
        ),
        Tool(
            name="search_transactions",
            description="Search transactions by merchant name or category",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search query (merchant name or category)"
                    }
                },
                "required": ["query"]
            }
        )
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    """Handle tool calls from Claude"""
    
    try:
        if name == "monthly_summary":
            result = analyzer.monthly_summary(arguments.get("month"))
            
            text = f"""[info] **Monthly Summary for {result['month']}**

[MONEY] Income: ${result['total_income']:,.2f}
[Expenses] Expenses: ${result['total_expenses']:,.2f}
[Chart] Net: ${result['net']:,.2f}
[Transactions] Transactions: {result['transaction_count']}

**Spending by Category:**
"""
            for category, amount in sorted(result['by_category'].items(), key=lambda x: x[1], reverse=True):
                text += f"- {category}: ${amount:,.2f}\n"
            
            return [TextContent(type="text", text=text)]
        
        elif name == "find_subscriptions":
            subs = analyzer.find_subscriptions()
            
            if not subs:
                return [TextContent(type="text", text="No recurring subscriptions detected.")]
            
            text = "[Refresh] **Detected Subscriptions:**\n\n"
            total_monthly = 0
            
            for sub in subs:
                text += f"**{sub['merchant']}**\n"
                text += f"- Average: ${sub['average_amount']:,.2f}\n"
                text += f"- Frequency: {sub['frequency']} times\n"
                text += f"- Total spent: ${sub['total_spent']:,.2f}\n"
                text += f"- Category: {sub['category']}\n\n"
                
                if sub['frequency'] >= 3:
                    total_monthly += sub['average_amount']
            
            text += f"\n[MONEY] **Estimated monthly subscription cost: ${total_monthly:,.2f}**"
            
            return [TextContent(type="text", text=text)]
        
        elif name == "spending_trends":
            num_months = arguments.get("num_months", 3)
            trends = analyzer.spending_trends(num_months)
            
            text = f"[Trend] **Spending Trends (Last {num_months} Months)**\n\n"
            text += "**Monthly Totals:**\n"
            
            for month, amount in sorted(trends['monthly_totals'].items()):
                text += f"- {month}: ${amount:,.2f}\n"
            
            text += f"\n[Info] Average monthly spending: ${trends['average_monthly']:,.2f}"
            
            return [TextContent(type="text", text=text)]
        
        elif name == "budget_check":
            budget_limits = arguments["budget_limits"]
            results = analyzer.budget_check(budget_limits)
            
            text = "[MONEY] **Budget Check**\n\n"
            
            for category, data in results.items():
                status = "[WARNING] OVER BUDGET" if data['over_budget'] else "[OK] Within budget"
                text += f"**{category}** {status}\n"
                text += f"- Budget: ${data['budget']:,.2f}\n"
                text += f"- Spent: ${data['spent']:,.2f} ({data['percentage']}%)\n"
                text += f"- Remaining: ${data['remaining']:,.2f}\n\n"
            
            return [TextContent(type="text", text=text)]
        
        elif name == "top_expenses":
            limit = arguments.get("limit", 10)
            expenses = analyzer.top_expenses(limit)
            
            text = f"[Expenses] **Top {limit} Expenses**\n\n"
            
            for i, exp in enumerate(expenses, 1):
                text += f"{i}. **{exp['merchant']}** - ${exp['amount']:,.2f}\n"
                text += f"   {exp['date']} | {exp['category']}\n\n"
            
            return [TextContent(type="text", text=text)]
        
        elif name == "search_transactions":
            query = arguments["query"]
            results = analyzer.search_transactions(query)
            
            if not results:
                return [TextContent(type="text", text=f"No transactions found matching '{query}'")]
            
            text = f"[Search] **Search Results for '{query}'** ({len(results)} transactions)\n\n"
            
            for txn in results[:20]:  # Limit to 20 results
                sign = "+" if txn['amount'] > 0 else ""
                text += f"**{txn['merchant']}** - {sign}${abs(txn['amount']):,.2f}\n"
                text += f"{txn['date']} | {txn['category']}\n\n"
            
            if len(results) > 20:
                text += f"\n... and {len(results) - 20} more"
            
            return [TextContent(type="text", text=text)]
        
        else:
            raise ValueError(f"Unknown tool: {name}")
    
    except Exception as e:
        return [TextContent(
            type="text",
            text=f"Error executing {name}: {str(e)}"
        )]


async def main():
    """Run the MCP server"""
    async with stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options()
        )


if __name__ == "__main__":
    print("[Start] Starting Finance Tracker MCP Server...")
    print("[Info] Ready to analyze your finances!\n")
    asyncio.run(main())