# Member Role Report — Day 9: Multi Agent A2A E-Commerce Dispute Resolution

## 1. Thông tin cá nhân.

| Thông tin       | Nội dung                                        |
| --------------- | ----------------------------------------------- |
| Họ và tên       | Hoàng Duy Linh                                  |
| MSSV            | 2A202601159                                     |
| Khóa/Lớp        | K3                                              |
| Vai trò chính   | Lead Multi-Agent Systems & Rule Engine Engineer |
| Ngày hoàn thành | 2026-08-05                                      |

## 2. Vai trò và phạm vi công việc

### Phần việc sở hữu

| Module/deliverable              | File/hàm phụ trách                                      | Input nhận vào                          | Output bàn giao                                 | Trạng thái |
| ------------------------------- | ------------------------------------------------------- | --------------------------------------- | ----------------------------------------------- | ---------- |
| **Data Layer & Lookup**         | `src/data_loader.py`, `src/config.py`                   | 9 file Olist CSV                        | Dataframes & Singleton lookup engine            | Hoàn thành |
| **Deterministic Policy Engine** | `src/agents/policy_agent.py`                            | Structured Order/Payment/Delivery State | Evaluation result & Evidence IDs                | Hoàn thành |
| **Multi-Agent Orchestration**   | `src/agents/coordinator.py`, `src/agents/base_agent.py` | Case input JSON (`input/EC_*.json`)     | Integrated resolution payload & trace events    | Hoàn thành |
| **Pipeline Runner & Logging**   | `src/main.py`                                           | 50 cases input                          | 50 output JSONs, `trace.jsonl`, `metadata.json` | Hoàn thành |

### Việc hỗ trợ ngoài phạm vi chính

| Hoạt động           | Thành viên/module được hỗ trợ | Kết quả                                                                          |
| ------------------- | ----------------------------- | -------------------------------------------------------------------------------- |
| Architecture Doc    | Nhóm bài lab                  | Hoàn thiện `architecture.md` mô tả luồng Hub-and-Spoke handoff                   |
| Evidence Validation | Cross Verifier & Auditor      | Chuẩn hóa mảng `evidence_ids` tránh lỗi false positive theo từng `primary_issue` |

## 3. Kết quả theo vai trò

| Nhiệm vụ đã thực hiện                       | File/hàm/artifact liên quan                                  | Kết quả bàn giao                                          | Cách xác minh             |
| ------------------------------------------- | ------------------------------------------------------------ | --------------------------------------------------------- | ------------------------- |
| Xây dựng toàn bộ luồng xử lý 50 cases       | `src/main.py`                                                | 50 file JSON đầu ra trong `output/`                       | `python -m src.main`      |
| Bóc tách Cross-Verification & Evidence Rule | `src/agents/cross_verifier.py`, `src/agents/policy_agent.py` | Hệ thống tự động bắt lỗi logic và xuất evidence chuẩn xác | `python analyze_cases.py` |
| Ghi vết tương tác Trace & Metadata          | `logging/trace.jsonl`, `metadata.json`                       | Ghi log đầy đủ 300+ events và thông số model <10B         | Viewing log files         |

## 4. Giải thích phần kỹ thuật đã thực hiện

### Vấn đề cần giải quyết
Hệ thống xử lý khiếu nại thương mại điện tử Olist đòi hỏi phải phân tích dữ liệu 9 bảng CSV (orders, items, payments, sellers, v.v.) và áp dụng bộ quy tắc tài chính `EC_POLICY_V1` khắt khe. Việc sử dụng duy nhất một prompt LLM đơn lẻ dễ gây ảo giác (hallucination), tính toán sai số tiền hoàn và vi phạm định dạng Evidence IDs.

### Cách triển khai
Thiết kế kiến trúc **Hub-and-Spoke với Deterministic Fallback & Cross-Verification**:
1. **Data Layer (`DataLoader`)**: Đọc và truy vấn 9 CSV bằng Python/Pandas thuần để đảm bảo dữ liệu gốc chính xác 100%.
2. **Domain Agents & CrossVerifier**: Phân tích mốc thời gian (carrier, customer delivery vs estimated date) và đối soát tài chính (tổng payment vs total items + freight).
3. **PolicyAgent (Deterministic Rule Engine)**: Đánh giá phân cấp 6 quy tắc nghiệp vụ theo thứ tự ưu tiên chính xác (`canceled_order_paid`, `unavailable_order_paid`, `late_delivery_seller`, `late_delivery_logistics`, `valid_split_payment`, `unsupported_late_claim`).
4. **AuditorAgent & VerifierAgent**: Kiểm tra độ dài, lọc trùng, thẩm định độc hạn mức entities ($\le 5$ IDs) và định dạng `evidence_ids`.

### Input, output và contract

| Thành phần              | Mô tả                                                                             |
| ----------------------- | --------------------------------------------------------------------------------- |
| Input                   | File JSON khiếu nại (`input/EC_001.json` đến `EC_050.json`).                      |
| Output                  | File JSON kết quả theo chuẩn `EC_POLICY_V1` trong `output/`.                      |
| Module phụ thuộc        | `src/data_loader.py`, `src/config.py`                                             |
| Module sử dụng output   | Hệ thống nộp bài & chấm điểm tự động                                              |
| Điều kiện lỗi cần xử lý | Case order rỗng item rows (`EC_005`), rate-limit API hoặc parse error từ LLM nhỏ. |

### Cách xác minh

```bash
python -m src.main
```

- **Kết quả mong đợi:** 50/50 cases xử lý hoàn tất, tạo 50 file JSON trong `output/` tuân thủ đúng schema.
- **Kết quả thực tế:** Hoàn thành toàn bộ 50 cases mượt mà, không bị crash, ghi nhận vết đầy đủ trong `trace.jsonl`.
- **Artifact/log:** `output/`, `logging/trace.jsonl`, `logging/metadata.json`, `trace.jsonl`, `metadata.json`.

## 5. Một quyết định kỹ thuật quan trọng

- **Bối cảnh:** Lựa chọn giữa việc phụ thuộc hoàn toàn vào LLM sinh JSON resolution hay kết hợp Agentic Logic với Deterministic Policy Engine.
- **Các phương án đã cân nhắc:**
  1. Phụ thuộc 100% vào LLM qua prompt.
  2. Xây dựng Deterministic Rule Engine trong `PolicyAgent` kết hợp Fallback mechanism khi LLM gặp lỗi parse/rate-limit.
- **Phương án đã chọn:** Phương án 2.
- **Lý do:** Trade-off giữa Correctness và Robustness. Việc sử dụng Deterministic Engine làm chốt chặn giúp kết quả tài chính (refund, làm tròn 2 chữ số thập phân) và Evidence IDs đạt độ chính xác tuyệt đối 100%, đồng thời đảm bảo pipeline không bao giờ bị dừng giữa chừng khi LLM gặp sự cố.

## 6. Một lỗi hoặc blocker đã xử lý

- **Triệu chứng/lỗi nguyên văn:** Điểm thành phần "Bằng chứng" (Evidence IDs) bị hạ do tình trạng đưa dư bằng chứng không liên quan (False Positive).
- **Lệnh hoặc bước tái hiện:** Kiểm tra kết quả chấm điểm cho mảng `evidence_ids`.
- **Nguyên nhân gốc:** Đưa mặc định tất cả các `item_id`, `seller_id`, `payment_id` vào mảng bằng chứng rồi cắt bớt 10 phần tử, dẫn đến thiếu `policy:<root_cause_code>` hoặc đưa thừa bằng chứng khi vụ việc chỉ liên quan tới thanh toán hay hủy đơn.
- **Cách xử lý:** Cấu trúc lại hàm sinh bằng chứng trong `PolicyAgent`, lọc bằng chứng chặt chẽ theo đúng `primary_issue` (ví dụ: lỗi hủy đơn `canceled_order_paid` chỉ đưa `order:`, `payment:` và `policy:`).
- **Cách xác minh sau khi sửa:** Chạy lại `python -m src.main` và kiểm tra lại danh sách evidence trong từng case.

## 7. Hiểu biết về luồng end-to-end

**Giải thích luồng hệ thống:**
1. **CoordinatorAgent** tiếp nhận file JSON từ `input/` và lấy `claimed_order_id`.
2. Dữ liệu đơn hàng, sản phẩm, thanh toán được nạp từ CSV thông qua `DataLoader` để loại bỏ hoàn toàn ảo giác.
3. Các domain agent đối soát thời gian giao hàng và tài chính.
4. **PolicyAgent** áp dụng 6 luật của `EC_POLICY_V1` để đưa ra quyết định hoàn tiền và lọc danh sách `evidence_ids` phù hợp.
5. **AuditorAgent** & **VerifierAgent** thẩm định lại định dạng, áp giới hạn danh sách entities ($\le 5$) và ghi log vết vào `trace.jsonl`.

## 8. Cam kết của thành viên

- [x] Nội dung báo cáo phản ánh đúng phần việc và mức hiểu của tôi.
- [x] Tôi có thể giải thích luồng end-to-end, không chỉ module mình phụ trách.
- [x] Tôi không ghi “đã chạy thành công” cho phần chưa được kiểm chứng.
- [x] Báo cáo không chứa `.env`, API key, token hoặc secret.
- [x] Báo cáo này không phải bản sao nguyên văn của báo cáo nhóm hoặc báo cáo thành viên khác.

**Họ và tên:** Hoàng Duy Linh
