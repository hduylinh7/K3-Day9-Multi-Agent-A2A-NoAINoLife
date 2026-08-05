# Hệ thống Đa Đặc vụ (Multi-Agent System) Giải quyết Khiếu nại Thương mại Điện tử

Dựa trên yêu cầu và dữ liệu cung cấp, hệ thống được thiết kế theo mô hình **Hub-and-Spoke với Cross-Verification**, phân tách trách nhiệm rõ ràng nhằm hạn chế tối đa ảo giác (hallucination) từ LLM.

## 1. Sơ đồ Kiến trúc

```mermaid
graph TD
    
    F --> G["JSON Output"]
```

### 2.1 Coordinator Agent
- **Role:** Orchestrates the workflow. It receives the input case, extracts the `claimed_order_id`, and dispatches sub-tasks to the specialized agents.
- **Handoff:** Passes the target `order_id` to `OrderSellerAgent`, `PaymentAgent`, and `DeliveryAgent`. Collects their summaries and passes them alongside raw data to the `PolicyAgent`.

### 2.2 Order & Seller Agent (LLM-based)
- **Role:** Lookups order and item details.
- **Access:** Has access to `lookup_order` and `lookup_items` tools. Reads from `orders`, `order_items`, and `sellers` tables.
- **Output:** A concise text summary of order status and items involved.

### 2.3 Payment Agent (LLM-based)
- **Role:** Lookups payment records.
- **Access:** Has access to `lookup_payments` tool. Reads from `order_payments` table.
- **Output:** A summary of payment rows, methods, and totals.

### 2.4 Delivery Agent (LLM-based)
- **Role:** Analyzes the delivery timeline.
- **Access:** Has access to tools that compare delivery timestamps against estimated and shipping limit dates.
- **Output:** Boolean-like statements indicating whether the delivery to the customer was late and whether the seller handed off the items late.

### 2.5 Policy Agent (Deterministic)
- **Role:** The core rule engine. E-commerce policies require exact mathematical precision (e.g., `< 0.10 BRL` error margin) and strict priority ordering. Using an LLM for exact BRL calculation is prone to hallucination, so this agent is purely deterministic.
- **Logic:** Evaluates the 6 conditions strictly from highest to lowest priority. Generates the final exact refund amount, primary issue, root causes, responsible parties, and evidence IDs.

### 2.6 Verifier Agent
- **Role:** Ensures the output strictly conforms to the requested JSON schema using Pydantic. Validates data limits (e.g., max 5 item IDs, max 10 evidence IDs) and writes the final JSON to the `output/` directory.

## 3. Technology Stack
- **Model:** Qwen3-8B (via Groq/OpenRouter) — satisfies the `<10B parameters` constraint.
- **Data Layer:** Pandas for O(1) in-memory lookup.
- **Framework:** Custom pure-Python agents using the `openai` SDK for tool-calling and `pydantic` for schema validation.
