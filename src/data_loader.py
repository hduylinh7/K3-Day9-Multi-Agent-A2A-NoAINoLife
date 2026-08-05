import os
import pandas as pd
from typing import Dict, List, Any

class DataLoader:
    _instance = None
    
    def __init__(self, data_dir: str = "data"):
        self.data_dir = data_dir
        self.orders = pd.DataFrame()
        self.order_items = pd.DataFrame()
        self.order_payments = pd.DataFrame()
        self.sellers = pd.DataFrame()
        
    @classmethod
    def get_instance(cls, data_dir: str = "data") -> 'DataLoader':
        if cls._instance is None:
            cls._instance = DataLoader(data_dir)
            cls._instance.load_all()
        return cls._instance

    def load_all(self):
        """Loads required CSV files into memory."""
        print("Loading datasets into memory...")
        self.orders = pd.read_csv(os.path.join(self.data_dir, "olist_orders_dataset.csv"))
        self.order_items = pd.read_csv(os.path.join(self.data_dir, "olist_order_items_dataset.csv"))
        self.order_payments = pd.read_csv(os.path.join(self.data_dir, "olist_order_payments_dataset.csv"))
        self.sellers = pd.read_csv(os.path.join(self.data_dir, "olist_sellers_dataset.csv"))
        
        # Fill NA for missing dates with empty string to avoid JSON serialization issues
        self.orders.fillna("", inplace=True)
        self.order_items.fillna("", inplace=True)
        
    def get_order(self, order_id: str) -> Dict[str, Any]:
        """Get order details by order_id."""
        order_df = self.orders[self.orders["order_id"] == order_id]
        if order_df.empty:
            return {}
        return order_df.iloc[0].to_dict()

    def get_order_items(self, order_id: str) -> List[Dict[str, Any]]:
        """Get all items for an order."""
        items_df = self.order_items[self.order_items["order_id"] == order_id]
        return items_df.to_dict("records")

    def get_order_payments(self, order_id: str) -> List[Dict[str, Any]]:
        """Get all payment records for an order."""
        payments_df = self.order_payments[self.order_payments["order_id"] == order_id]
        return payments_df.to_dict("records")

    def get_seller(self, seller_id: str) -> Dict[str, Any]:
        """Get seller details."""
        seller_df = self.sellers[self.sellers["seller_id"] == seller_id]
        if seller_df.empty:
            return {}
        return seller_df.iloc[0].to_dict()
