import json
from typing import Dict, Any, List
from src.data_loader import DataLoader
from src.policy_engine import PolicyEngine

class AgentTraceLogger:
    def __init__(self):
        self.traces = []

    def log_event(self, case_id: str, sender: str, receiver: str, action: str, payload: Dict[str, Any]):
        event = {
            "case_id": case_id,
            "sender": sender,
            "receiver": receiver,
            "action": action,
            "payload": payload
        }
        self.traces.append(event)
        return event

class OrderSellerAgent:
    def __init__(self, data_loader: DataLoader):
        self.data_loader = data_loader

    def analyze(self, order_id: str) -> Dict[str, Any]:
        details = self.data_loader.get_order_details(order_id)
        items = self.data_loader.get_order_items(order_id)
        return {
            "order_details": details,
            "items": items,
            "item_count": len(items)
        }

class PaymentAgent:
    def __init__(self, data_loader: DataLoader):
        self.data_loader = data_loader

    def analyze(self, order_id: str) -> Dict[str, Any]:
        payments = self.data_loader.get_order_payments(order_id)
        payment_total = sum(p['payment_value'] for p in payments) if payments else 0.0
        return {
            "payments": payments,
            "payment_count": len(payments),
            "payment_total": round(payment_total, 2)
        }

class DeliveryAgent:
    def analyze(self, order_details: Dict[str, Any], items: List[Dict[str, Any]]) -> Dict[str, Any]:
        deliv_cust = order_details.get('order_delivered_customer_date')
        deliv_carr = order_details.get('order_delivered_carrier_date')
        est_deliv = order_details.get('order_estimated_delivery_date')

        is_delivered_late = False
        if deliv_cust and est_deliv and deliv_cust > est_deliv:
            is_delivered_late = True

        seller_late = False
        violating_seller = None
        for item in items:
            ship_limit = item.get('shipping_limit_date')
            if deliv_carr and ship_limit and deliv_carr > ship_limit:
                seller_late = True
                violating_seller = item.get('seller_id')
                break

        return {
            "is_delivered_late": is_delivered_late,
            "seller_late": seller_late,
            "violating_seller": violating_seller
        }

class PolicyAgent:
    def evaluate(self, case_id: str, order_details: Dict[str, Any], items: List[Dict[str, Any]], payments: List[Dict[str, Any]]) -> Dict[str, Any]:
        return PolicyEngine.evaluate_case(case_id, order_details, items, payments)

class VerifierAgent:
    def verify(self, output_data: Dict[str, Any]) -> bool:
        # Check required root keys
        required_keys = ["case_id", "assessment", "affected_entities", "root_cause_analysis", "evidence_ids", "financial_resolution", "resolution_actions"]
        for key in required_keys:
            if key not in output_data:
                return False

        # Entity caps
        entities = output_data["affected_entities"]
        for ek in ["order_ids", "item_ids", "seller_ids", "payment_ids"]:
            if len(entities.get(ek, [])) > 5:
                return False

        # Evidence cap
        if len(output_data.get("evidence_ids", [])) > 10:
            return False

        # Root cause cap
        if len(output_data.get("root_cause_analysis", {}).get("ranked_causes", [])) > 3:
            return False

        # Confidence bounds
        conf = output_data.get("assessment", {}).get("confidence", 0)
        if not (0.0 <= conf <= 1.0):
            return False

        return True

class CoordinatorAgent:
    def __init__(self, data_loader: DataLoader, logger: AgentTraceLogger):
        self.data_loader = data_loader
        self.logger = logger
        self.order_seller_agent = OrderSellerAgent(data_loader)
        self.payment_agent = PaymentAgent(data_loader)
        self.delivery_agent = DeliveryAgent()
        self.policy_agent = PolicyAgent()
        self.verifier_agent = VerifierAgent()

    def process_case(self, case_input: Dict[str, Any]) -> Dict[str, Any]:
        case_id = case_input["case_id"]
        order_id = case_input["customer_request"]["claimed_order_id"]

        self.logger.log_event(case_id, "Coordinator", "OrderSellerAgent", "fetch_order_info", {"order_id": order_id})
        order_info = self.order_seller_agent.analyze(order_id)

        self.logger.log_event(case_id, "Coordinator", "PaymentAgent", "fetch_payment_info", {"order_id": order_id})
        payment_info = self.payment_agent.analyze(order_id)

        self.logger.log_event(case_id, "Coordinator", "DeliveryAgent", "analyze_delivery", {"order_id": order_id})
        delivery_info = self.delivery_agent.analyze(order_info["order_details"], order_info["items"])

        self.logger.log_event(case_id, "Coordinator", "PolicyAgent", "apply_policy", {
            "order_status": order_info["order_details"]["order_status"],
            "delivery_late": delivery_info["is_delivered_late"],
            "seller_late": delivery_info["seller_late"]
        })
        resolution_result = self.policy_agent.evaluate(
            case_id,
            order_info["order_details"],
            order_info["items"],
            payment_info["payments"]
        )

        self.logger.log_event(case_id, "Coordinator", "VerifierAgent", "audit_schema", {"case_id": case_id})
        is_valid = self.verifier_agent.verify(resolution_result)
        if not is_valid:
            raise ValueError(f"Case {case_id} failed verification check.")

        self.logger.log_event(case_id, "Coordinator", "System", "case_resolved", {
            "primary_issue": resolution_result["assessment"]["primary_issue"],
            "refund_brl": resolution_result["financial_resolution"]["recommended_refund_brl"]
        })

        return resolution_result
