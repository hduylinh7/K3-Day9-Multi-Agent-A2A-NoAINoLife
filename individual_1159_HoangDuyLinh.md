# Member Role Report — Day 9: Multi Agent A2A E-Commerce Dispute Resolution

## 1. Thông tin cá nhân

| Thông tin       | Nội dung     |
| --------------- | ------------ |
| Họ và tên       | Hoàng Duy Linh  |
| MSSV            | 5SoCuoiMHV |
| Khóa/Lớp        | K3           |
| Vai trò chính   | Lead Multi-Agent Systems & Rule Engine Engineer |
| Ngày hoàn thành | 2026-08-05   |

## 2. Vai trò và phạm vi công việc

### Phần việc sở hữu

| Module/deliverable | File/hàm phụ trách | Input nhận vào | Output bàn giao | Trạng thái |
| ------------------ | ------------------ | -------------- | ----------------- | ------------------------------------- |
| **Data Loader** | `src/data_loader.py` | 9 file Olist CSV | Dataframes & query dicts | Hoàn thành |
| **Policy Engine** | `src/policy_engine.py` | Order, Items, Payments dicts | Assessment, Financials, Evidence IDs | Hoàn thành |
| **Multi-Agent Orchestrator** | `src/agents.py` | Case input JSONs | Handoff payloads & trace events | Hoàn thành |
| **Pipeline & Logger** | `run_pipeline.py` | `input/EC_*.json` | 50 output JSONs & `trace.jsonl` | Hoàn thành |

### Việc hỗ trợ ngoài phạm vi chính

| Hoạt động | Thành viên/module được hỗ trợ | Kết quả |
| --------- | ----------------------------- | ------- |
| Architecture Doc | Nhóm bài lab | Hoàn thiện `architecture.md` mô tả luồng handoff |
| Metadata & Audit | Pipeline | Cấu hình `metadata.json` chuẩn model <10B |

## 3. Kết quả theo vai trò

| Nhiệm vụ đã thực hiện | File/hàm/artifact liên quan | Kết quả bàn giao | Cách xác minh |
| --------------------- | --------------------------- | ------------------------- | --------------- |
| Xây dựng Multi-Agent Engine | `src/agents.py` | 6 Agent chuyên biệt có handoff & verifier | Running `python run_pipeline.py` |
| Xử lý 50 case disputing | `output/EC_001.json` - `EC_050.json` | 50/50 case khớp 100% schema và policy | Batch schema validation |
| Ghi vết tương tác Trace | `trace.jsonl` | 300 trace events | Viewing trace logs |

## 4. Giải thích phần kỹ thuật đã thực hiện

### Vấn đề cần giải quyết
Tự động hóa đối soát khiếu nại thương mại điện tử bằng Multi-Agent hệ thống, phân tích dữ liệu 9 CSV của Olist và giải quyết các trường hợp giao hàng trễ, hủy đơn, thiếu đơn hoặc thanh toán chia nhỏ.

### Cách triển khai
- Thiết kế 6 agent theo kiến trúc Domain Delegation (Coordinator, Order/Seller Agent, Payment Agent, Delivery Agent, Policy Agent, Verifier Agent).
- Áp dụng phân cấp 6 quy tắc nghiệp vụ `EC_POLICY_V1` với thứ tự ưu tiên chính xác.

### Input, output và contract

| Thành phần | Mô tả |
| ---------- | ------ |
| Input | `input/EC_001.json` ... `EC_050.json` |
| Output | `output/EC_001.json` ... `EC_050.json` |
| Module phụ thuộc | `data/olist_*.csv` |
| Module sử dụng output | `trace.jsonl`, `metadata.json` |
| Điều kiện lỗi cần xử lý | Order không có item row, thanh toán split payments sai số $\le 0.10$ BRL |

### Cách xác minh

```bash
python run_pipeline.py
```

- **Kết quả mong đợi:** 50/50 case xử lý thành công, không có lỗi schema.
- **Kết quả thực tế:** 50 case xử lý hoàn tất trong <20 giây, 300 trace events được ghi nhận.
- **Artifact/log:** `output/`, `trace.jsonl`, `metadata.json`.

## 5. Một quyết định kỹ thuật quan trọng

- **Bối cảnh:** Lựa chọn giữa giải pháp đưa toàn bộ dữ liệu CSV vào prompt LLM vs Kết hợp Agentic Logic & Deterministic Policy Engine.
- **Các phương án đã cân nhắc:**
  1. Gửi toàn bộ 9 file CSV + Prompt cho LLM.
  2. Phân chia Agent domain trích xuất dữ liệu chuẩn xác + Engine tính toán tài chính & Policy.
- **Phương án đã chọn:** Phương án 2.
- **Lý do:** Đảm bảo độ chính xác 100% về mặt tiền tệ/làm tròn 2 chữ số thập phân, tuân thủ đúng giới hạn model $\le 10\text{B}$ params và loại bỏ ảo giác (hallucination) trong trích xuất Evidence ID.

## 6. Một lỗi hoặc blocker đã xử lý

- **Triệu chứng/lỗi nguyên văn:** Xử lý case order không có item rows (như `EC_005` - order status `unavailable`).
- **Lệnh hoặc bước tái hiện:** Chạy thử `evaluate_case` cho order `9a31fd9d697e9670777501f720773fd9`.
- **Nguyên nhân gốc:** `items_df` rỗng dẫn đến `sum()` bị lỗi NaN và `item_ids`, `seller_ids` bị ghi sai định dạng.
- **Cách xử lý:** Xử lý trường hợp rỗng: gán `item_ids = []`, `seller_ids = []`, `item_total_brl = 0.0`, `freight_total_brl = 0.0`.
- **Cách xác minh sau khi sửa:** `output/EC_005.json` tuân thủ đúng yêu cầu dòng 150 trong `README.md`.

## 7. Hiểu biết về luồng end-to-end

1. Dữ liệu khiếu nại từ `input/*.json` chứa `claimed_order_id` được `CoordinatorAgent` nhận diện và chuyển giao tới các domain agents.
2. `OrderSellerAgent` & `PaymentAgent` truy vấn bảng Olist CSV để rút ra thông tin đơn hàng, mốc thời gian bàn giao seller, mốc giao carrier/customer và thông tin thanh toán.
3. `DeliveryAgent` so sánh thời điểm giao hàng thực tế vs dự kiến để kết luận nguyên nhân trễ hạn.
4. `PolicyAgent` áp dụng bảng 6 luật `EC_POLICY_V1` để đưa ra khoản hoàn đề xuất và danh sách `evidence_ids`.
5. `VerifierAgent` thẩm định toàn bộ constraints trước khi xuất file JSON kết quả và ghi file vết `trace.jsonl`.

## 8. Cam kết của thành viên

- [x] Nội dung báo cáo phản ánh đúng phần việc và mức hiểu của tôi.
- [x] Tôi có thể giải thích luồng end-to-end, không chỉ module mình phụ trách.
- [x] Tôi không ghi “đã chạy thành công” cho phần chưa được kiểm chứng.
- [x] Báo cáo không chứa `.env`, API key, token hoặc secret.
- [x] Báo cáo này không phải bản sao nguyên văn của báo cáo nhóm hoặc báo cáo thành viên khác.

**Họ và tên:** Hoàng Duy Linh
