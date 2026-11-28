# WomenOnco AI — Tài Liệu Kiến Trúc & Hướng Dẫn Vận Hành

## 1. Tổng Quan Dự Án
**WomenOnco AI** là nền tảng AI & Công nghệ Thông tin Y tế tích hợp toàn bộ vòng đời chăm sóc và nghiên cứu ung thư ở phụ nữ cho 4 nhóm bệnh chính:
- **Ung thư vú (Breast Cancer)** — cập nhật chuẩn NCCN/ASCO/WHO GBCI 2025–2026 (`HER2-ultralow`, `T-DXd`, `Inavolisib`, `ctDNA ESR1 -> Oral SERDs`, `AI 5-year mammography risk`).
- **Ung thư cổ tử cung (Cervical Cancer)** — chuẩn WHO HPV genotyping & theo dõi lấp khoảng trống từ test dương tính đến điều trị.
- **Ung thư buồng trứng (Ovarian Cancer)** — phân tầng `CA-125/HE4/O-RADS`, `BRCA1/2`, `HRD` và theo dõi kháng platinum.
- **Ung thư nội mạc tử cung (Endometrial Cancer)** — tích hợp phân nhóm phân tử FIGO 2023 (`POLEmut`, `MMRd/MSI-H`, `p53abn`, `NSMP`).

> **Lưu ý y khoa**: Nền tảng đóng vai trò **hỗ trợ quyết định lâm sàng (Decision Support) & nghiên cứu**, không thay thế bác sĩ chuyên khoa, kết quả giải phẫu bệnh/sinh thiết, hay thử nghiệm lâm sàng.

---

## 2. Kiến Trúc 5 Tầng + Cổng Bệnh Nhân & Liên Thông Y Tế

| Tầng | Module chính | Chức năng cốt lõi | Endpoint tiêu biểu |
| :--- | :--- | :--- | :--- |
| **1. Cancer Foundation** | `foundation_service.py`, `knowledge_base.py`, `seed_data.py` | Hồ sơ dọc EHR, Timeline hợp nhất, Knowledge Base WHO/NCCN, Bulk CSV Import | `GET /api/v1/foundation/patients`, `POST /api/v1/foundation/patients/import-csv` |
| **2. Clinical AI** | `clinical_ai_service.py` | Sàng lọc sớm, Hỗ trợ chẩn đoán đa phương thức, Tính Stage TNM/FIGO, Gợi ý phác đồ | `GET /api/v1/clinical-ai/patients/{id}/early-detection`, `.../staging-support` |
| **3. Precision Oncology** | `precision_service.py` | Hồ sơ cá thể hóa & Dự báo xác suất đáp ứng từng thuốc/phác đồ (`0–100%`) | `GET /api/v1/precision/patients/{id}/profile` |
| **4. Cancer Evolution** | `evolution_service.py` | Dự báo kháng trị (`ctDNA`, `ESR1`), Di căn theo cơ quan, Tái phát 1/3/5 năm, Tiến hóa dòng tế bào | `GET /api/v1/evolution/patients/{id}/resistance`, `.../tumor-evolution` |
| **5. Frontier Research** | `frontier_service.py`, `ml_engine.py` | Digital Tumor Twin (mô phỏng 24 tuần), AI Hypothesis Generator, 5 Phát minh AI tương lai, ML Cohort Risk | `POST /api/v1/frontier/patients/{id}/simulate`, `GET /api/v1/frontier/hypotheses`, `POST /api/v1/frontier/ml/train` |
| **6. Patient Companion, FHIR & Security** | `patient_companion_service.py`, `fhir_service.py`, `security.py` | Giải thích tiếng Việt dễ hiểu cho bệnh nhân, Theo dõi mốc WHO `<60 ngày`, Xuất/Nhập HL7 FHIR R4, RBAC & Audit Log | `GET /api/v1/companion/patients/{id}`, `GET /api/v1/interop/fhir/patients/{id}`, `GET /api/v1/audit/logs` |

---

## 3. Các Phát Minh CNTT/AI Tiên Phong (Tầng 5.3)
Endpoint: `GET /api/v1/frontier/patients/{patient_id}/future-inventions`
1. **Image-Only 5-Year Future Cancer Risk AI**: Dự báo nguy cơ ung thư vú trước 5 năm từ ảnh nhũ ảnh bình thường.
2. **ctDNA Molecular Interception Copilot**: Phát hiện kháng thuốc phân tử qua sinh thiết lỏng trước 3–6 tháng so với CT/MRI để chuyển hướng sớm sang Oral SERD / Inavolisib.
3. **Patient-Specific Digital Tumor Twin**: Thử nghiệm ảo phác đồ trên bản sao số khối u trước khi điều trị thật.
4. **Autonomous WHO `<60-Day` Care-Cascade Navigator**: Ngăn bệnh nhân bị rơi rụng giữa sàng lọc dương tính và điều trị.
5. **Federated Women's Oncology Mesh**: Huấn luyện AI liên viện bảo toàn quyền riêng tư cho các phân nhóm hiếm.

---

## 4. Hướng Dẫn Chạy & Triển Khai

### Chạy trực tiếp (Local)
```bash
cd backend
.venv/bin/uvicorn app.main:app --reload --port 8000
```
- **Dashboard Web**: `http://127.0.0.1:8000/`
- **Swagger OpenAPI Docs**: `http://127.0.0.1:8000/docs`

### Chạy bằng Docker
```bash
cd backend
docker build -t womenonco-ai .
docker run -p 8000:8000 womenonco-ai
```

### Chạy Kiểm Thử Tự Động
```bash
cd backend
.venv/bin/pytest -v tests/test_platform.py
```

---

## 5. Định Dạng CSV Nạp Cohort Hàng Loạt
Khi dùng nút **Import Cohort CSV** trên Dashboard hoặc `POST /api/v1/foundation/patients/import-csv`:
```csv
patient_code,full_name,age,cancer_type,stage,molecular_subtype,er_status,her2_status,brca_status,pik3ca_mut,esr1_mut,ctdna_vaf_pct,treatment_regimen,treatment_response
WO-BR-101,Nguyen Thi A,50,breast,Stage IIB,Luminal B,Positive,Ultralow,WT,true,false,2.4,Inavolisib + Palbociclib + Fulvestrant,Ongoing
```
