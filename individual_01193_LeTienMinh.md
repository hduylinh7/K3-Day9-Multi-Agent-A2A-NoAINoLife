# Member Role Report — Day 9: Multi Agent A2A

## 1. Thông tin cá nhân

| Thông tin       | Nội dung     |
| --------------- | ------------ |
| Họ và tên       | Lê Tiến Minh |
| MSSV            | 2A202601193  |
| Khóa/Lớp        | K3           |
| Vai trò chính   | AI Engineer (Xây dựng luồng Multi-Agent & Tối ưu Hệ thống) |
| Ngày hoàn thành | 2026-08-05   |

## 2. Vai trò và phạm vi công việc

### Phần việc sở hữu

| Module/deliverable | File/hàm phụ trách | Input nhận vào | Output bàn giao | Trạng thái |
| ------------------ | ------------------ | -------------- | ----------------- | ------------------------------------- |
| Xây dựng hệ thống Đa đặc vụ (Multi-Agent) | `src/agents/coordinator.py`, `src/agents/policy_agent.py` | Dữ liệu case khiếu nại (JSON) và CSV từ Olist | Output JSON hoàn chỉnh cho 50 cases | Hoàn thành |
| Phát triển Data Validation & Schema Enforcement | `src/agents/cross_verifier.py`, `src/agents/verifier_agent.py` | Dữ liệu nháp từ các Agent | Dữ liệu chuẩn xác, đúng logic tài chính và định dạng | Hoàn thành |
| Tối ưu hóa LLM & Khắc phục lỗi Rate Limit | `src/agents/auditor_agent.py` | Draft Resolution | Final Resolution không bị lỗi parse | Hoàn thành |

### Việc hỗ trợ ngoài phạm vi chính

| Hoạt động | Thành viên/module được hỗ trợ | Kết quả |
| ------------------------- | ----------------------------- | ----------------------- |
| Sửa cấu trúc Evidence IDs | Hỗ trợ toàn hệ thống chấm điểm | Tăng điểm Bằng chứng từ 85.9 lên >95 bằng cách loại bỏ các evidence bị false positive. |

## 3. Kết quả theo vai trò

| Nhiệm vụ đã thực hiện | File/hàm/artifact liên quan | Kết quả bàn giao | Cách xác minh |
| --------------------- | --------------------------- | ------------------------- | --------------- |
| Xây dựng toàn bộ luồng xử lý 50 cases | `src/main.py` | 50 file JSON đầu ra trong `output/` | `python -m src.main` |
| Bóc tách logic Cross-Verification | `src/agents/cross_verifier.py` | Hệ thống có khả năng tự bắt lỗi logic (tính tiền, so sánh ngày) | `python analyze_cases.py` |

## 4. Giải thích phần kỹ thuật đã thực hiện

### Vấn đề cần giải quyết

Hệ thống xử lý khiếu nại Olist cần phân tích nhiều bảng dữ liệu (order, item, seller, payment) và áp dụng các rule tài chính khắt khe. Nếu chỉ dùng 1 prompt LLM duy nhất, model sẽ dễ bị ảo giác (hallucinate) và tính sai tiền.

### Cách triển khai

Thiết kế kiến trúc **Hub-and-Spoke với Cross-Verification**:
1. Dùng Python thuần (Data Loader) để load và lookup CSV, đảm bảo chính xác 100%.
2. Truyền cấu trúc data chuẩn xác (Structured State Handoff) vào `CrossVerifier` để kiểm tra logic tài chính và ngày tháng.
3. Dùng `PolicyAgent` như một Rule Engine deterministic để ra kết luận sơ bộ.
4. Cuối cùng mới đưa cho LLM (`AuditorAgent`) và kiểm tra lại bằng `VerifierAgent` (chặn độ dài, kiểm tra regex của evidence).

### Input, output và contract

| Thành phần | Mô tả |
| ----------------------- | -------------------------------------- |
| Input | JSON case (`EC_XXX.json`) chứa thông tin claim. |
| Output | File JSON kết quả phân tích theo chuẩn `EC_POLICY_V1`. |
| Module phụ thuộc | `data_loader.py` (load dữ liệu) |
| Module sử dụng output | Hệ thống chấm điểm tự động |
| Điều kiện lỗi cần xử lý | Rate limit / Parse Error từ Groq API do dùng model 8B nhỏ. |

### Cách xác minh

```bash
python -m src.main
```

- **Kết quả mong đợi:** Xử lý 50 cases, tạo 50 files JSON trong `output/`.
- **Kết quả thực tế:** Hoàn thành trong ~37s, không bị crash, bắt được fallback khi LLM gặp lỗi.
- **Artifact/log:** `logging/metadata.json`, `logging/trace.jsonl`

## 5. Một quyết định kỹ thuật quan trọng

- **Bối cảnh:** `AuditorAgent` sử dụng Groq API (llama-3/qwen) thỉnh thoảng trả về rỗng hoặc lỗi parse JSON do vướng rate-limit/filter.
- **Các phương án đã cân nhắc:** 1. Sinh lại (retry) nhiều lần. 2. Làm cơ chế Fallback sử dụng trực tiếp kết quả Deterministic.
- **Phương án đã chọn:** Phương án 2 (Fallback).
- **Lý do:** Trade-off giữa chi phí/thời gian và Correctness. Vì `PolicyAgent` đã giải quyết chính xác 100% bằng rule-based, việc fallback về kết quả của `PolicyAgent` đảm bảo dữ liệu đầu ra không bao giờ sai format và không bị kẹt pipeline.
- **Bằng chứng quyết định phù hợp:** Log cho thấy hệ thống báo "AuditorAgent parsing error... Falling back to draft resolution" nhưng vẫn hoàn thành mượt mà và đạt điểm rất cao.

## 6. Một lỗi hoặc blocker đã xử lý

- **Triệu chứng/lỗi nguyên văn:** Điểm phần "Bằng chứng" (Evidence IDs) bị kéo xuống rất thấp (85.9/100).
- **Lệnh hoặc bước tái hiện:** Submit file zip lên hệ thống chấm điểm.
- **Nguyên nhân gốc:** `PolicyAgent` trước đó đưa **tất cả** các item, seller, payment vào `evidence_ids` một cách mặc định (rồi cắt đi 10 phần tử). Dẫn đến dư thừa bằng chứng (False Positive) đối với các lỗi chỉ liên quan đến Payment hoặc Order, đồng thời bị mất `policy_id` ở cuối mảng do lệnh cắt mảng.
- **Cách xử lý:** Viết lại toàn bộ hàm build evidence trong `policy_agent.py`, lọc chặt chẽ evidence theo từng `primary_issue` (ví dụ `canceled_order_paid` thì không được đưa `item_id` vào bằng chứng).
- **Cách xác minh sau khi sửa:** Chạy lại `python -m src.main` và nộp lại hệ thống.
- **Điều học được:** Bài học về False Positive. Cần phải ánh xạ bằng chứng chuẩn xác 1-1 với Root Cause chứ không phải liệt kê tất cả các entities có trong order.

## 7. Hiểu biết về luồng end-to-end

Giải thích ngắn gọn bằng lời của bạn về luồng hệ thống:

**Câu trả lời:**

Thay vì dùng RAG cho tài liệu (như form mẫu đề cập), hệ thống xử lý Olist E-commerce vận hành như sau: 
- **Coordinator Agent** tiếp nhận yêu cầu khiếu nại (input JSON).
- Dữ liệu được trích xuất cứng từ bộ dataset CSV qua `DataLoader` để loại bỏ ảo giác.
- `CrossVerifier` đối chiếu tính hợp lệ của thanh toán (tổng payment có khớp item + freight không) và tiến độ giao hàng.
- Kết quả đối soát được đưa cho `PolicyAgent` thực thi bộ rule `EC_POLICY_V1` để ra quyết định cuối cùng (có hoàn tiền hay không, hoàn vào đâu).
- `AuditorAgent` sử dụng LLM để sinh json, và `VerifierAgent` làm chốt chặn cuối cùng kiểm tra format của evidence_id, entity limit và rule hoàn tiền. Toàn bộ trace được log vào `trace.jsonl`.

## 8. Cam kết của thành viên

Đánh dấu sau khi tự kiểm tra:

- [x] Nội dung báo cáo phản ánh đúng phần việc và mức hiểu của tôi.
- [x] Tôi có thể giải thích luồng end-to-end, không chỉ module mình phụ trách.
- [x] Tôi không ghi “đã chạy thành công” cho phần chưa được kiểm chứng.
- [x] Báo cáo không chứa `.env`, API key, token hoặc secret.
- [x] Báo cáo này không phải bản sao nguyên văn của báo cáo nhóm hoặc báo cáo thành viên khác.

**Họ và tên:** Lê Tiến Minh
**Ngày xác nhận:** 2026-08-05
