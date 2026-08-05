from src.data_loader import DataLoader
from datetime import datetime

def parse_date(date_str: str) -> datetime:
    if not date_str:
        return None
    # Data is in format like "2017-10-02 10:56:33"
    try:
        return datetime.strptime(str(date_str), "%Y-%m-%d %H:%M:%S")
    except Exception:
        return None

def is_delivered_late(order_id: str) -> bool:
    """Check if the order was delivered to the customer late."""
    dl = DataLoader.get_instance()
    order = dl.get_order(order_id)
    if not order:
        return False
        
    delivered = parse_date(order.get("order_delivered_customer_date"))
    estimated = parse_date(order.get("order_estimated_delivery_date"))
    
    if not delivered or not estimated:
        return False
        
    return delivered > estimated

def is_seller_late(order_id: str) -> bool:
    """Check if any seller handed off their item late."""
    dl = DataLoader.get_instance()
    order = dl.get_order(order_id)
    items = dl.get_order_items(order_id)
    
    if not order or not items:
        return False
        
    carrier_date = parse_date(order.get("order_delivered_carrier_date"))
    if not carrier_date:
        return False
        
    # If carrier received it after ANY item's shipping_limit_date, seller is late
    for item in items:
        limit = parse_date(item.get("shipping_limit_date"))
        if limit and carrier_date > limit:
            return True
            
    return False
