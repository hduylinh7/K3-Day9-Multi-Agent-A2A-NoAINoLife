# Multi-Agent Architecture — E-commerce Dispute Resolution

## 1. Architecture Overview

Hệ thống điều tra khiếu nại thương mại điện tử Multi-Agent được thiết kế theo mô hình phân công vai trò (Domain Delegation) kết hợp quy trình đối soát dữ liệu đa tầng (Multi-tier Verification Pipeline). 

Sơ đồ tổng quan luồng dữ liệu và tương tác giữa các Agent:

```mermaid
graph TD
    User["Input Case (JSON)"] --> Coord["Coordinator Agent"]
    Coord -->|Delegates order & seller lookup| OrderSeller["Order & Seller Agent"]
    Coord -->|Delegates payment reconciliation| Payment["Payment Agent"]
    Coord -->|Delegates delivery timing audit| Delivery["Delivery Agent"]
    
    OrderSeller -->|Order Status & Handoff Timestamps| Policy["Policy Agent"]
    Payment -->|Reconciled Payment Totals| Policy
    Delivery -->|Delivery vs Estimate Comparison| Policy
    
    Policy -->|Calculated Financials & Actions| Verifier["Verifier Agent"]
    Verifier -->|Validates Schema & Entity Limits| Coord
    Coord -->|Ghi file JSON & Trace Log| Output["Output JSON & trace.jsonl"]
```

---

## 2. Danh sách Agent & Vai trò

| Agent | Vai trò chính | Scope dữ liệu truy cập | Đầu ra bàn giao (Handoff Payload) |
| :--- | :--- | :--- | :--- |
| **Coordinator Agent** | Tiếp nhận case input, điều phối luồng thực thi và tổng hợp file JSON đầu ra. | `input/EC_*.json` | Case ID, claimed order ID, final audited JSON |
| **Order & Seller Agent** | Trích xuất thông tin trạng thái đơn hàng (`order_status`), danh sách item, giá bán, phí vận chuyển và hạn giao hàng của seller (`shipping_limit_date`). | `olist_orders_dataset.csv`<br>`olist_order_items_dataset.csv` | `order_details`, `items`, `item_count` |
| **Payment Agent** | Đối soát các dòng thanh toán (`payment_sequential`), kiểu thanh toán (`payment_type`) và tính tổng tiền đã nhận. | `olist_order_payments_dataset.csv` | `payments`, `payment_count`, `payment_total` |
| **Delivery Agent** | So sánh mốc thời gian carrier nhận hàng (`order_delivered_carrier_date`) và khách nhận hàng (`order_delivered_customer_date`) với thời hạn dự kiến (`order_estimated_delivery_date`). | Dữ liệu từ `OrderSellerAgent` | `is_delivered_late`, `seller_late`, `violating_seller` |
| **Policy Agent** | Đánh giá phân cấp 6 quy tắc nghiệp vụ `EC_POLICY_V1`, quyết định `primary_issue`, tính tiền hoàn (`recommended_refund_brl`), trích xuất `evidence_ids` và `resolution_actions`. | Logic quy tắc nghiệp vụ `EC_POLICY_V1` | `primary_issue`, `responsible_parties`, `financial_resolution`, `evidence_ids` |
| **Verifier Agent** | Kiểm tra độc lập schema JSON, giới hạn số lượng entity ($\le 5$), bằng chứng ($\le 10$), nguyên nhân ($\le 3$), độ tin cậy (`confidence` $\in [0, 1]$) và nguyên tắc làm tròn 2 chữ số thập phân. | Output struct từ `PolicyAgent` | `is_valid` (Boolean) |

---

## 3. Luồng Trao đổi & Handoff (Communication Graph)

1. **Step 1 (Reception)**: `Coordinator Agent` nạp file JSON từ `input/` và đọc `claimed_order_id`.
2. **Step 2 (Data Retrieval Handoff)**: `Coordinator Agent` gửi yêu cầu song song/tuần tự cho `OrderSellerAgent` và `PaymentAgent`.
3. **Step 3 (Delivery Assessment Handoff)**: `DeliveryAgent` nhận timestamps từ `OrderSellerAgent` để tính toán độ trễ giao nhận.
4. **Step 4 (Policy Evaluation Handoff)**: `PolicyAgent` hợp nhất dữ liệu từ 3 domain agents để phân loại root cause theo bảng quy tắc `EC_POLICY_V1` (xem thứ tự ưu tiên bên dưới).
5. **Step 5 (Verification & Audit)**: `Verifier Agent` kiểm tra toàn bộ định dạng và giới hạn trước khi `Coordinator Agent` ghi file vào `output/` và ghi vết vào `trace.jsonl`.

---

## 4. Thứ tự Ưu tiên Quy tắc Nghiệp vụ (EC_POLICY_V1)

1. **`canceled_order_paid`**: Đơn hàng bị hủy (`order_status = canceled`) và đã thanh toán tiền $\rightarrow$ Hoàn toàn bộ tiền thanh toán (`issue_full_refund`).
2. **`unavailable_order_paid`**: Đơn hàng hết hàng/không khả thi (`order_status = unavailable`) và đã thanh toán tiền $\rightarrow$ Hoàn toàn bộ tiền thanh toán (`issue_full_refund`).
3. **`late_delivery_seller`**: Giao tới khách muộn hơn dự kiến và seller bàn giao cho carrier muộn hơn `shipping_limit_date` $\rightarrow$ Hoàn phí vận chuyển (`refund_freight`), bên chịu trách nhiệm: seller ID vi phạm.
4. **`late_delivery_logistics`**: Giao tới khách muộn hơn dự kiến nhưng seller bàn giao cho carrier đúng hạn $\rightarrow$ Hoàn phí vận chuyển (`refund_freight`), bên chịu trách nhiệm: `LOGISTICS_PROVIDER`.
5. **`valid_split_payment`**: Thanh toán qua nhiều dòng payment ($\ge 2$), tổng tiền khớp với (items + freight) trong sai số 0.10 BRL $\rightarrow$ Giải thích thanh toán hợp lệ (`explain_valid_split_payment`), không hoàn tiền.
6. **`unsupported_late_claim`**: Đơn hàng giao đúng hoặc trước thời hạn dự kiến $\rightarrow$ Bác bỏ khiếu nại (`reject_late_refund`), không hoàn tiền.
