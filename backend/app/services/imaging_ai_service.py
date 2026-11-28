import math
from app.core.config import settings


def analyze_grayscale_radiomics(
    pixels_2d: list[list[float]],
    modality: str = "Mammography",
    patient_age: int = 50,
) -> dict:
    """
    Compute quantitative radiomics features from a 2D grayscale medical image matrix (values 0..255).
    Extracts breast density proxy, Shannon texture entropy, bilateral/quadrant asymmetry,
    and focal hyperdense cluster ratio to estimate lesion & 5-year parenchymal risk.
    """
    if not pixels_2d or not pixels_2d[0]:
        raise ValueError("Image matrix must be non-empty")

    rows = len(pixels_2d)
    cols = len(pixels_2d[0])
    flat = [max(0.0, min(255.0, float(v))) for row in pixels_2d for v in row]
    n = len(flat)

    mean_intensity = sum(flat) / n
    variance = sum((v - mean_intensity) ** 2 for v in flat) / n
    std_dev = math.sqrt(variance)

    # Dense parenchyma / high-attenuation ratio (pixels > 165/255)
    dense_ratio = sum(1 for v in flat if v >= 165.0) / n
    # Focal hyperdense / microcalcification-like cluster ratio (pixels > 215/255)
    hyperdense_ratio = sum(1 for v in flat if v >= 215.0) / n

    # 16-bin Shannon entropy for texture heterogeneity
    bins = [0] * 16
    for v in flat:
        idx = min(15, int(v // 16))
        bins[idx] += 1
    entropy = 0.0
    for count in bins:
        if count > 0:
            p = count / n
            entropy -= p * math.log2(p)
    norm_entropy = entropy / 4.0  # max log2(16) = 4.0

    # Left vs Right half asymmetry index
    mid = max(1, cols // 2)
    left_vals = [pixels_2d[r][c] for r in range(rows) for c in range(mid)]
    right_vals = [pixels_2d[r][c] for r in range(rows) for c in range(mid, cols)]
    left_mean = sum(left_vals) / max(1, len(left_vals))
    right_mean = sum(right_vals) / max(1, len(right_vals))
    asymmetry = abs(left_mean - right_mean) / 255.0

    # Breast density BI-RADS A-D proxy
    if dense_ratio < 0.15:
        density_cat = "A (Almost entirely fatty)"
    elif dense_ratio < 0.35:
        density_cat = "B (Scattered fibroglandular densities)"
    elif dense_ratio < 0.55:
        density_cat = "C (Heterogeneously dense — consider supplemental US/MRI)"
    else:
        density_cat = "D (Extremely dense — high masking risk; supplemental MRI recommended)"

    # Composite radiomics risk score (0..1)
    risk = (
        0.10
        + 0.30 * min(1.0, hyperdense_ratio * 6.0)
        + 0.25 * norm_entropy
        + 0.20 * min(1.0, asymmetry * 3.0)
        + 0.15 * dense_ratio
        + (0.05 if patient_age >= 50 else 0.0)
    )
    risk = round(max(0.05, min(0.97, risk)), 3)

    if risk >= 0.70:
        tier = "High Suspicion (BI-RADS 4C/5 Equivalent — Urgent Biopsy)"
    elif risk >= 0.45:
        tier = "Moderate / Indeterminate (Supplemental MRI/Ultrasound Advised)"
    else:
        tier = "Low Baseline Radiomics Risk (Routine Screening)"

    return {
        "modality": modality,
        "matrix_shape": [rows, cols],
        "mean_intensity": round(mean_intensity, 2),
        "texture_std_dev": round(std_dev, 2),
        "shannon_texture_entropy": round(entropy, 3),
        "dense_tissue_ratio": round(dense_ratio, 3),
        "hyperdense_cluster_ratio": round(hyperdense_ratio, 4),
        "asymmetry_index": round(asymmetry, 4),
        "estimated_density_category": density_cat,
        "radiomics_risk_score": risk,
        "five_year_parenchymal_risk_pct": round(min(45.0, risk * 38.0), 1),
        "clinical_impression": tier,
        "disclaimer": f"Quantitative radiomics research tool; radiologist & biopsy confirmation required. {settings.clinical_disclaimer}",
    }
