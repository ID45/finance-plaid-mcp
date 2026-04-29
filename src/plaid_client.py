# src/plaid_client.py
import plaid
from plaid.api import plaid_api
from plaid.model.products import Products
from plaid.model.country_code import CountryCode
from plaid.model.link_token_create_request import LinkTokenCreateRequest
from plaid.model.link_token_create_request_user import LinkTokenCreateRequestUser
from plaid.model.item_public_token_exchange_request import ItemPublicTokenExchangeRequest
from plaid.model.transactions_get_request import TransactionsGetRequest
from plaid.model.transactions_get_request_options import TransactionsGetRequestOptions
from plaid.model.accounts_get_request import AccountsGetRequest
from datetime import datetime, timedelta
from typing import List, Dict
import json
import os

from config import PLAID_CLIENT_ID, PLAID_SECRET, PLAID_ENV, DATA_DIR


class PlaidClient:
    """Client for interacting with Plaid API"""
    
    def __init__(self):
        # Configure Plaid client
        configuration = plaid.Configuration(
            host=self._get_plaid_host(),
            api_key={
                'clientId': PLAID_CLIENT_ID,
                'secret': PLAID_SECRET,
            }
        )
        
        api_client = plaid.ApiClient(configuration)
        self.client = plaid_api.PlaidApi(api_client)
        
        # Path to store access tokens
        self.tokens_file = os.path.join(DATA_DIR, 'plaid_tokens.json')
        self.access_tokens = self._load_tokens()
        
        print(f"[OK] Plaid client initialized ({PLAID_ENV} environment)")
    
    def _get_plaid_host(self) -> str:
        """Get Plaid API host based on environment"""
        hosts = {
            'sandbox': 'https://sandbox.plaid.com',
            'development': 'https://development.plaid.com',
            'production': 'https://production.plaid.com'
        }
        return hosts.get(PLAID_ENV, 'https://sandbox.plaid.com')

    def _load_tokens(self) -> Dict[str, str]:
        """Load saved access tokens"""
        if os.path.exists(self.tokens_file):
            with open(self.tokens_file, 'r') as f:
                return json.load(f)
        return {}
    
    def _save_tokens(self):
        """Save access tokens to file"""
        with open(self.tokens_file, 'w') as f:
            json.dump(self.access_tokens, f, indent=2)
        print(f"[OK] Tokens saved to {self.tokens_file}")
    
    def create_link_token(self, user_id: str = "user-1") -> str:
        """
        Create a Link token for Plaid Link initialization
        
        Returns: link_token (string) - Use this to initialize Plaid Link
        """
        try:
            request = LinkTokenCreateRequest(
                user=LinkTokenCreateRequestUser(client_user_id=user_id),
                client_name="Finance Tracker MCP",
                products=[Products("transactions")],
                country_codes=[CountryCode("US")],
                language='en'
            )
            
            response = self.client.link_token_create(request)
            link_token = response['link_token']
            
            print(f"[OK] Link token created: {link_token[:20]}...")
            return link_token
            
        except plaid.ApiException as e:
            print(f"[ERROR] Error creating link token: {e}")
            raise
    
    def exchange_public_token(self, public_token: str, institution_name: str = "Bank") -> str:
        """
        Exchange public token for access token
        
        Args:
            public_token: Token from Plaid Link
            institution_name: Name for this bank connection
            
        Returns: access_token
        """
        try:
            request = ItemPublicTokenExchangeRequest(public_token=public_token)
            response = self.client.item_public_token_exchange(request)
            
            access_token = response['access_token']
            item_id = response['item_id']
            
            # Save token
            self.access_tokens[institution_name] = {
                'access_token': access_token,
                'item_id': item_id,
                'added_at': datetime.now().isoformat()
            }
            self._save_tokens()
            
            print(f"[OK] Access token saved for {institution_name}")
            return access_token
            
        except plaid.ApiException as e:
            print(f"[ERROR] Error exchanging token: {e}")
            raise
    
    def get_transactions(
        self,
        start_date: datetime = None,
        end_date: datetime = None,
        account_ids: List[str] = None
    ) -> List[Dict]:
        """
        Get transactions from all connected accounts
        
        Args:
            start_date: Start date (default: 30 days ago)
            end_date: End date (default: today)
            account_ids: Specific accounts (default: all)
            
        Returns: List of transaction dictionaries
        """
        if not self.access_tokens:
            print("[WARNING] No bank accounts connected yet!")
            return []
        
        # Default date range: last 30 days
        if not start_date:
            start_date = datetime.now() - timedelta(days=30)
        if not end_date:
            end_date = datetime.now()
        
        all_transactions = []
        
        # Fetch from each connected account
        for institution_name, token_data in self.access_tokens.items():
            try:
                access_token = token_data['access_token']
                
                request = TransactionsGetRequest(
                    access_token=access_token,
                    start_date=start_date.date(),
                    end_date=end_date.date(),
                    options=TransactionsGetRequestOptions(
                        account_ids=account_ids
                    ) if account_ids else None
                )
                
                response = self.client.transactions_get(request)
                transactions = response['transactions']
                
                # Add institution name to each transaction
                for txn in transactions:
                    txn_dict = txn.to_dict()
                    txn_dict['institution'] = institution_name
                    all_transactions.append(txn_dict)
                
                print(f"[OK] Fetched {len(transactions)} transactions from {institution_name}")
                
            except plaid.ApiException as e:
                print(f"[ERROR] Error fetching from {institution_name}: {e}")
                continue
        
        print(f"[INFO] Total transactions: {len(all_transactions)}")
        return all_transactions
    
    def get_accounts(self) -> List[Dict]:
        """Get all connected accounts"""
        all_accounts = []
        
        for institution_name, token_data in self.access_tokens.items():
            try:
                request = AccountsGetRequest(
                    access_token=token_data['access_token']
                )
                response = self.client.accounts_get(request)
                
                accounts = response['accounts']
                for account in accounts:
                    acc_dict = account.to_dict()
                    acc_dict['institution'] = institution_name
                    all_accounts.append(acc_dict)
                
            except plaid.ApiException as e:
                print(f"[ERROR] Error fetching accounts from {institution_name}: {e}")
                continue
        
        return all_accounts
    
    def list_connections(self) -> List[str]:
        """List all connected bank accounts"""
        return list(self.access_tokens.keys())


# Test function
if __name__ == "__main__":
    client = PlaidClient()
    
    # Create link token (for initial setup)
    link_token = client.create_link_token()
    print(f"\n[LINK] Link Token: {link_token}")
    print("\n[NEXT STEPS]:")
    print("1. Use this link token with Plaid Link (web interface)")
    print("2. After linking, you'll get a public_token")
    print("3. Call exchange_public_token() with that token")