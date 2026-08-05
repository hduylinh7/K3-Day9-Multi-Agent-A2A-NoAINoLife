import os
import sqlite3
import pandas as pd
from typing import Dict, List, Any, Optional

class OlistDB:
    def __init__(self, db_path: str = ":memory:", data_dir: str = "data"):
        self.db_path = db_path
        self.data_dir = data_dir
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self._init_db()

    def _init_db(self):
        """Loads CSV files into SQLite tables and creates indexes."""
        csv_tables = {
            "orders": "olist_orders_dataset.csv",
            "order_items": "olist_order_items_dataset.csv",
            "order_payments": "olist_order_payments_dataset.csv",
            "sellers": "olist_sellers_dataset.csv",
            "products": "olist_products_dataset.csv",
            "customers": "olist_customers_dataset.csv",
            "order_reviews": "olist_order_reviews_dataset.csv",
            "product_category_translation": "product_category_name_translation.csv"
        }

        for table_name, csv_filename in csv_tables.items():
            csv_filepath = os.path.join(self.data_dir, csv_filename)
            if os.path.exists(csv_filepath):
                df = pd.read_csv(csv_filepath)
                # Clean up column names and string values if needed
                df.to_sql(table_name, self.conn, if_exists="replace", index=False)
            else:
                print(f"Warning: File {csv_filepath} not found.")

        # Create indexes for high performance lookup
        cursor = self.conn.cursor()
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_orders_order_id ON orders(order_id);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_order_items_order_id ON order_items(order_id);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_order_payments_order_id ON order_payments(order_id);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_sellers_seller_id ON sellers(seller_id);")
        self.conn.commit()

    def get_order(self, order_id: str) -> Optional[Dict[str, Any]]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM orders WHERE order_id = ?", (order_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def get_order_items(self, order_id: str) -> List[Dict[str, Any]]:
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT * FROM order_items WHERE order_id = ? ORDER BY order_item_id ASC",
            (order_id,)
        )
        rows = cursor.fetchall()
        return [dict(row) for row in rows]

    def get_order_payments(self, order_id: str) -> List[Dict[str, Any]]:
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT * FROM order_payments WHERE order_id = ? ORDER BY payment_sequential ASC",
            (order_id,)
        )
        rows = cursor.fetchall()
        return [dict(row) for row in rows]

    def get_full_case_context(self, claimed_order_id: str) -> Dict[str, Any]:
        """
        Retrieves full context for a given order_id:
        Order status, timestamps, items, payments, and pre-calculated financial totals.
        """
        order = self.get_order(claimed_order_id)
        items = self.get_order_items(claimed_order_id)
        payments = self.get_order_payments(claimed_order_id)

        item_total = round(sum(float(i.get("price", 0.0)) for i in items), 2)
        freight_total = round(sum(float(i.get("freight_value", 0.0)) for i in items), 2)
        payment_total = round(sum(float(p.get("payment_value", 0.0)) for p in payments), 2)

        return {
            "claimed_order_id": claimed_order_id,
            "order": order,
            "items": items,
            "payments": payments,
            "item_total_brl": item_total,
            "freight_total_brl": freight_total,
            "payment_total_brl": payment_total,
            "items_count": len(items),
            "payments_count": len(payments)
        }

    def close(self):
        self.conn.close()
