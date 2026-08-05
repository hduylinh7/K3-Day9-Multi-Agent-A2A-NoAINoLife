from src.agents.base_agent import BaseAgent
from src.tools.delivery_tools import is_delivered_late, is_seller_late

class DeliveryAgent(BaseAgent):
    def __init__(self):
        # We wrap the boolean functions so they take and return strings for the LLM
        def check_customer_late(order_id: str) -> str:
            res = is_delivered_late(order_id)
            return f"Late delivery to customer: {res}"
            
        def check_seller_handoff_late(order_id: str) -> str:
            res = is_seller_late(order_id)
            return f"Late handoff by seller: {res}"

        super().__init__(
            name="DeliveryAgent",
            system_prompt=(
                "You are the Delivery Agent. Your job is to check if an order was delivered late, "
                "and if the seller handed it off late. Use your tools to check these conditions. "
                "Output a clear summary of the delivery status."
            ),
            tools_funcs=[check_customer_late, check_seller_handoff_late]
        )
    
    def analyze(self, order_id: str) -> str:
        prompt = f"Please check delivery timelines for order_id: {order_id}"
        return self.run(prompt)
