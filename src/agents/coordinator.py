from src.agents.order_seller_agent import OrderSellerAgent
from src.agents.payment_agent import PaymentAgent
from src.agents.delivery_agent import DeliveryAgent
from src.agents.policy_agent import PolicyAgent
from src.agents.auditor_agent import AuditorAgent
from src.agents.verifier_agent import VerifierAgent

class CoordinatorAgent:
    def __init__(self):
        self.order_seller = OrderSellerAgent()
        self.payment = PaymentAgent()
        self.delivery = DeliveryAgent()
        self.policy = PolicyAgent()
        self.auditor = AuditorAgent()
        self.verifier = VerifierAgent()
        
    def process_case(self, case_data: dict) -> tuple[dict, list]:
        """Process a single case and return output and trace."""
        case_id = case_data["case_id"]
        order_id = case_data["customer_request"]["claimed_order_id"]
        
        # Collect summaries via LLM agents
        order_summary = self.order_seller.analyze(order_id)
        payment_summary = self.payment.analyze(order_id)
        delivery_summary = self.delivery.analyze(order_id)
        
        agent_reports = {
            "order_seller": order_summary,
            "payment": payment_summary,
            "delivery": delivery_summary
        }
        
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
