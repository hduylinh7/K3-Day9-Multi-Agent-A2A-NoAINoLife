import pandas as pd
import json
import os

orders = pd.read_csv('data/olist_orders_dataset.csv')
items = pd.read_csv('data/olist_order_items_dataset.csv')
payments = pd.read_csv('data/olist_order_payments_dataset.csv')

cases = []
for f in sorted(os.listdir('input')):
    if f.endswith('.json'):
        cases.append(json.load(open(f'input/{f}', encoding='utf-8')))

print(f"=== ANALYSIS OF ALL {len(cases)} CASES ===\n")

# Count statuses
oids = [c['customer_request']['claimed_order_id'] for c in cases]
subset = orders[orders['order_id'].isin(oids)]
print("Order statuses in 50 cases:", subset['order_status'].value_counts().to_dict())
print(f"Null delivered_customer_date: {subset['order_delivered_customer_date'].isna().sum()}")
print(f"Null delivered_carrier_date: {subset['order_delivered_carrier_date'].isna().sum()}")
print()

# Analyze each case
for c in cases:
    oid = c['customer_request']['claimed_order_id']
    cid = c['case_id']
    msg_type = "LATE" if "giao" in c['customer_request']['message'] and "thanh" not in c['customer_request']['message'] else "PAYMENT"
    
    o = orders[orders['order_id'] == oid]
    if o.empty:
        print(f"{cid} [{msg_type}]: ORDER NOT FOUND!")
        continue
    o = o.iloc[0]
    
    it = items[items['order_id'] == oid]
    py = payments[payments['order_id'] == oid]
    
    total_pay = round(py['payment_value'].sum(), 2)
    total_freight = round(it['freight_value'].sum(), 2) if len(it) > 0 else 0
    total_price = round(it['price'].sum(), 2) if len(it) > 0 else 0
    
    status = o['order_status']
    del_cust = o['order_delivered_customer_date']
    del_carrier = o['order_delivered_carrier_date']
    est = o['order_estimated_delivery_date']
    
    # Determine expected primary issue
    expected = "?"
    if status == 'canceled' and total_pay > 0:
        expected = "canceled_order_paid"
    elif status == 'unavailable' and total_pay > 0:
        expected = "unavailable_order_paid"
    elif pd.notna(del_cust) and pd.notna(est) and str(del_cust) > str(est):
        # Check seller late
        if pd.notna(del_carrier):
            seller_late = False
            for _, item in it.iterrows():
                if str(del_carrier) > str(item['shipping_limit_date']):
                    seller_late = True
                    break
            if seller_late:
                expected = "late_delivery_seller"
            else:
                expected = "late_delivery_logistics"
        else:
            expected = "late_delivery_? (no carrier date)"
    elif len(py) >= 2 and abs(total_pay - (total_price + total_freight)) <= 0.10:
        expected = "valid_split_payment"
    else:
        expected = "unsupported_late_claim"
    
    print(f"{cid} [{msg_type}]: status={status}, items={len(it)}, pays={len(py)}, "
          f"pay={total_pay}, item+freight={total_price+total_freight:.2f}, "
          f"EXPECTED={expected}")
