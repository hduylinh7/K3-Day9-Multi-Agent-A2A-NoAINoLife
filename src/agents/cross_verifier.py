class CrossVerifierAgent:
    """Deterministic cross-check between order, payment, and delivery facts."""
    
    def verify(self, order_facts: dict, payment_facts: dict, delivery_facts: dict) -> dict:
        flags = []
        
        # Safe extraction
        total_price = order_facts.get("total_price", 0.0)
        total_freight = order_facts.get("total_freight", 0.0)
        total_payment = payment_facts.get("total_payment", 0.0)
        order_status = order_facts.get("order_status", "")
        
        # Check 1: Financial consistency
        # Allowed delta is 0.10 for split payments, but generally should match
        delta = abs(total_payment - (total_price + total_freight))
        if delta > 0.10:
            flags.append(f"PAYMENT_MISMATCH: delta={delta:.2f}")
            
        # Check 2: Status vs delivery consistency
        # If canceled or unavailable, it shouldn't have delivery dates
        if order_status in ("canceled", "unavailable"):
            if delivery_facts.get("is_delivered", False):
                flags.append("STATUS_DELIVERY_INCONSISTENCY")
                
        # Check 3: Date logic
        customer_date = delivery_facts.get("delivered_customer_date")
        carrier_date = delivery_facts.get("delivered_carrier_date")
        if customer_date and carrier_date:
            # Simple string comparison works for ISO dates
            if carrier_date > customer_date:
                flags.append("CARRIER_AFTER_CUSTOMER")
                
        # Check 4: Unavailable items check
        if order_status == "unavailable" and order_facts.get("item_count", 0) > 0:
            flags.append("UNAVAILABLE_HAS_ITEMS")
            
        return {
            "is_consistent": len(flags) == 0,
            "flags": flags,
            "structured_facts": {
                "order_facts": order_facts,
                "payment_facts": payment_facts,
                "delivery_facts": delivery_facts
            }
        }
