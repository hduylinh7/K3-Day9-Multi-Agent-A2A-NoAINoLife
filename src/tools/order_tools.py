import json
from src.data_loader import DataLoader

def lookup_order(order_id: str) -> str:
    """Lookup basic order information."""
    dl = DataLoader.get_instance()
    order = dl.get_order(order_id)
    if not order:
        return json.dumps({"error": f"Order {order_id} not found."})
    return json.dumps({
        "order_id": order["order_id"],
        "order_status": order["order_status"],
        "order_purchase_timestamp": order["order_purchase_timestamp"],
        "order_delivered_carrier_date": order["order_delivered_carrier_date"],
        "order_delivered_customer_date": order["order_delivered_customer_date"],
        "order_estimated_delivery_date": order["order_estimated_delivery_date"]
    })

def lookup_items(order_id: str) -> str:
    """Lookup items in an order."""
    dl = DataLoader.get_instance()
    items = dl.get_order_items(order_id)
    if not items:
        return json.dumps({"error": f"No items found for order {order_id}."})
    
    # Return concise item info
    results = []
    for item in items:
        results.append({
            "order_item_id": item["order_item_id"],
            "product_id": item["product_id"],
            "seller_id": item["seller_id"],
            "price": item["price"],
            "freight_value": item["freight_value"],
            "shipping_limit_date": item["shipping_limit_date"]
        })
    return json.dumps(results)
