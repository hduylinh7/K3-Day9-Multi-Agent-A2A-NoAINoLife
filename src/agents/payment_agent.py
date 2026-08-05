from src.agents.base_agent import BaseAgent
from src.tools.payment_tools import lookup_payments

class PaymentAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            name="PaymentAgent",
            system_prompt=(
                "You are the Payment Agent. Your job is to lookup the payment records "
                "for a given order ID. Use your tools to find this data. "
                "Output a clear summary of all payments, including the total payment value."
            ),
            tools_funcs=[lookup_payments]
        )
    
    def analyze(self, order_id: str) -> str:
        prompt = f"Please lookup payment details for order_id: {order_id}"
        return self.run(prompt)
