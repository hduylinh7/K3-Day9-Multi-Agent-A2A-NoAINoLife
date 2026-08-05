from src.agents.order_seller_agent import OrderSellerAgent
from src.agents.payment_agent import PaymentAgent
from src.agents.delivery_agent import DeliveryAgent
from src.agents.policy_agent import PolicyAgent
from src.agents.auditor_agent import AuditorAgent
from src.agents.verifier_agent import VerifierAgent
from src.agents.cross_verifier import CrossVerifierAgent
from src.data_loader import DataLoader

class CoordinatorAgent:
    def __init__(self):
        self.order_seller = OrderSellerAgent()
        self.payment = PaymentAgent()
        self.delivery = DeliveryAgent()
        self.policy = PolicyAgent()
        self.auditor = AuditorAgent()
        self.verifier = VerifierAgent()
        self.cross_verifier = CrossVerifierAgent()
        self.dl = DataLoader.get_instance()
        
    def _get_structured_facts(self, order_id: str) -> dict:
        """Extract structured facts directly from DataLoader for verification."""
        order = self.dl.get_order(order_id)
        items = self.dl.get_order_items(order_id)
        payments = self.dl.get_order_payments(order_id)
        
        # Order facts
        total_freight = sum(float(i.get("freight_value", 0)) for i in items)
        total_items_val = sum(float(i.get("price", 0)) for i in items)
        order_facts = {
            "order_id": order_id,
            "order_status": order.get("order_status", ""),
            "total_freight": total_freight,
            "total_price": total_items_val,
            "item_count": len(items)
        }
        
        # Payment facts
        total_payment = sum(float(p.get("payment_value", 0)) for p in payments)
        payment_facts = {
            "total_payment": total_payment,
            "payment_count": len(payments)
        }
        
        # Delivery facts
        from src.tools.delivery_tools import is_delivered_late
        delivery_facts = {
            "is_delivered": order.get("order_status") == "delivered",
            "is_late": is_delivered_late(order_id),
            "delivered_customer_date": order.get("order_delivered_customer_date"),
            "delivered_carrier_date": order.get("order_delivered_carrier_date")
        }
        
        return order_facts, payment_facts, delivery_facts

    def process_case(self, case_data: dict) -> tuple[dict, list]:
        """Process a single case and return output and trace."""
        case_id = case_data["case_id"]
        order_id = case_data["customer_request"]["claimed_order_id"]
        
        # Collect summaries via LLM agents (Spoke 1)
        order_summary = self.order_seller.analyze(order_id)
        payment_summary = self.payment.analyze(order_id)
        delivery_summary = self.delivery.analyze(order_id)
        
        agent_reports = {
            "order_seller": order_summary,
            "payment": payment_summary,
            "delivery": delivery_summary
        }
        
        # Collect structured facts (Spoke 2)
        order_facts, payment_facts, delivery_facts = self._get_structured_facts(order_id)
        
        # Cross-Verification Layer
        verification_result = self.cross_verifier.verify(order_facts, payment_facts, delivery_facts)
        agent_reports["verification_result"] = verification_result
        
        # Policy resolution (Deterministic Pass 1)
        draft_resolution = self.policy.resolve(case_id, order_id, agent_reports)
        
        # Auditor resolution (LLM Pass 2)
        final_resolution = self.auditor.review(draft_resolution, agent_reports)
        
        # Validate and save
        success = self.verifier.validate_and_save(final_resolution)
        if not success:
            print(f"Failed to validate output for case {case_id}")
            
        # Build trace
        trace_entry = {
            "case_id": case_id,
            "order_id": order_id,
            "agent_reports": agent_reports,
            "draft_resolution": draft_resolution,
            "final_resolution": final_resolution
        }
        
        return final_resolution, trace_entry
