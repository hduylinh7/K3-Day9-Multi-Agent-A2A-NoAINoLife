# System Architecture — Multi-Agent E-commerce Dispute Resolution

## 1. Architecture Overview

The system is built as a modular Multi-Agent System designed to process customer dispute cases for Olist E-commerce platform (`EC_001` to `EC_050`). The architecture follows an **Agent-to-Agent (A2A) handoff workflow**, where specialized agents inspect data domains, enforce business policies, verify schemas, and aggregate final resolutions.

```mermaid
flowchart TD
    In[Input Dispute Case EC_xxx.json] --> Coord[CoordinatorAgent]
    Coord --> DB[(SQLite Olist In-Memory DB)]
    
    subgraph Multi-Agent Core
        Coord -->|1. Request Order & Seller Check| OrderSeller[OrderSellerAgent]
        OrderSeller -->|Return Handoff Payload| Coord
        
        Coord -->|2. Request Payment Audit| Payment[PaymentAgent]
        Payment -->|Return Handoff Payload| Coord
        
        Coord -->|3. Request Delivery Check| Delivery[DeliveryAgent]
        Delivery -->|Return Handoff Payload| Coord
        
        Coord -->|4. Request Policy Evaluation| Policy[PolicyAgent]
        Policy -->|Apply EC_POLICY_V1| Coord
        
        Coord -->|5. Verify Schema & Format IDs| Verifier[VerifierAgent]
        Verifier -->|Validated JSON Output| Coord
    end
    
    Coord --> Out[Output JSON output/EC_xxx.json]
    Coord --> Trace[Execution Trace logging/trace.jsonl]
```

---

## 2. Agent Roles, Access Rights & Handoff Responsibilities

| Agent Name | Primary Role & Responsibilities | Data Access Scope | Handoff Trigger & Output |
| :--- | :--- | :--- | :--- |
| **`CoordinatorAgent`** | Orchestrates dispute resolution lifecycle, manages inter-agent handoffs, collects traces, and outputs JSON. | Full Read access to `input/`, SQLite DB, `output/`, `logging/`. | Receives input `claimed_order_id`, delegates tasks sequentially to sub-agents, writes `trace.jsonl` and output files. |
| **`OrderSellerAgent`** | Audits order status (`canceled`, `unavailable`, `delivered`), retrieves items and seller handoff timestamps (`order_delivered_carrier_date` vs `shipping_limit_date`). | Read access to `orders`, `order_items`, `sellers` tables. | Triggered by Coordinator. Handoffs `seller_violations`, `sellers` list, `item_ids` to Coordinator. |
| **`PaymentAgent`** | Reconciles payment transactions against expected sum (`item_total + freight_total`). Checks for split payments. | Read access to `order_payments` table. | Triggered by Coordinator. Handoffs `payment_ids`, `payment_total_brl`, `is_reconciled`, `is_split_payment` to Coordinator. |
| **`DeliveryAgent`** | Compares customer delivery date against estimated delivery date (`order_delivered_customer_date` vs `order_estimated_delivery_date`). | Read access to `orders` table. | Triggered by Coordinator. Handoffs `is_late_delivery` status to Coordinator. |
| **`PolicyAgent`** | Evaluates `EC_POLICY_V1` business rule matrix in strict priority order (Canceled $\rightarrow$ Unavailable $\rightarrow$ Late Seller $\rightarrow$ Late Logistics $\rightarrow$ Valid Split $\rightarrow$ Unsupported Claim). | Read access to decision payload from previous agents. | Triggered after receiving analysis from Order, Payment, and Delivery agents. Handoffs `primary_issue`, `root_cause`, `responsible_party`, `recommended_refund_brl` to Coordinator. |
| **`VerifierAgent`** | Enforces entity caps (max 5 IDs/entity), maximum 10 evidence IDs, maximum 3 causes/parties, float precision, and valid Evidence ID format. | Read access to final candidate output. | Triggered prior to file writing. Returns verified and formatted JSON object. |

---

## 3. Data Flow & Security Model

1. **Local Data & In-Memory DB**: The 9 Olist CSV files are parsed and loaded into an indexed SQLite in-memory database on application startup.
2. **Access Control**: Specialized agents receive strictly scoped context relevant to their domain (e.g. `PaymentAgent` only receives financial values, `DeliveryAgent` only receives timestamps).
3. **Trace Auditability**: Every inter-agent handoff event is logged directly to `logging/trace.jsonl` containing the exact payload and agent identity.
4. **Model Compliance**: Each agent operates using models with $\le$ 10B parameters (`qwen2.5-7b-instruct`), declared in `src/agents.py` and `logging/metadata.json`.
