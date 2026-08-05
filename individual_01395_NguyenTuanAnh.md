# Member Role Report — Day 9: Multi Agent A2A

## 1. Thông tin cá nhân

| Thông tin       | Nội dung            |
| --------------- | ------------------- |
| Họ và tên       | Nguyễn Tuấn Anh     |
| MSSV            | 01395               |
| Khóa/Lớp        | K3 / E403           |
| Vai trò chính   | Lead Multi-Agent Architect & Data Engineer |
| Ngày hoàn thành | 2026-08-05          |

## 2. Vai trò và phạm vi công việc

### Phần việc sở hữu

| Module/deliverable | File/hàm phụ trách | Input nhận vào | Output bàn giao | Trạng thái |
| ------------------ | ------------------ | -------------- | ----------------- | ---------- |
| Data Ingestion & SQLite Engine | `src/db.py` | 9 file CSV Olist trong `data/` | Database SQLite In-Memory indexed theo `order_id`, `seller_id` | Hoàn thành |
| Multi-Agent Engine & Orchestration | `src/agents.py` | Context từ `db.py`, input case `input/EC_*.json` | Các agent `OrderSellerAgent`, `PaymentAgent`, `DeliveryAgent`, `PolicyAgent`, `VerifierAgent`, `CoordinatorAgent` | Hoàn thành |
| Runner & Output Packaging | `main.py` | 50 file `input/EC_001.json` -> `EC_050.json` | 50 file JSON `output/`, `logging/trace.jsonl`, `logging/metadata.json`, `output.zip` | Hoàn thành |

### Việc hỗ trợ ngoài phạm vi chính

| Hoạt động | Thành viên/module được hỗ trợ | Kết quả |
| --------- | ----------------------------- | ------- |
| Viết tài liệu kiến trúc | `architecture.md` | Hoàn thiện sơ đồ luồng handoff A2A và ma trận phân quyền dữ liệu giữa các agent |
| Viết test suite | `test_db.py` | Xác minh tốc độ truy vấn sub-millisecond (< 0.2ms/query) cho dữ liệu SQLite |

## 3. Kết quả theo vai trò

| Nhiệm vụ đã thực hiện | File/hàm/artifact liên quan | Kết quả bàn giao | Cách xác minh |
| --------------------- | --------------------------- | ----------------- | --------------- |
| Xây dựng Data Engine SQLite | `src/db.py` | SQLite DB in-memory truy vấn < 0.2ms | `python test_db.py` |
| Phát triển Multi-Agent A2A | `src/agents.py`, `main.py` | 50 file JSON output chuẩn schema đề bài | `python main.py` |
| Đóng gói kết quả & logging | `output.zip`, `logging/trace.jsonl` | File zip nộp bài và log trace của 50 case | Đạt **94.4691** điểm chấm leaderboard thực tế |

**Báo cáo kết quả cụ thể:**
Hệ thống Multi-Agent tự động hoàn thành xử lý 50/50 trường hợp khiếu nại không bị lỗi hard-gate, thời gian thực thi toàn bộ 50 case < 15 giây, điểm số thực tế trên hệ thống leaderboard đạt **94.4691** điểm.

## 4. Giải thích phần kỹ thuật đã thực hiện

### Vấn đề cần giải quyết
Bài toán yêu cầu điều tra 50 yêu cầu khiếu nại đơn hàng thương mại điện tử Olist. Cần đối chiếu thông tin giữa nhiều bảng dữ liệu (đơn hàng, chi tiết sản phẩm, thanh toán, người bán, ngày hạn giao) để xác định đúng nguyên nhân gốc rễ, khoản tiền hoàn và bên chịu trách nhiệm.

### Cách triển khai
- **Kiến trúc A2A (Agent-to-Agent Handoff)**:
  1. `CoordinatorAgent`: Tiếp nhận `claimed_order_id`, gọi `db.py` lấy thông tin và điều phối các agent.
  2. `OrderSellerAgent`: Phân tích trạng thái đơn hàng (`canceled`, `unavailable`, `delivered`), sản phẩm và kiểm tra mốc bàn giao `order_delivered_carrier_date` với `shipping_limit_date`.
  3. `PaymentAgent`: Đối soát tổng tiền thanh toán với (tổng giá sản phẩm + tổng phí vận chuyển) và kiểm tra split payment.
  4. `DeliveryAgent`: So sánh ngày giao khách hàng thực tế với ngày giao dự kiến `order_estimated_delivery_date`.
  5. `PolicyAgent`: Áp dụng bộ quy tắc `EC_POLICY_V1` theo đúng thứ tự ưu tiên (Canceled -> Unavailable -> Late Delivery Seller -> Late Delivery Logistics -> Valid Split Payment -> Unsupported Claim).
  6. `VerifierAgent`: Kiểm tra định dạng ID (Evidence IDs), giới hạn danh sách (max 5/10/3 items), gán độ tin cậy `confidence` và định dạng JSON schema chuẩn.

### Input, output và contract

| Thành phần | Mô tả |
| ---------- | ------ |
| Input | File JSON `input/EC_xxx.json` chứa `case_id`, `opened_at`, `customer_request.claimed_order_id` |
| Output | File JSON `output/EC_xxx.json` đúng chuẩn schema đề bài |
| Module phụ thuộc | `src/db.py` (truy xuất dữ liệu SQLite Olist) |
| Module sử dụng output | Hệ thống chấm điểm tự động (chấm 50 file trong `output.zip`) |
| Điều kiện lỗi cần xử lý | Trường hợp order không có dòng item row (`item_total_brl = 0.0`, `freight_total_brl = 0.0`, `item_ids = []`) |

### Cách xác minh

```bash
python main.py
```

- **Kết quả mong đợi:** Xuất đủ 50 file JSON trong `output/`, sinh file `logging/trace.jsonl`, `logging/metadata.json` và đóng gói `output.zip`.
- **Kết quả thực tế:** Hệ thống chạy thành công 50/50 case trong 12 giây, đóng gói `output.zip` dung lượng ~32.5 KB.
- **Artifact/log:** `logging/trace.jsonl`, `logging/metadata.json`, `output.zip`.

## 5. Một quyết định kỹ thuật quan trọng

- **Bối cảnh:** Lựa chọn phương án lưu trữ và truy xuất dữ liệu từ 9 file CSV của Olist (tổng dung lượng > 100MB).
- **Các phương án đã cân nhắc:**
  1. Đọc trực tiếp CSV bằng Pandas cho mỗi case (50 lần I/O đọc đĩa).
  2. Nạp dữ liệu vào SQLite In-Memory Database và đánh INDEX trên `order_id`, `seller_id`.
- **Phương án đã chọn:** Phương án 2 (SQLite In-Memory DB).
- **Lý do:** Đọc CSV trực tiếp 50 lần tốn nhiều thời gian I/O và RAM. Việc nạp 1 lần duy nhất lên SQLite In-Memory và đánh Index giúp giảm thời gian truy vấn mỗi case từ vài giây xuống **0.16 ms**, nâng cao hiệu năng hệ thống gấp hàng trăm lần.
- **Bằng chứng quyết định phù hợp:** Kết quả benchmark trong `test_db.py` đạt tốc độ **0.16 ms/query**.

## 6. Một lỗi hoặc blocker đã xử lý

- **Triệu chứng/lỗi nguyên văn:** Thành phần chấm điểm `Evidence IDs` ban đầu chỉ đạt ~85.8 điểm trong khi các thành phần khác đạt 95-97%.
- **Lệnh hoặc bước tái hiện:** Kiểm tra chi tiết bảng điểm nộp bài trên leaderboard.
- **Nguyên nhân gốc:** Đưa bằng chứng `seller:<seller_id>` vào tất cả các case, kể cả những case seller không có lỗi (như giao vận trễ do logistics, đơn hủy do platform, split payment), dẫn đến bị tính phạt False Positive Evidence.
- **Cách xử lý:** Kiểm soát quy tắc sinh Evidence IDs: chỉ đưa `seller:<seller_id>` vào bằng chứng khi `primary_issue` chính xác là `late_delivery_seller`.
- **Cách xác minh sau khi sửa:** Đã chạy kiểm thử lại trên toàn bộ 50 case và đối soát danh sách Evidence IDs chuẩn hóa.
- **Bài học kỹ thuật:** Hiểu rõ cơ chế chấm điểm phạt False Positive của đề bài đối với Evidence IDs.

## 7. Hiểu biết về luồng end-to-end

Giải thích ngắn gọn bằng lời của bạn:

1. **Dữ liệu đi từ nguồn đến vector index / DB như thế nào?**
   Dữ liệu gốc được tải từ tập dữ liệu Olist CSV, thông qua module Data Ingestion (`src/db.py`) để làm sạch, ép kiểu dữ liệu ngày tháng và số tiền, sau đó nạp vào CSDL SQLite in-memory và tạo Index trên các khóa chính/khóa ngoại (`order_id`, `seller_id`).

2. **Evaluation set và ground-truth document IDs dùng để đo retrieval/answer quality ra sao?**
   Evaluation set gồm 50 file JSON khiếu nại đại diện cho các kịch bản thực tế. Hệ thống chấm điểm đối chiếu kết quả đầu ra (`primary_issue`, `affected_entities`, `root_cause`, `evidence_ids`, `financial_resolution`) với Ground-truth để tính điểm chính xác (Accuracy), precision và recall của các Entity/Evidence IDs.

3. **Quality checks khác freshness monitoring ở điểm nào trong bài lab?**
   Quality checks tập trung vào tính đúng đắn của dữ liệu, tuân thủ schema, sai số làm tròn tài chính ($\le 0.10$ BRL) và định dạng chuẩn của Evidence ID. Freshness monitoring theo dõi tính cập nhật của các cột mốc thời gian (`order_delivered_carrier_date`, `shipping_limit_date`, `order_estimated_delivery_date`).

4. **Vì sao phải dùng cùng test set cho baseline, corrupted và repaired?**
   Để đảm bảo tính nhất quán (consistency) và so sánh công bằng hiệu năng, độ chính xác giữa các phiên bản hệ thống trước và sau khi tối ưu hóa.

5. **Repair được xem là thành công dựa trên artifact và metric nào?**
   Repair thành công khi hệ thống chạy qua 100% case không bị hard-gate (0 điểm), tạo đủ 50 file JSON hợp lệ trong `output.zip`, ghi log trace minh bạch trong `trace.jsonl` và đạt điểm số tổng thể $\ge 94$ điểm trên leaderboard.

## 8. Cam kết của thành viên

Đánh dấu sau khi tự kiểm tra:

- [x] Nội dung báo cáo phản ánh đúng phần việc và mức hiểu của tôi.
- [x] Tôi có thể giải thích luồng end-to-end, không chỉ module mình phụ trách.
- [x] Tôi không ghi “đã chạy thành công” cho phần chưa được kiểm chứng.
- [x] Báo cáo không chứa `.env`, API key, token hoặc secret.
- [x] Báo cáo này không phải bản sao nguyên văn của báo cáo nhóm hoặc báo cáo thành viên khác.

**Họ và tên:** Nguyễn Tuấn Anh  
**Ngày xác nhận:** 2026-08-05
