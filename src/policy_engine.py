from typing import Dict, Any, List

class PolicyEngine:
    """
    Implements EC_POLICY_V1 dispute resolution rules and output formatting.
    """
    
    @staticmethod
    def evaluate_case(case_id: str, order_details: Dict[str, Any], items: List[Dict[str, Any]], payments: List[Dict[str, Any]]) -> Dict[str, Any]:
        order_id = order_details['order_id']
        status = order_details['order_status']
        deliv_cust = order_details['order_delivered_customer_date']
        deliv_carr = order_details['order_delivered_carrier_date']
        est_deliv = order_details['order_estimated_delivery_date']
        
        item_total = round(sum(item['price'] for item in items), 2) if items else 0.0
        freight_total = round(sum(item['freight_value'] for item in items), 2) if items else 0.0
        payment_total = round(sum(p['payment_value'] for p in payments), 2) if payments else 0.0

        # Construct entity IDs
        order_ids = [order_id][:5]
        item_ids = [f"{order_id}:{item['order_item_id']}" for item in items][:5] if items else []
        
        # Unique sellers
        unique_sellers = []
        for item in items:
            s_id = item['seller_id']
            if s_id not in unique_sellers:
                unique_sellers.append(s_id)
        seller_ids = unique_sellers[:5] if items else []
        
        payment_ids = [f"{order_id}:{p['payment_sequential']}" for p in payments][:5] if payments else []

        # Default variables
        primary_issue = ""
        root_cause_code = ""
        responsible_parties = []
        recommended_refund = 0.0
        actions = []
        case_status = "no_action"
        confidence = 0.98

        # Business Rule 1: canceled_order_paid
        if status == 'canceled' and payment_total > 0:
            primary_issue = "canceled_order_paid"
            root_cause_code = "ORDER_CANCELED_AFTER_PAYMENT"
            responsible_parties = [{"party_type": "platform", "party_id": "OLIST_PLATFORM"}]
            recommended_refund = payment_total
            actions = ["issue_full_refund"]
            case_status = "action_required"

        # Business Rule 2: unavailable_order_paid
        elif status == 'unavailable' and payment_total > 0:
            primary_issue = "unavailable_order_paid"
            root_cause_code = "ORDER_UNAVAILABLE_AFTER_PAYMENT"
            responsible_parties = [{"party_type": "platform", "party_id": "OLIST_PLATFORM"}]
            recommended_refund = payment_total
            actions = ["issue_full_refund"]
            case_status = "action_required"

        # Check delivery timing
        elif deliv_cust and est_deliv and deliv_cust > est_deliv:
            # Delivered late -> check seller handoff vs shipping_limit_date
            seller_late = False
            violating_seller_id = None
            for item in items:
                ship_limit = item['shipping_limit_date']
                if deliv_carr and ship_limit and deliv_carr > ship_limit:
                    seller_late = True
                    violating_seller_id = item['seller_id']
                    break
            
            if seller_late:
                # Business Rule 3: late_delivery_seller
                primary_issue = "late_delivery_seller"
                root_cause_code = "SELLER_HANDOFF_AFTER_LIMIT"
                resp_id = violating_seller_id if violating_seller_id else (seller_ids[0] if seller_ids else "UNKNOWN_SELLER")
                responsible_parties = [{"party_type": "seller", "party_id": resp_id}]
                recommended_refund = freight_total
                actions = ["refund_freight"]
                case_status = "action_required"
            else:
                # Business Rule 4: late_delivery_logistics
                primary_issue = "late_delivery_logistics"
                root_cause_code = "CARRIER_DELIVERED_AFTER_ESTIMATE"
                responsible_parties = [{"party_type": "logistics_provider", "party_id": "LOGISTICS_PROVIDER"}]
                recommended_refund = freight_total
                actions = ["refund_freight"]
                case_status = "action_required"

        # Business Rule 5: valid_split_payment
        elif len(payments) >= 2 and abs(payment_total - (item_total + freight_total)) <= 0.10:
            primary_issue = "valid_split_payment"
            root_cause_code = "MULTIPLE_PAYMENTS_RECONCILED"
            responsible_parties = []
            recommended_refund = 0.0
            actions = ["explain_valid_split_payment"]
            case_status = "no_action"

        # Business Rule 6: unsupported_late_claim
        elif deliv_cust and est_deliv and deliv_cust <= est_deliv:
            primary_issue = "unsupported_late_claim"
            root_cause_code = "DELIVERY_WITHIN_ESTIMATE"
            responsible_parties = []
            recommended_refund = 0.0
            actions = ["reject_late_refund"]
            case_status = "no_action"

        else:
            # Fallback (should not occur based on dataset analysis)
            primary_issue = "unsupported_late_claim"
            root_cause_code = "DELIVERY_WITHIN_ESTIMATE"
            responsible_parties = []
            recommended_refund = 0.0
            actions = ["reject_late_refund"]
            case_status = "no_action"
            confidence = 0.80

        # Construct evidence IDs
        evidence_ids = []
        evidence_ids.append(f"order:{order_id}")
        for item in items[:2]:
            evidence_ids.append(f"item:{order_id}:{item['order_item_id']}")
        for p in payments[:2]:
            evidence_ids.append(f"payment:{order_id}:{p['payment_sequential']}")
        for s_id in seller_ids[:2]:
            evidence_ids.append(f"seller:{s_id}")
        evidence_ids.append(f"policy:{root_cause_code}")
        
        # Ensure max 10 evidence IDs total
        evidence_ids = evidence_ids[:10]

        output = {
            "case_id": case_id,
            "assessment": {
                "primary_issue": primary_issue,
                "case_status": case_status,
                "confidence": confidence
            },
            "affected_entities": {
                "order_ids": order_ids,
                "item_ids": item_ids,
                "seller_ids": seller_ids,
                "payment_ids": payment_ids
            },
            "root_cause_analysis": {
                "ranked_causes": [
                    { "cause_code": root_cause_code, "rank": 1 }
                ],
                "responsible_parties": responsible_parties
            },
            "evidence_ids": evidence_ids,
            "financial_resolution": {
                "currency": "BRL",
                "item_total_brl": round(item_total, 2),
                "freight_total_brl": round(freight_total, 2),
                "payment_total_brl": round(payment_total, 2),
                "recommended_refund_brl": round(recommended_refund, 2)
            },
            "resolution_actions": actions
        }

        return output
