from app.models.patient import Patient
from app.services.clinical_ai_service import _infer_subtype


def build_patient_companion_guide(patient: Patient) -> dict:
    """Translate complex clinical/genomic data into empathetic plain language + WHO <60-day cascade tracker."""
    bio = patient.biomarkers[-1] if patient.biomarkers else None
    diag = patient.diagnoses[-1] if patient.diagnoses else None
    pat = patient.pathology_records[-1] if patient.pathology_records else None
    scr = patient.screenings[-1] if patient.screenings else None
    subtype = _infer_subtype(patient)

    explanations: list[dict] = []
    if bio:
        if bio.er_status == "Positive":
            explanations.append({
                "term": "ER+ (Thụ thể nội tiết dương tính)",
                "meaning_vi": "Tế bào u phát triển nhờ tín hiệu hormone estrogen. Tin tích cực là bệnh thường đáp ứng tốt với thuốc kháng nội tiết (uống/tiêm) kết hợp thuốc nhắm trúng đích.",
            })
        if bio.her2_status in ("3+/Positive", "Positive", "1+", "2+/ISH-", "Ultralow"):
            explanations.append({
                "term": f"HER2 ({bio.her2_status})",
                "meaning_vi": "Thụ thể HER2 giúp dẫn đường cho các thuốc liên hợp kháng thể-thuốc thế hệ mới (như T-DXd) tiêu diệt tế bào u chính xác hơn.",
            })
        if bio.brca_status in ("BRCA1", "BRCA2"):
            explanations.append({
                "term": f"Đột biến {bio.brca_status}",
                "meaning_vi": "Đột biến gen sửa chữa DNA; mở ra cơ hội dùng thuốc nhắm trúng đích PARP (Olaparib/Niraparib) rất hiệu quả và cần tư vấn tầm soát cho người thân nữ.",
            })
        if bio.esr1_mut:
            explanations.append({
                "term": "Đột biến ESR1 (qua ctDNA)",
                "meaning_vi": "Khối u đang thay đổi để kháng lại thuốc ức chế aromatase cũ. Bác sĩ có thể cân nhắc chuyển sang thuốc Oral SERD thế hệ mới (như Elacestrant).",
            })
        if bio.mmr_msi_status and "dmmr" in bio.mmr_msi_status.lower():
            explanations.append({
                "term": "dMMR / MSI-H",
                "meaning_vi": "Khối u có nhiều dấu ấn miễn dịch, giúp liệu pháp miễn dịch (Pembrolizumab/Dostarlimab) kích hoạt hệ miễn dịch tự nhiên nhận diện và tiêu diệt tế bào ung thư.",
            })
        if bio.ctdna_vaf_pct is not None:
            explanations.append({
                "term": f"ctDNA (Sinh thiết lỏng: {bio.ctdna_vaf_pct}%)",
                "meaning_vi": "Đo lượng DNA khối u lưu hành trong máu để theo dõi đáp ứng thuốc hoặc phát hiện tái phát sớm hơn chụp chiếu thông thường.",
            })

    # WHO <60-day care cascade check
    cascade_steps = [
        {"step": "1. Sàng lọc / Phát hiện sớm", "completed": bool(scr or patient.imaging_records)},
        {"step": "2. Sinh thiết & Giải phẫu bệnh", "completed": bool(pat and pat.confirmed_by_biopsy)},
        {"step": "3. Xét nghiệm Biomarker / Gen", "completed": bool(bio)},
        {"step": "4. Chẩn đoán & Phân giai đoạn", "completed": bool(diag)},
        {"step": "5. Khởi trị / Phác đồ", "completed": bool(patient.treatments)},
    ]

    days_to_tx = None
    who_target_met = None
    if scr and patient.treatments:
        first_tx = patient.treatments[0].start_date
        days_to_tx = (first_tx - scr.event_date).days
        who_target_met = days_to_tx <= 60

    pending = [s["step"] for s in cascade_steps if not s["completed"]]
    questions_for_doctor = [
        f"Với phân nhóm phân tử ({subtype}), phương án điều trị ưu tiên nhất hiện tại là gì?",
        "Tôi có cần làm thêm xét nghiệm gen (BRCA, PIK3CA) hoặc sinh thiết lỏng ctDNA để theo dõi đáp ứng không?",
        "Tác dụng phụ thường gặp nhất của phác đồ sắp tới là gì và cách phòng tránh tại nhà?",
    ]
    if pending:
        questions_for_doctor.insert(0, f"Các bước còn thiếu ({', '.join(pending)}) dự kiến hoàn thành vào ngày nào để kịp mốc <60 ngày của WHO?")

    return {
        "patient_id": patient.id,
        "patient_code": patient.patient_code,
        "full_name": patient.full_name,
        "cancer_type": patient.cancer_type,
        "plain_language_summary_vi": (
            f"Chào {patient.full_name}, hồ sơ của bạn thuộc nhóm {patient.cancer_type.upper()} "
            f"({diag.overall_stage if diag else 'Đang đánh giá giai đoạn'}, phân nhóm: {subtype}). "
            "Hệ thống đã tổng hợp các chỉ dấu sinh học quan trọng để bạn dễ trao đổi cùng bác sĩ."
        ),
        "biomarker_explanations": explanations,
        "who_60_day_cascade": {
            "steps": cascade_steps,
            "days_from_screen_to_treatment": days_to_tx,
            "who_60_day_target_met": who_target_met,
            "pending_steps": pending,
        },
        "questions_for_next_doctor_visit": questions_for_doctor,
    }
