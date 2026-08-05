from src.agents.base_agent import BaseAgent
from src.tools.order_tools import lookup_order, lookup_items

class OrderSellerAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            name="OrderSellerAgent",
            system_prompt=(
                "You are the Order & Seller Agent. Your job is to lookup the basic order details "
                "and item details for a given order ID. Use your tools to find this data. "
                "Output a clear, concise JSON-like summary of the order status, timestamps, and items."
            ),
            tools_funcs=[lookup_order, lookup_items]
        )
    
    def analyze(self, order_id: str) -> str:
        prompt = f"Please lookup order details and items for order_id: {order_id}"
        return self.run(prompt)
