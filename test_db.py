import json
import time
from src.db import OlistDB

def test_db_loading_and_query():
    print("Initializing OlistDB (loading CSVs into SQLite)...")
    t0 = time.time()
    db = OlistDB(db_path=":memory:", data_dir="data")
    t1 = time.time()
    print(f"OlistDB initialized in {t1 - t0:.2f} seconds.")

    # Test querying with EC_001.json
    with open("input/EC_001.json", "r", encoding="utf-8") as f:
        case = json.load(f)

    claimed_order_id = case["customer_request"]["claimed_order_id"]
    print(f"\nTesting query for claimed_order_id: {claimed_order_id}")

    t_query_0 = time.time()
    context = db.get_full_case_context(claimed_order_id)
    t_query_1 = time.time()

    print(f"Query completed in {(t_query_1 - t_query_0)*1000:.2f} ms")
    print(f"Order Status: {context['order']['order_status'] if context['order'] else 'None'}")
    print(f"Items Count: {context['items_count']}")
    print(f"Payments Count: {context['payments_count']}")
    print(f"Item Total BRL: {context['item_total_brl']}")
    print(f"Freight Total BRL: {context['freight_total_brl']}")
    print(f"Payment Total BRL: {context['payment_total_brl']}")

    assert context['order'] is not None, "Order should exist in DB"
    assert context['items_count'] > 0, "Order should have at least 1 item"
    assert context['payments_count'] > 0, "Order should have at least 1 payment row"

    db.close()
    print("\nSUCCESS: All DB tests passed cleanly!")

if __name__ == "__main__":
    test_db_loading_and_query()
