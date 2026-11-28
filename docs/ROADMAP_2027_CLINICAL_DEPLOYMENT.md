# WomenOnco AI — Lộ Trình Đưa Vào Y Khoa Thực Tế (2026–2027)

Để **WomenOnco AI** không dừng ở bản demo mà thực sự giúp được phụ nữ mắc ung thư tại bệnh viện, dự án cần đi qua **4 giai đoạn triển khai lâm sàng chuẩn y khoa**:

## Giai đoạn 1: Chuẩn Hóa Dữ Liệu & Thẩm Định Hồi Cứu (Retrospective Validation)
- **Mục tiêu**: Chứng minh độ chính xác của thuật toán trên dữ liệu bệnh án thật (ẩn danh).
- **Hành động kỹ thuật**:
  - Dùng [`import_patients_from_csv`](file:///Users/macbook/WomenOnco-AI/backend/app/services/foundation_service.py) hoặc **HL7 FHIR R4** ([`fhir_service.py`](file:///Users/macbook/WomenOnco-AI/backend/app/services/fhir_service.py)) để nạp 500–2,000 hồ sơ bệnh nhân ẩn danh từ bệnh viện ung bướu hoặc bộ dữ liệu mở (TCGA-BRCA, METABRIC).
  - Huấn luyện lại mô hình trong [`ml_engine.py`](file:///Users/macbook/WomenOnco-AI/backend/app/services/ml_engine.py) và đo các chỉ số chuẩn y khoa: **AUROC, Brier Score, Sensitivity/Specificity**.

## Giai đoạn 2: Chạy Song Song Không Can Thiệp (Shadow-Mode Hospital Pilot)
- **Mục tiêu**: Bác sĩ vẫn điều trị theo phác đồ chuẩn, hệ thống chạy nền để kiểm chứng giá trị thực tế.
- **Hành động**:
  - Kết nối [`alert_engine_service.py`](file:///Users/macbook/WomenOnco-AI/backend/app/services/alert_engine_service.py) để phát hiện sớm ca tăng `ctDNA` / đột biến `ESR1` hoặc ca bị trễ mốc `<60 ngày` của WHO.
  - Ghi nhận xem AI có phát hiện tái phát/kháng thuốc sớm hơn chụp CT/MRI bao nhiêu tuần.

## Giai đoạn 3: Hỗ Trợ Quyết Định Có Bác Sĩ Giám Sát (Human-in-the-Loop SaMD)
- **Mục tiêu**: Mở cổng **Patient Companion** ([`patient_companion_service.py`](file:///Users/macbook/WomenOnco-AI/backend/app/services/patient_companion_service.py)) và **Precision Clinical Trial Matcher** ([`trial_matcher_service.py`](file:///Users/macbook/WomenOnco-AI/backend/app/services/trial_matcher_service.py)) cho Hội đồng Ung thư (Tumor Board) & bệnh nhân.
- **Pháp lý & Đạo đức**: Xin phê duyệt Hội đồng Đạo đức Nghiên cứu Y sinh (IRB) và đăng ký phần mềm hỗ trợ quyết định lâm sàng (SaMD) với cơ quan quản lý y tế.

## Giai đoạn 4: Đột Phá 2027+ (Molecular Interception & Federated Oncology)
- Triển khai **ctDNA Molecular Interception** (đổi sang Oral SERD/Inavolisib ngay khi phát hiện kháng thuốc phân tử), **Digital Tumor Twin** thử nghiệm phác đồ ảo, và **Federated Learning** liên kết nhiều bệnh viện tỉnh để mọi phụ nữ đều được tiếp cận AI chính xác ngang bệnh viện tuyến trung ương.
