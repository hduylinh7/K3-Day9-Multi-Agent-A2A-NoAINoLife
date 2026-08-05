import json
from src.data_loader import DataLoader

def lookup_payments(order_id: str) -> str:
    """Lookup payment rows for an order."""
    dl = DataLoader.get_instance()
    payments = dl.get_order_payments(order_id)
    if not payments:
        return json.dumps({"error": f"No payments found for order {order_id}."})
    
    results = []
    for p in payments:
        results.append({
            "payment_sequential": p["payment_sequential"],
            "payment_type": p["payment_type"],
            "payment_installments": p["payment_installments"],
            "payment_value": p["payment_value"]
        })
    return json.dumps(results)
