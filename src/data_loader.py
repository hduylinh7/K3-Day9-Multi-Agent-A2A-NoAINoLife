import pandas as pd
from typing import Dict, Any, List, Optional

class DataLoader:
    def __init__(self, data_dir: str = 'data'):
        self.data_dir = data_dir
        self.orders_df = pd.read_csv(f'{data_dir}/olist_orders_dataset.csv')
        self.items_df = pd.read_csv(f'{data_dir}/olist_order_items_dataset.csv')
        self.payments_df = pd.read_csv(f'{data_dir}/olist_order_payments_dataset.csv')
        self.sellers_df = pd.read_csv(f'{data_dir}/olist_sellers_dataset.csv')
        
    def get_order_details(self, order_id: str) -> Optional[Dict[str, Any]]:
        o_rows = self.orders_df[self.orders_df['order_id'] == order_id]
        if o_rows.empty:
            return None
        row = o_rows.iloc[0]
        return {
            'order_id': order_id,
            'customer_id': str(row['customer_id']),
            'order_status': str(row['order_status']),
            'order_purchase_timestamp': str(row['order_purchase_timestamp']) if pd.notna(row['order_purchase_timestamp']) else None,
            'order_approved_at': str(row['order_approved_at']) if pd.notna(row['order_approved_at']) else None,
            'order_delivered_carrier_date': str(row['order_delivered_carrier_date']) if pd.notna(row['order_delivered_carrier_date']) else None,
            'order_delivered_customer_date': str(row['order_delivered_customer_date']) if pd.notna(row['order_delivered_customer_date']) else None,
            'order_estimated_delivery_date': str(row['order_estimated_delivery_date']) if pd.notna(row['order_estimated_delivery_date']) else None
        }
        
    def get_order_items(self, order_id: str) -> List[Dict[str, Any]]:
        i_rows = self.items_df[self.items_df['order_id'] == order_id]
        items = []
        for _, row in i_rows.iterrows():
            items.append({
                'order_id': order_id,
                'order_item_id': int(row['order_item_id']),
                'product_id': str(row['product_id']),
                'seller_id': str(row['seller_id']),
                'shipping_limit_date': str(row['shipping_limit_date']) if pd.notna(row['shipping_limit_date']) else None,
                'price': float(row['price']),
                'freight_value': float(row['freight_value'])
            })
        return items

    def get_order_payments(self, order_id: str) -> List[Dict[str, Any]]:
        p_rows = self.payments_df[self.payments_df['order_id'] == order_id]
        payments = []
        for _, row in p_rows.iterrows():
            payments.append({
                'order_id': order_id,
                'payment_sequential': int(row['payment_sequential']),
                'payment_type': str(row['payment_type']),
                'payment_installments': int(row['payment_installments']),
                'payment_value': float(row['payment_value'])
            })
        return payments
