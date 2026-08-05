import json
from typing import Dict, Any, List
from src.data_loader import DataLoader
from src.tools.delivery_tools import is_delivered_late, is_seller_late

class PolicyAgent:
    def __init__(self):
        self.dl = DataLoader.get_instance()
        
    def resolve(self, case_id: str, order_id: str, agent_reports: dict) -> Dict[str, Any]:
        """Apply deterministic business rules to generate the resolution."""
        order = self.dl.get_order(order_id)
        items = self.dl.get_order_items(order_id)
        payments = self.dl.get_order_payments(order_id)
        
        # Calculations
        total_freight = round(sum(float(i.get("freight_value", 0)) for i in items), 2)
        total_items_val = round(sum(float(i.get("price", 0)) for i in items), 2)
        total_payment = round(sum(float(p.get("payment_value", 0)) for p in payments), 2)
        order_status = order.get("order_status", "")
        
        # Rule Evaluation
        primary_issue = ""
        refund_amount = 0.0
        action = ""
        root_cause = ""
        responsible = []
        
        # Priority 1: canceled_order_paid
        if order_status == "canceled" and total_payment > 0:
            primary_issue = "canceled_order_paid"
            refund_amount = total_payment
            action = "issue_full_refund"
            root_cause = "ORDER_CANCELED_AFTER_PAYMENT"
            responsible = [{"party_type": "platform", "party_id": "OLIST_PLATFORM"}]
            
        # Priority 2: unavailable_order_paid
        elif order_status == "unavailable" and total_payment > 0:
            primary_issue = "unavailable_order_paid"
            refund_amount = total_payment
            action = "issue_full_refund"
            root_cause = "ORDER_UNAVAILABLE_AFTER_PAYMENT"
            responsible = [{"party_type": "platform", "party_id": "OLIST_PLATFORM"}]
            
        # Priority 3-4: late delivery
        elif is_delivered_late(order_id):
            if is_seller_late(order_id):
                primary_issue = "late_delivery_seller"
                refund_amount = total_freight
                action = "refund_freight"
                root_cause = "SELLER_HANDOFF_AFTER_LIMIT"
                
                # Find late sellers
                late_sellers = set()
                carrier_date_str = order.get("order_delivered_carrier_date")
                from src.tools.delivery_tools import parse_date
                carrier_date = parse_date(carrier_date_str)
                for i in items:
                    lim = parse_date(i.get("shipping_limit_date"))
                    if carrier_date and lim and carrier_date > lim:
                        late_sellers.add(i.get("seller_id"))
                
                # If cannot determine, fallback to all sellers in order
                if not late_sellers and items:
                    late_sellers = set(i.get("seller_id") for i in items)
                    
                responsible = [{"party_type": "seller", "party_id": s} for s in late_sellers]
            else:
                primary_issue = "late_delivery_logistics"
                refund_amount = total_freight
                action = "refund_freight"
                root_cause = "CARRIER_DELIVERED_AFTER_ESTIMATE"
                responsible = [{"party_type": "logistics_provider", "party_id": "LOGISTICS_PROVIDER"}]
                
        # Priority 5: valid_split_payment
        elif len(payments) >= 2 and abs(total_payment - (total_items_val + total_freight)) <= 0.10:
            primary_issue = "valid_split_payment"
            refund_amount = 0.0
            action = "explain_valid_split_payment"
            root_cause = "MULTIPLE_PAYMENTS_RECONCILED"
            responsible = []
            
        # Priority 6: unsupported_late_claim
        else:
            primary_issue = "unsupported_late_claim"
            refund_amount = 0.0
            action = "reject_late_refund"
            root_cause = "DELIVERY_WITHIN_ESTIMATE"
            responsible = []
            
        # Construct output
        # Build evidence IDs
        evidence_ids = []
        if order:
            evidence_ids.append(f"order:{order_id}")
        
        item_ids = []
        seller_ids = set()
        for i in items:
            iid = int(float(i['order_item_id']))
            item_id_str = f"{order_id}:{iid}"
            item_ids.append(item_id_str)
            evidence_ids.append(f"item:{item_id_str}")
            seller_ids.add(i["seller_id"])
            
        for s in list(seller_ids):
            evidence_ids.append(f"seller:{s}")
            
        payment_ids = []
        for p in payments:
            seq = int(float(p['payment_sequential']))
            payment_id_str = f"{order_id}:{seq}"
            payment_ids.append(payment_id_str)
            evidence_ids.append(f"payment:{payment_id_str}")
            
        evidence_ids.append(f"policy:{root_cause}")
        
        # Enforce limits
        evidence_ids = evidence_ids[:10]
        item_ids = item_ids[:5]
        payment_ids = payment_ids[:5]
        seller_ids = list(seller_ids)[:5]
        
        return {
            "case_id": case_id,
            "assessment": {
                "primary_issue": primary_issue,
                "case_status": "action_required" if refund_amount > 0 else "no_action",
                "confidence": 0.95
            },
            "affected_entities": {
                "order_ids": [order_id] if order else [],
                "item_ids": item_ids,
                "seller_ids": seller_ids,
                "payment_ids": payment_ids
            },
            "root_cause_analysis": {
                "ranked_causes": [{"cause_code": root_cause, "rank": 1}],
                "responsible_parties": responsible[:3]
            },
            "evidence_ids": evidence_ids,
            "financial_resolution": {
                "currency": "BRL",
                "item_total_brl": total_items_val if items else 0.0,
                "freight_total_brl": total_freight if items else 0.0,
                "payment_total_brl": total_payment,
                "recommended_refund_brl": refund_amount
            },
            "resolution_actions": [action]
        }
