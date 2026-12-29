"""Canonical 5-class diabetic retinopathy grade definitions and clinical guidance.

Migrated from legacy Streamlit `model.py` and aligned with the ICDR severity scale.
"""

from __future__ import annotations

NUM_CLASSES = 5

CLASS_NAMES: dict[int, str] = {
    0: "No DR",
    1: "Mild NPDR",
    2: "Moderate NPDR",
    3: "Severe NPDR",
    4: "Proliferative DR",
}

CLASS_FULL_NAMES: dict[int, str] = {
    0: "No Diabetic Retinopathy",
    1: "Mild Non-Proliferative Diabetic Retinopathy",
    2: "Moderate Non-Proliferative Diabetic Retinopathy",
    3: "Severe Non-Proliferative Diabetic Retinopathy",
    4: "Proliferative Diabetic Retinopathy",
}

CLASS_METADATA: dict[int, dict[str, str]] = {
    0: {
        "id": "0",
        "name": "No DR",
        "full_name": "No Diabetic Retinopathy",
        "display_label": "0 — No DR",
        "severity": "No Apparent Retinopathy",
        "urgency": "Routine",
        "referable": "false",
        "color": "#059669",
        "bg_color": "#ECFDF5",
        "border_color": "#A7F3D0",
        "summary": (
            "No visible signs of diabetic retinopathy were detected in this retinal "
            "fundus photograph."
        ),
        "recommendation": (
            "Continue routine annual dilated eye examinations and maintain optimal "
            "glycemic, blood pressure, and lipid control as advised by a clinician."
        ),
        "findings": (
            "Normal retinal appearance without detectable microaneurysms, "
            "hemorrhages, or exudates."
        ),
    },
    1: {
        "id": "1",
        "name": "Mild NPDR",
        "full_name": "Mild Non-Proliferative Diabetic Retinopathy",
        "display_label": "1 — Mild NPDR",
        "severity": "Mild Non-Proliferative (NPDR)",
        "urgency": "Low-Moderate",
        "referable": "false",
        "color": "#CA8A04",
        "bg_color": "#FEFCE8",
        "border_color": "#FDE047",
        "summary": (
            "Features consistent with early, mild non-proliferative diabetic "
            "retinopathy were detected. Periodic monitoring helps track progression."
        ),
        "recommendation": (
            "Schedule a comprehensive dilated eye exam with an ophthalmologist "
            "or optometrist within 6–12 months and review diabetes management."
        ),
        "findings": "Microaneurysms only (tiny focal dilations of retinal capillaries).",
    },
    2: {
        "id": "2",
        "name": "Moderate NPDR",
        "full_name": "Moderate Non-Proliferative Diabetic Retinopathy",
        "display_label": "2 — Moderate NPDR",
        "severity": "Moderate Non-Proliferative (NPDR)",
        "urgency": "Moderate",
        "referable": "true",
        "color": "#EA580C",
        "bg_color": "#FFF7ED",
        "border_color": "#FDBA74",
        "summary": (
            "Signs consistent with moderate non-proliferative diabetic retinopathy "
            "were detected. Specialist evaluation is recommended to confirm grade "
            "and assess for diabetic macular edema."
        ),
        "recommendation": (
            "Arrange an ophthalmology consultation within 3–6 months for detailed "
            "clinical examination and retinal imaging (such as OCT) as appropriate."
        ),
        "findings": (
            "More than microaneurysms alone—such as scattered hemorrhages, hard "
            "exudates, or cotton-wool spots—but less than severe NPDR."
        ),
    },
    3: {
        "id": "3",
        "name": "Severe NPDR",
        "full_name": "Severe Non-Proliferative Diabetic Retinopathy",
        "display_label": "3 — Severe NPDR",
        "severity": "Severe Non-Proliferative (NPDR)",
        "urgency": "High",
        "referable": "true",
        "color": "#DC2626",
        "bg_color": "#FEF2F2",
        "border_color": "#FCA5A5",
        "summary": (
            "Features consistent with severe non-proliferative diabetic retinopathy "
            "were detected, indicating elevated risk of progression to proliferative disease."
        ),
        "recommendation": (
            "Seek prompt evaluation by a retina specialist / ophthalmologist "
            "(typically within 2–4 weeks) for confirmation and management planning."
        ),
        "findings": (
            "Extensive intraretinal hemorrhages, venous beading, and/or prominent "
            "intraretinal microvascular abnormalities (IRMA)."
        ),
    },
    4: {
        "id": "4",
        "name": "Proliferative DR",
        "full_name": "Proliferative Diabetic Retinopathy",
        "display_label": "4 — Proliferative DR",
        "severity": "Proliferative (PDR)",
        "urgency": "Urgent",
        "referable": "true",
        "color": "#991B1B",
        "bg_color": "#FEF2F2",
        "border_color": "#F87171",
        "summary": (
            "Features consistent with advanced, proliferative diabetic retinopathy "
            "were detected. Timely specialist assessment is strongly advised."
        ),
        "recommendation": (
            "Seek urgent assessment by a retina specialist / ophthalmologist to "
            "confirm findings and evaluate vision-preserving interventions."
        ),
        "findings": (
            "Neovascularization (abnormal fragile blood vessel growth), vitreous "
            "or preretinal hemorrhage, or fibrous proliferation."
        ),
    },
}


def get_class_info(class_id: int) -> dict[str, str]:
    """Return metadata dictionary for a DR grade index (0–4)."""
    if class_id not in CLASS_METADATA:
        raise ValueError(f"Invalid DR class id: {class_id}. Expected 0–4.")
    return CLASS_METADATA[class_id]
