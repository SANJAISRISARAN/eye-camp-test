"""RetinaScreen AI — Diabetic Retinopathy Detection Web Application.

Uses the trained PyTorch ResNet50 checkpoint (models/original_resnet50_final.pth)
for 5-class diabetic retinopathy screening with interactive Plotly visualizations.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from PIL import Image

from model import (
    CLASS_METADATA,
    CLASS_NAMES,
    DEFAULT_MODEL_PATH,
    EVALUATION_DIR,
    IMAGENET_MEAN,
    IMAGENET_STD,
    IMAGE_SIZE,
    NUM_CLASSES,
    PROJECT_ROOT,
    REPORTS_DIR,
    build_report_dataframe,
    build_text_summary,
    get_preprocessed_preview,
    load_and_validate_image,
    load_model,
    predict_image,
    save_report_to_outputs,
)

LOGO_PATH = PROJECT_ROOT / "assets" / "logo.png"

# ---------------------------------------------------------------------------
# Page configuration
# ---------------------------------------------------------------------------

page_icon: Any = Image.open(LOGO_PATH) if LOGO_PATH.exists() else "👁️"

st.set_page_config(
    page_title="RetinaScreen AI · Diabetic Retinopathy Detection",
    page_icon=page_icon,
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Custom CSS — clean clinical medical-imaging aesthetic
# ---------------------------------------------------------------------------

CUSTOM_CSS = """
<style>
    /* Global canvas & typography */
    .stApp {
        background-color: #F4F7FA;
        color: #0F172A;
    }
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 3rem;
        max-width: 1320px;
    }

    /* Sidebar polish */
    section[data-testid="stSidebar"] {
        background: #FFFFFF;
        border-right: 1px solid #E2E8F0;
    }
    section[data-testid="stSidebar"] .block-container {
        padding-top: 1.25rem;
    }

    /* Hero header */
    .hero-banner {
        background: linear-gradient(125deg, #0B2545 0%, #0F4C5C 58%, #0D9488 100%);
        border-radius: 16px;
        padding: 1.75rem 2rem;
        color: #FFFFFF;
        margin-bottom: 1.25rem;
        box-shadow: 0 10px 28px rgba(11, 37, 69, 0.14);
    }
    .hero-title {
        font-size: 1.75rem;
        font-weight: 700;
        letter-spacing: -0.02em;
        margin: 0 0 0.35rem 0;
        line-height: 1.2;
        color: #FFFFFF;
    }
    .hero-subtitle {
        font-size: 0.96rem;
        color: rgba(241, 245, 249, 0.90);
        margin: 0 0 1rem 0;
        max-width: 780px;
        line-height: 1.48;
    }
    .hero-badges {
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
    }
    .hero-badge {
        background: rgba(255, 255, 255, 0.14);
        border: 1px solid rgba(255, 255, 255, 0.24);
        color: #F8FAFC;
        padding: 0.26rem 0.7rem;
        border-radius: 999px;
        font-size: 0.76rem;
        font-weight: 600;
        letter-spacing: 0.01em;
    }

    /* Elevated white cards */
    .ui-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 14px;
        padding: 1.25rem 1.35rem;
        box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04);
        margin-bottom: 1rem;
    }
    .ui-card-title {
        font-size: 0.82rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #64748B;
        margin: 0 0 0.65rem 0;
    }

    /* Verdict card */
    .verdict-card {
        border-radius: 14px;
        padding: 1.35rem 1.5rem;
        margin-bottom: 1rem;
        box-shadow: 0 4px 16px rgba(15, 23, 42, 0.05);
    }
    .verdict-label {
        font-size: 0.75rem;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        margin-bottom: 0.35rem;
    }
    .verdict-main {
        font-size: 1.6rem;
        font-weight: 800;
        letter-spacing: -0.02em;
        margin: 0 0 0.25rem 0;
        line-height: 1.2;
    }
    .verdict-severity {
        font-size: 0.92rem;
        font-weight: 600;
        color: #334155;
        margin-bottom: 0.9rem;
    }
    .verdict-metrics {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 0.75rem;
        margin-top: 0.85rem;
    }
    .verdict-metric-box {
        background: rgba(255, 255, 255, 0.82);
        border: 1px solid rgba(15, 23, 42, 0.08);
        border-radius: 10px;
        padding: 0.6rem 0.75rem;
    }
    .verdict-metric-label {
        font-size: 0.7rem;
        font-weight: 600;
        color: #64748B;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    .verdict-metric-val {
        font-size: 1.05rem;
        font-weight: 700;
        color: #0F172A;
        margin-top: 0.1rem;
    }

    /* Metric KPI tiles */
    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
        gap: 0.85rem;
        margin-bottom: 1rem;
    }
    .kpi-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 1rem 1.15rem;
        box-shadow: 0 1px 6px rgba(15, 23, 42, 0.03);
    }
    .kpi-label {
        font-size: 0.74rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #64748B;
        margin-bottom: 0.3rem;
    }
    .kpi-value {
        font-size: 1.45rem;
        font-weight: 800;
        color: #0F172A;
        letter-spacing: -0.02em;
    }
    .kpi-sub {
        font-size: 0.76rem;
        color: #0D9488;
        font-weight: 600;
        margin-top: 0.15rem;
    }

    /* Sidebar status card */
    .status-box {
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 0.9rem 1rem;
        margin: 0.75rem 0 1rem 0;
    }
    .status-dot {
        display: inline-block;
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background: #10B981;
        margin-right: 0.45rem;
        box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.2);
    }
    .status-row {
        display: flex;
        justify-content: space-between;
        font-size: 0.78rem;
        color: #475569;
        padding: 0.2rem 0;
        border-bottom: 1px dashed #E2E8F0;
    }
    .status-row:last-child {
        border-bottom: none;
    }
    .status-row strong {
        color: #0F172A;
        font-weight: 600;
    }

    /* Class legend pills */
    .legend-item {
        display: flex;
        align-items: center;
        gap: 0.5rem;
        font-size: 0.8rem;
        color: #334155;
        padding: 0.28rem 0;
    }
    .legend-swatch {
        width: 10px;
        height: 10px;
        border-radius: 3px;
        flex-shrink: 0;
    }

    /* Guidance / disclaimer boxes */
    .guidance-box {
        background: #F0FDFA;
        border-left: 4px solid #0D9488;
        border-radius: 8px;
        padding: 0.9rem 1.05rem;
        font-size: 0.89rem;
        color: #134E4A;
        line-height: 1.5;
        margin-bottom: 0.75rem;
    }
    .disclaimer-box {
        background: #FFFBEB;
        border: 1px solid #FDE68A;
        border-left: 4px solid #D97706;
        border-radius: 10px;
        padding: 0.85rem 1.05rem;
        font-size: 0.83rem;
        color: #78350F;
        line-height: 1.5;
    }
    .empty-state {
        background: #FFFFFF;
        border: 1.5px dashed #CBD5E1;
        border-radius: 14px;
        padding: 2.6rem 1.5rem;
        text-align: center;
        color: #475569;
        margin-top: 0.5rem;
    }
    .empty-state h3 {
        color: #0F172A;
        margin: 0.5rem 0 0.35rem 0;
        font-size: 1.15rem;
    }
    .empty-state p {
        margin: 0 auto;
        max-width: 520px;
        font-size: 0.9rem;
        line-height: 1.5;
    }

    /* Grade guide card */
    .guide-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 1rem 1.2rem;
        margin-bottom: 0.75rem;
        box-shadow: 0 1px 4px rgba(15, 23, 42, 0.03);
    }

    /* Tabs styling */
    .stTabs [data-baseweb="tab-list"] {
        gap: 0.4rem;
        background: #FFFFFF;
        padding: 0.35rem;
        border-radius: 12px;
        border: 1px solid #E2E8F0;
        margin-bottom: 1rem;
    }
    .stTabs [data-baseweb="tab"] {
        height: 40px;
        padding: 0 1rem;
        border-radius: 8px;
        font-weight: 600;
        font-size: 0.88rem;
        color: #475569;
    }
    .stTabs [aria-selected="true"] {
        background: #0F4C5C !important;
        color: #FFFFFF !important;
    }
</style>
"""

st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Cached model loader & evaluation loader
# ---------------------------------------------------------------------------


@st.cache_resource(show_spinner="Loading trained ResNet50 checkpoint...")
def get_cached_model() -> tuple[Any, Any, dict[str, Any]]:
    """Load the model once and share it across reruns and users."""
    return load_model(DEFAULT_MODEL_PATH)


@st.cache_data(show_spinner=False)
def load_evaluation_artifacts() -> dict[str, Any]:
    """Load saved test-set evaluation metrics if present in outputs/evaluation."""
    data: dict[str, Any] = {}
    files = {
        "final_metrics": EVALUATION_DIR / "final_metrics.csv",
        "classification_report": EVALUATION_DIR / "classification_report.csv",
        "confusion_matrix": EVALUATION_DIR / "confusion_matrix.csv",
        "experiment_comparison": EVALUATION_DIR / "experiment_comparison.csv",
    }
    for key, path in files.items():
        if path.exists():
            try:
                data[key] = pd.read_csv(path, index_col=0 if key in ("classification_report", "confusion_matrix") else None)
            except Exception:
                pass

    for img_key in ("confusion_matrix_img", "roc_curve_img"):
        fname = "confusion_matrix.png" if img_key == "confusion_matrix_img" else "roc_curve.png"
        p = EVALUATION_DIR / fname
        if p.exists():
            data[img_key] = p
    return data


# ---------------------------------------------------------------------------
# Plotly chart builders
# ---------------------------------------------------------------------------


def make_probability_chart(prediction: dict[str, Any]) -> go.Figure:
    """Create a clear horizontal bar chart of softmax probabilities across all 5 classes."""
    classes = list(reversed(prediction["all_classes"]))
    labels = [c["display_label"] for c in classes]
    pcts = [c["probability"] * 100.0 for c in classes]
    colors = [
        c["color"] if c["is_predicted"] else "#CBD5E1"
        for c in classes
    ]
    text_labels = [
        f"  <b>{c['probability'] * 100:.2f}%</b>  (Predicted)"
        if c["is_predicted"]
        else f"  {c['probability'] * 100:.2f}%"
        for c in classes
    ]
    hover_text = [
        f"<b>{c['display_label']}</b><br>"
        f"Severity: {c['severity']}<br>"
        f"Probability: {c['probability'] * 100:.2f}%"
        for c in classes
    ]

    fig = go.Figure(
        go.Bar(
            x=pcts,
            y=labels,
            orientation="h",
            marker=dict(
                color=colors,
                line=dict(
                    color=[c["color"] if c["is_predicted"] else "#94A3B8" for c in classes],
                    width=1.2,
                ),
            ),
            text=text_labels,
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{customdata}<extra></extra>",
            customdata=hover_text,
        )
    )
    fig.update_layout(
        height=310,
        margin=dict(l=12, r=96, t=18, b=36),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(
            title="Softmax Probability (%)",
            range=[0, 108],
            ticksuffix="%",
            showgrid=True,
            gridcolor="#E2E8F0",
            zeroline=True,
            zerolinecolor="#CBD5E1",
            tickfont=dict(size=12, color="#475569"),
            title_font=dict(size=12, color="#475569"),
        ),
        yaxis=dict(
            tickfont=dict(size=12.5, color="#0F172A"),
            automargin=True,
        ),
        font=dict(family="Inter, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif"),
    )
    return fig


def make_batch_distribution_chart(entries: list[dict[str, Any]]) -> go.Figure:
    """Create a class-distribution bar chart for batch screening results."""
    counts = [0] * NUM_CLASSES
    for e in entries:
        counts[e["prediction"]["predicted_class"]] += 1

    labels = [f"{i} - {CLASS_METADATA[i]['short_name']}" for i in range(NUM_CLASSES)]
    colors = [CLASS_METADATA[i]["color"] for i in range(NUM_CLASSES)]

    fig = go.Figure(
        go.Bar(
            x=labels,
            y=counts,
            marker=dict(color=colors, line=dict(color="#FFFFFF", width=1)),
            text=counts,
            textposition="outside",
            hovertemplate="<b>%{x}</b><br>Images: %{y}<extra></extra>",
        )
    )
    fig.update_layout(
        height=290,
        margin=dict(l=12, r=12, t=24, b=36),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(tickfont=dict(size=12, color="#0F172A")),
        yaxis=dict(
            title="Number of Images",
            dtick=1 if max(counts, default=0) <= 10 else None,
            showgrid=True,
            gridcolor="#E2E8F0",
            zerolinecolor="#CBD5E1",
        ),
    )
    return fig


def make_confusion_matrix_chart(cm_df: pd.DataFrame) -> go.Figure:
    """Interactive Plotly heatmap for the saved confusion matrix."""
    z = cm_df.values
    labels = list(cm_df.columns)
    text = [[str(v) for v in row] for row in z]

    fig = go.Figure(
        go.Heatmap(
            z=z,
            x=labels,
            y=labels,
            text=text,
            texttemplate="<b>%{text}</b>",
            textfont=dict(size=13),
            colorscale=[
                [0.0, "#F8FAFC"],
                [0.25, "#CCFBF1"],
                [0.55, "#2DD4BF"],
                [1.0, "#0F4C5C"],
            ],
            showscale=True,
            hovertemplate="Actual: <b>%{y}</b><br>Predicted: <b>%{x}</b><br>Count: <b>%{z}</b><extra></extra>",
        )
    )
    fig.update_layout(
        height=400,
        margin=dict(l=16, r=16, t=24, b=16),
        paper_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(title="Predicted Class", side="bottom"),
        yaxis=dict(title="Actual Class", autorange="reversed"),
    )
    return fig


def make_per_class_metrics_chart(report_df: pd.DataFrame) -> go.Figure:
    """Grouped bar chart of per-class Precision, Recall, and F1-score."""
    class_rows = [r for r in report_df.index if r not in ("accuracy", "macro avg", "weighted avg")]
    sub = report_df.loc[class_rows]

    fig = go.Figure()
    series = [
        ("precision", "Precision", "#0F4C5C"),
        ("recall", "Recall", "#0D9488"),
        ("f1-score", "F1-Score", "#38BDF8"),
    ]
    for col, label, color in series:
        if col in sub.columns:
            fig.add_trace(
                go.Bar(
                    name=label,
                    x=class_rows,
                    y=(sub[col].astype(float) * 100.0).round(2),
                    marker_color=color,
                    hovertemplate=f"<b>%{{x}}</b><br>{label}: %{{y:.2f}}%<extra></extra>",
                )
            )
    fig.update_layout(
        barmode="group",
        height=390,
        margin=dict(l=16, r=16, t=30, b=36),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        yaxis=dict(
            title="Score (%)",
            range=[0, 105],
            ticksuffix="%",
            showgrid=True,
            gridcolor="#E2E8F0",
        ),
        xaxis=dict(tickfont=dict(size=12, color="#0F172A")),
    )
    return fig


def make_experiment_comparison_chart(comp_df: pd.DataFrame) -> go.Figure:
    """Bar chart comparing validation accuracy and Macro F1 across experiments."""
    models_col = comp_df["Model"].tolist()
    colors_acc = ["#0F4C5C" if "Original" in m else "#94A3B8" for m in models_col]
    colors_f1 = ["#0D9488" if "Original" in m else "#CBD5E1" for m in models_col]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="Validation Accuracy",
            x=models_col,
            y=(comp_df["Validation Accuracy"].astype(float) * 100.0).round(2),
            marker_color=colors_acc,
            text=(comp_df["Validation Accuracy"].astype(float) * 100.0).round(2).astype(str) + "%",
            textposition="outside",
        )
    )
    fig.add_trace(
        go.Bar(
            name="Validation Macro F1",
            x=models_col,
            y=(comp_df["Validation Macro F1"].astype(float) * 100.0).round(2),
            marker_color=colors_f1,
            text=(comp_df["Validation Macro F1"].astype(float) * 100.0).round(2).astype(str) + "%",
            textposition="outside",
        )
    )
    fig.update_layout(
        barmode="group",
        height=370,
        margin=dict(l=16, r=16, t=30, b=50),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        yaxis=dict(
            title="Score (%)",
            range=[0, 96],
            ticksuffix="%",
            showgrid=True,
            gridcolor="#E2E8F0",
        ),
        xaxis=dict(tickangle=-15),
    )
    return fig


# ---------------------------------------------------------------------------
# Load model with clear error state if checkpoint is missing or invalid
# ---------------------------------------------------------------------------

try:
    model, device, model_meta = get_cached_model()
    model_load_error: str | None = None
except Exception as exc:
    model, device, model_meta = None, None, {}
    model_load_error = str(exc)

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

with st.sidebar:
    brand_col1, brand_col2 = st.columns([1, 3], vertical_alignment="center")
    with brand_col1:
        if LOGO_PATH.exists():
            st.image(str(LOGO_PATH), width=56)
        else:
            st.markdown("## 👁️")
    with brand_col2:
        st.markdown(
            "<div style='line-height:1.15;'>"
            "<div style='font-size:1.15rem;font-weight:800;color:#0B2545;'>RetinaScreen AI</div>"
            "<div style='font-size:0.75rem;color:#64748B;font-weight:600;'>DR Detection System</div>"
            "</div>",
            unsafe_allow_html=True,
        )

    if model_load_error is None:
        st.markdown(
            f"""
            <div class="status-box">
                <div style="font-size:0.8rem;font-weight:700;color:#065F46;margin-bottom:0.5rem;">
                    <span class="status-dot"></span>Model Checkpoint Verified
                </div>
                <div class="status-row"><span>Checkpoint</span><strong>{model_meta['model_filename']}</strong></div>
                <div class="status-row"><span>Architecture</span><strong>{model_meta['architecture']}</strong></div>
                <div class="status-row"><span>Classes</span><strong>{model_meta['num_classes']} (0–4)</strong></div>
                <div class="status-row"><span>State Keys</span><strong>{model_meta['state_dict_keys']}</strong></div>
                <div class="status-row"><span>Parameters</span><strong>{model_meta['total_parameters'] / 1e6:.2f}M</strong></div>
                <div class="status-row"><span>Size</span><strong>{model_meta['file_size_mb']} MB</strong></div>
                <div class="status-row"><span>Device</span><strong>{model_meta['device']}</strong></div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.error(f"Model failed to load:\n\n{model_load_error}")

    st.markdown(
        "<div style='font-size:0.74rem;font-weight:700;text-transform:uppercase;letter-spacing:0.06em;color:#64748B;margin:0.8rem 0 0.35rem 0;'>"
        "Severity Scale (0–4)</div>",
        unsafe_allow_html=True,
    )
    legend_html = "".join(
        f"<div class='legend-item'>"
        f"<span class='legend-swatch' style='background:{CLASS_METADATA[i]['color']};'></span>"
        f"<span><strong>{i}</strong> · {CLASS_METADATA[i]['name']}</span>"
        f"</div>"
        for i in range(NUM_CLASSES)
    )
    st.markdown(legend_html, unsafe_allow_html=True)

    st.markdown("<div style='height:0.8rem;'></div>", unsafe_allow_html=True)
    st.markdown(
        """
        <div class="disclaimer-box">
            <strong>Screening Notice:</strong> Results are produced by an AI model
            for educational and research screening support only. They are
            <strong>not</strong> a medical diagnosis. Always confirm findings with
            a qualified ophthalmologist.
        </div>
        """,
        unsafe_allow_html=True,
    )

# ---------------------------------------------------------------------------
# Hero Header
# ---------------------------------------------------------------------------

st.markdown(
    """
    <div class="hero-banner">
        <div class="hero-title">AI-Based Diabetic Retinopathy Detection System</div>
        <div class="hero-subtitle">
            Upload a retinal fundus photograph to classify diabetic retinopathy across five
            severity stages using your trained ResNet50 deep learning model, complete with
            softmax confidence scores, interactive probability charts, and exportable reports.
        </div>
        <div class="hero-badges">
            <span class="hero-badge">ResNet50 · Trained Checkpoint</span>
            <span class="hero-badge">5-Class Softmax Classification</span>
            <span class="hero-badge">224×224 ImageNet Preprocessing</span>
            <span class="hero-badge">PyTorch · torch.no_grad()</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

if model_load_error is not None:
    st.error(
        "Inference is unavailable because the trained checkpoint could not be loaded. "
        f"Expected location: `{DEFAULT_MODEL_PATH}`.\n\nError: `{model_load_error}`"
    )
    st.stop()

# ---------------------------------------------------------------------------
# Main Navigation Tabs
# ---------------------------------------------------------------------------

tab_screen, tab_batch, tab_perf, tab_guide = st.tabs(
    [
        "Fundus Screening",
        "Batch Analysis",
        "Model Performance",
        "Grading Guide & Specs",
    ]
)

# ---------------------------------------------------------------------------
# TAB 1: Single Image Fundus Screening
# ---------------------------------------------------------------------------

with tab_screen:
    st.markdown(
        "#### Upload Retinal Fundus Image\n"
        "<span style='color:#64748B;font-size:0.9rem;'>"
        "Supported formats: JPG, JPEG, PNG, BMP, TIFF, WebP · Automatically converted to RGB."
        "</span>",
        unsafe_allow_html=True,
    )

    uploaded_file = st.file_uploader(
        "Choose a retinal fundus image",
        type=["jpg", "jpeg", "png", "bmp", "tif", "tiff", "webp"],
        accept_multiple_files=False,
        label_visibility="collapsed",
        key="single_uploader",
    )

    if uploaded_file is None:
        st.markdown(
            """
            <div class="empty-state">
                <div style="font-size:2.4rem;">👁️</div>
                <h3>Ready for Retinal Screening</h3>
                <p>
                    Drag and drop a retinal fundus image into the upload box above, or click
                    <strong>Browse files</strong>. The image will be validated, converted to RGB,
                    resized to 224×224, normalized, and scored across all five diabetic retinopathy
                    categories using <code>original_resnet50_final.pth</code>.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        try:
            rgb_image, image_info = load_and_validate_image(
                uploaded_file.getvalue(), filename=uploaded_file.name
            )
            prediction = predict_image(model, rgb_image, device)
        except ValueError as err:
            st.error(f"**Invalid Image Upload:** {err}")
        except Exception as err:
            st.error(f"**Inference Error:** Could not analyze this image. Details: {err}")
        else:
            meta = prediction["class_info"]
            entry = {"image_info": image_info, "prediction": prediction}

            col_img, col_res = st.columns([1.0, 1.35], gap="large")

            with col_img:
                st.markdown("<div class='ui-card-title'>Retinal Fundus Image</div>", unsafe_allow_html=True)
                show_preprocessed = st.toggle(
                    "Preview 224×224 model input",
                    value=False,
                    help="Displays the exact resized RGB image before ImageNet normalization.",
                )
                if show_preprocessed:
                    preview_img = get_preprocessed_preview(rgb_image)
                    st.image(preview_img, caption="Resized 224×224 RGB input tensor preview", width="stretch")
                else:
                    st.image(rgb_image, caption=f"{image_info['filename']} ({image_info['dimensions']})", width="stretch")

                quality = image_info["quality"]
                q_badge_color = "#059669" if quality["status"] == "Good" else "#D97706"
                size_str = f"{image_info['file_size_kb']} KB" if image_info["file_size_kb"] is not None else "—"
                mode_str = (
                    f"{image_info['original_mode']} → RGB"
                    if image_info["original_mode"] != "RGB"
                    else "RGB"
                )

                st.markdown(
                    f"""
                    <div class="ui-card" style="padding:0.95rem 1.1rem;">
                        <div class="ui-card-title" style="margin-bottom:0.45rem;">Image Metadata & Quality Check</div>
                        <div class="status-row"><span>Format</span><strong>{image_info['format']}</strong></div>
                        <div class="status-row"><span>Dimensions</span><strong>{image_info['dimensions']}</strong></div>
                        <div class="status-row"><span>Color Mode</span><strong>{mode_str}</strong></div>
                        <div class="status-row"><span>File Size</span><strong>{size_str}</strong></div>
                        <div class="status-row"><span>Brightness / Contrast</span><strong>{quality['mean_brightness']} / {quality['contrast_std']}</strong></div>
                        <div class="status-row"><span>Quality Check</span><strong style="color:{q_badge_color};">{quality['status']}</strong></div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if quality["notes"]:
                    st.warning("Image quality notes:\n- " + "\n- ".join(quality["notes"]))

            with col_res:
                st.markdown(
                    f"""
                    <div class="verdict-card" style="background:{meta['bg_color']}; border:1.5px solid {meta['border_color']}; border-left:6px solid {meta['color']};">
                        <div class="verdict-label" style="color:{meta['color']};">Predicted Classification</div>
                        <div class="verdict-main" style="color:{meta['color']};">{prediction['display_label']}</div>
                        <div class="verdict-severity">{meta['severity']}</div>
                        <div style="font-size:0.9rem;color:#1E293B;line-height:1.5;">{meta['summary']}</div>
                        <div class="verdict-metrics">
                            <div class="verdict-metric-box">
                                <div class="verdict-metric-label">Confidence</div>
                                <div class="verdict-metric-val">{prediction['confidence'] * 100:.2f}%</div>
                            </div>
                            <div class="verdict-metric-box">
                                <div class="verdict-metric-label">Urgency</div>
                                <div class="verdict-metric-val">{meta['urgency']}</div>
                            </div>
                            <div class="verdict-metric-box">
                                <div class="verdict-metric-label">Inference Time</div>
                                <div class="verdict-metric-val">{prediction['inference_time_ms']:.1f} ms</div>
                            </div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                st.markdown(
                    f"""
                    <div class="guidance-box">
                        <strong>Recommended Next Step:</strong> {meta['recommendation']}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                st.markdown("<div class='ui-card-title' style='margin-top:0.8rem;'>Probability Distribution (All 5 Classes)</div>", unsafe_allow_html=True)
                prob_fig = make_probability_chart(prediction)
                st.plotly_chart(prob_fig, width="stretch", config={"displayModeBar": False})

            # Detailed Probability Table & Export Controls
            st.markdown("---")
            st.markdown("#### Detailed Probability Table")

            prob_rows = [
                {
                    "Class ID": c["class_id"],
                    "Category": c["label"],
                    "Severity Level": c["severity"],
                    "Probability (%)": c["probability"] * 100.0,
                    "Status": "Predicted" if c["is_predicted"] else "—",
                }
                for c in prediction["all_classes"]
            ]
            prob_df = pd.DataFrame(prob_rows)

            st.dataframe(
                prob_df,
                width="stretch",
                hide_index=True,
                column_config={
                    "Class ID": st.column_config.NumberColumn(format="%d", width="small"),
                    "Probability (%)": st.column_config.ProgressColumn(
                        "Probability (%)",
                        format="%.2f%%",
                        min_value=0.0,
                        max_value=100.0,
                    ),
                },
            )

            # Export / Save row
            st.markdown("#### Export Screening Report")
            exp_col1, exp_col2, exp_col3, exp_col4 = st.columns(4)

            report_df = build_report_dataframe([entry])
            csv_bytes = report_df.to_csv(index=False).encode("utf-8")
            json_bytes = json.dumps(
                {
                    "image": image_info,
                    "prediction": {
                        "predicted_class": prediction["predicted_class"],
                        "predicted_label": prediction["predicted_label"],
                        "confidence_pct": prediction["confidence_pct"],
                        "urgency": meta["urgency"],
                        "probabilities_pct": {
                            c["display_label"]: c["probability_pct"]
                            for c in prediction["all_classes"]
                        },
                        "inference_time_ms": prediction["inference_time_ms"],
                        "timestamp": prediction["timestamp"],
                    },
                    "model": {
                        "checkpoint": model_meta["model_filename"],
                        "architecture": model_meta["architecture"],
                    },
                    "disclaimer": "AI-assisted screening result only. Not a medical diagnosis.",
                },
                indent=2,
            ).encode("utf-8")
            txt_bytes = build_text_summary(entry, model_meta).encode("utf-8")

            stem = Path(image_info["filename"]).stem.replace(" ", "_")

            with exp_col1:
                st.download_button(
                    "Download CSV",
                    data=csv_bytes,
                    file_name=f"dr_report_{stem}.csv",
                    mime="text/csv",
                    width="stretch",
                )
            with exp_col2:
                st.download_button(
                    "Download JSON",
                    data=json_bytes,
                    file_name=f"dr_report_{stem}.json",
                    mime="application/json",
                    width="stretch",
                )
            with exp_col3:
                st.download_button(
                    "Download Summary TXT",
                    data=txt_bytes,
                    file_name=f"dr_summary_{stem}.txt",
                    mime="text/plain",
                    width="stretch",
                )
            with exp_col4:
                if st.button("Save to outputs/", type="primary", width="stretch", key="save_single"):
                    saved_csv, saved_json = save_report_to_outputs(
                        [entry], model_meta, output_dir=REPORTS_DIR, prefix=f"single_{stem}"
                    )
                    st.success(f"Saved `{saved_csv.name}` and `{saved_json.name}` to `outputs/reports/`.")

            st.caption(
                f"Softmax probabilities sum to `{sum(prediction['probabilities'].values()):.6f}` · "
                "Predicted using `torch.no_grad()` on `original_resnet50_final.pth`. "
                "Consult an ophthalmologist for clinical diagnosis."
            )

# ---------------------------------------------------------------------------
# TAB 2: Batch Analysis
# ---------------------------------------------------------------------------

with tab_batch:
    st.markdown(
        "#### Batch Retinal Fundus Screening\n"
        "<span style='color:#64748B;font-size:0.9rem;'>"
        "Upload multiple fundus images to run inference in sequence and export a combined report."
        "</span>",
        unsafe_allow_html=True,
    )

    batch_files = st.file_uploader(
        "Upload multiple retinal fundus images",
        type=["jpg", "jpeg", "png", "bmp", "tif", "tiff", "webp"],
        accept_multiple_files=True,
        label_visibility="collapsed",
        key="batch_uploader",
    )

    if not batch_files:
        st.markdown(
            """
            <div class="empty-state">
                <div style="font-size:2.2rem;">📂</div>
                <h3>No Batch Selected</h3>
                <p>
                    Select two or more retinal fundus photographs to generate a summary
                    severity distribution, per-image probabilities, and a consolidated CSV/JSON report.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        batch_entries: list[dict[str, Any]] = []
        batch_errors: list[tuple[str, str]] = []
        batch_thumbs: list[tuple[Image.Image, dict[str, Any]]] = []

        progress = st.progress(0.0, text="Starting batch inference...")
        total = len(batch_files)
        for i, f in enumerate(batch_files, start=1):
            progress.progress((i - 1) / total, text=f"Analyzing {i}/{total}: {f.name}")
            try:
                img, info = load_and_validate_image(f.getvalue(), filename=f.name)
                pred = predict_image(model, img, device)
                item = {"image_info": info, "prediction": pred}
                batch_entries.append(item)
                batch_thumbs.append((img, item))
            except Exception as exc:
                batch_errors.append((f.name, str(exc)))
        progress.progress(1.0, text=f"Completed {len(batch_entries)}/{total} image(s).")
        progress.empty()

        if batch_errors:
            with st.expander(f"⚠️ {len(batch_errors)} file(s) could not be processed", expanded=True):
                for fname, msg in batch_errors:
                    st.error(f"**{fname}:** {msg}")

        if batch_entries:
            referable = sum(1 for e in batch_entries if e["prediction"]["predicted_class"] >= 2)
            severe_plus = sum(1 for e in batch_entries if e["prediction"]["predicted_class"] >= 3)
            avg_conf = (
                sum(e["prediction"]["confidence"] for e in batch_entries) / len(batch_entries) * 100.0
            )
            avg_ms = (
                sum(e["prediction"]["inference_time_ms"] for e in batch_entries) / len(batch_entries)
            )

            st.markdown(
                f"""
                <div class="kpi-grid">
                    <div class="kpi-card">
                        <div class="kpi-label">Processed Images</div>
                        <div class="kpi-value">{len(batch_entries)}</div>
                        <div class="kpi-sub">of {total} uploaded</div>
                    </div>
                    <div class="kpi-card">
                        <div class="kpi-label">Referable DR (≥ Grade 2)</div>
                        <div class="kpi-value">{referable}</div>
                        <div class="kpi-sub">{referable / len(batch_entries) * 100:.1f}% of batch</div>
                    </div>
                    <div class="kpi-card">
                        <div class="kpi-label">Severe / Proliferative (≥ 3)</div>
                        <div class="kpi-value">{severe_plus}</div>
                        <div class="kpi-sub">High/Urgent follow-up</div>
                    </div>
                    <div class="kpi-card">
                        <div class="kpi-label">Avg. Confidence</div>
                        <div class="kpi-value">{avg_conf:.1f}%</div>
                        <div class="kpi-sub">{avg_ms:.1f} ms / image</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            b_col1, b_col2 = st.columns([1.2, 1.0], gap="large")
            with b_col1:
                st.markdown("#### Severity Distribution")
                st.plotly_chart(
                    make_batch_distribution_chart(batch_entries),
                    width="stretch",
                    config={"displayModeBar": False},
                )
            with b_col2:
                st.markdown("#### Filter Results")
                selected_labels = st.multiselect(
                    "Show predicted categories:",
                    options=[f"{i} - {CLASS_NAMES[i]}" for i in range(NUM_CLASSES)],
                    default=[f"{i} - {CLASS_NAMES[i]}" for i in range(NUM_CLASSES)],
                )
                filtered_entries = [
                    e for e in batch_entries if e["prediction"]["display_label"] in selected_labels
                ]
                st.info(f"Showing **{len(filtered_entries)}** of **{len(batch_entries)}** analyzed image(s).")

                batch_df = build_report_dataframe(batch_entries)
                b_csv = batch_df.to_csv(index=False).encode("utf-8")
                st.download_button(
                    "Download Batch CSV",
                    data=b_csv,
                    file_name="dr_batch_results.csv",
                    mime="text/csv",
                    width="stretch",
                )
                if st.button("Save Batch to outputs/", type="primary", width="stretch", key="save_batch"):
                    c_path, j_path = save_report_to_outputs(
                        batch_entries, model_meta, output_dir=REPORTS_DIR, prefix="batch_screening"
                    )
                    st.success(f"Saved `{c_path.name}` and `{j_path.name}` to `outputs/reports/`.")

            st.markdown("#### Batch Results Table")
            if filtered_entries:
                st.dataframe(
                    build_report_dataframe(filtered_entries),
                    width="stretch",
                    hide_index=True,
                )

                with st.expander("View Image Gallery"):
                    cols_per_row = 3
                    shown = [t for t in batch_thumbs if t[1]["prediction"]["display_label"] in selected_labels]
                    for start in range(0, len(shown), cols_per_row):
                        row_cols = st.columns(cols_per_row)
                        for col, (img, item) in zip(row_cols, shown[start : start + cols_per_row]):
                            pred = item["prediction"]
                            c_meta = pred["class_info"]
                            with col:
                                st.image(img, width="stretch")
                                st.markdown(
                                    f"<div style='border-left:4px solid {c_meta['color']};background:{c_meta['bg_color']};"
                                    f"padding:0.45rem 0.65rem;border-radius:6px;margin-bottom:0.75rem;font-size:0.82rem;'>"
                                    f"<strong>{item['image_info']['filename']}</strong><br>"
                                    f"<span style='color:{c_meta['color']};font-weight:700;'>{pred['display_label']}</span>"
                                    f" · {pred['confidence_pct']:.1f}%"
                                    f"</div>",
                                    unsafe_allow_html=True,
                                )

# ---------------------------------------------------------------------------
# TAB 3: Model Performance (Verified Test Evaluation Artifacts)
# ---------------------------------------------------------------------------

with tab_perf:
    eval_data = load_evaluation_artifacts()
    if not eval_data:
        st.info(
            "No saved evaluation artifacts were found in `outputs/evaluation/`. "
            "Place `final_metrics.csv`, `classification_report.csv`, `confusion_matrix.csv`, "
            "and plot images there to view the benchmark dashboard."
        )
    else:
        st.markdown(
            "#### Validated Test Set Performance\n"
            "<span style='color:#64748B;font-size:0.9rem;'>"
            "Metrics loaded directly from the saved evaluation files for your trained "
            "<code>original_resnet50_final.pth</code> checkpoint."
            "</span>",
            unsafe_allow_html=True,
        )

        if "final_metrics" in eval_data and not eval_data["final_metrics"].empty:
            fm = eval_data["final_metrics"].iloc[0]
            st.markdown(
                f"""
                <div class="kpi-grid">
                    <div class="kpi-card">
                        <div class="kpi-label">Test Accuracy</div>
                        <div class="kpi-value">{float(fm['Test_Accuracy']) * 100:.2f}%</div>
                        <div class="kpi-sub">Held-out evaluation</div>
                    </div>
                    <div class="kpi-card">
                        <div class="kpi-label">Macro ROC-AUC (OvR)</div>
                        <div class="kpi-value">{float(fm['Macro_ROC_AUC_OVR']):.4f}</div>
                        <div class="kpi-sub">One-vs-Rest</div>
                    </div>
                    <div class="kpi-card">
                        <div class="kpi-label">Macro F1-Score</div>
                        <div class="kpi-value">{float(fm['Macro_F1']):.4f}</div>
                        <div class="kpi-sub">Balanced across 5 classes</div>
                    </div>
                    <div class="kpi-card">
                        <div class="kpi-label">Macro Precision / Recall</div>
                        <div class="kpi-value">{float(fm['Macro_Precision']):.3f} / {float(fm['Macro_Recall']):.3f}</div>
                        <div class="kpi-sub">{int(fm['Test_Images'])} test images</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        p_col1, p_col2 = st.columns(2, gap="large")
        with p_col1:
            if "confusion_matrix" in eval_data:
                st.markdown("#### Confusion Matrix (Interactive)")
                st.plotly_chart(
                    make_confusion_matrix_chart(eval_data["confusion_matrix"]),
                    width="stretch",
                )
        with p_col2:
            if "classification_report" in eval_data:
                st.markdown("#### Per-Class Precision, Recall & F1")
                st.plotly_chart(
                    make_per_class_metrics_chart(eval_data["classification_report"]),
                    width="stretch",
                )

        if "experiment_comparison" in eval_data:
            st.markdown("#### Experiment Comparison (Why Original ResNet50 Was Selected)")
            st.plotly_chart(
                make_experiment_comparison_chart(eval_data["experiment_comparison"]),
                width="stretch",
            )
            with st.expander("View Raw Experiment Comparison Table"):
                st.dataframe(eval_data["experiment_comparison"], width="stretch", hide_index=True)

        if "classification_report" in eval_data:
            with st.expander("View Detailed Classification Report Table"):
                st.dataframe(eval_data["classification_report"].round(4), width="stretch")

        if "roc_curve_img" in eval_data or "confusion_matrix_img" in eval_data:
            with st.expander("View Original Saved Evaluation Figures (ROC Curve & Confusion Matrix)"):
                f_col1, f_col2 = st.columns(2)
                with f_col1:
                    if "roc_curve_img" in eval_data:
                        st.image(str(eval_data["roc_curve_img"]), caption="Saved ROC Curve", width="stretch")
                with f_col2:
                    if "confusion_matrix_img" in eval_data:
                        st.image(
                            str(eval_data["confusion_matrix_img"]),
                            caption="Saved Confusion Matrix",
                            width="stretch",
                        )

# ---------------------------------------------------------------------------
# TAB 4: Grading Guide & Technical Specs
# ---------------------------------------------------------------------------

with tab_guide:
    st.markdown("#### Diabetic Retinopathy Severity Classification Guide (0–4)")
    for idx in range(NUM_CLASSES):
        c = CLASS_METADATA[idx]
        st.markdown(
            f"""
            <div class="guide-card" style="border-left:5px solid {c['color']};">
                <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem;">
                    <div style="font-size:1.05rem;font-weight:800;color:{c['color']};">{idx} - {c['name']}</div>
                    <span style="background:{c['bg_color']};color:{c['color']};border:1px solid {c['border_color']};
                    padding:0.18rem 0.65rem;border-radius:999px;font-size:0.75rem;font-weight:700;">
                        Urgency: {c['urgency']}
                    </span>
                </div>
                <div style="font-size:0.84rem;font-weight:600;color:#475569;margin:0.2rem 0 0.45rem 0;">{c['severity']}</div>
                <div style="font-size:0.88rem;color:#1E293B;line-height:1.48;"><strong>Typical Findings:</strong> {c['findings']}</div>
                <div style="font-size:0.88rem;color:#334155;line-height:1.48;margin-top:0.25rem;"><strong>Typical Follow-up:</strong> {c['recommendation']}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("---")
    s_col1, s_col2 = st.columns(2, gap="large")
    with s_col1:
        st.markdown("#### Live Model Specification")
        spec_df = pd.DataFrame(
            [
                ("Checkpoint File", model_meta["model_filename"]),
                ("Architecture", model_meta["architecture"]),
                ("Classification Head", model_meta["classifier_head"]),
                ("Output Classes", f"{model_meta['num_classes']} (Softmax)"),
                ("State Dict Keys", str(model_meta["state_dict_keys"])),
                ("Total Parameters", f"{model_meta['total_parameters']:,}"),
                ("File Size", f"{model_meta['file_size_mb']} MB"),
                ("Inference Device", model_meta["device"]),
                ("PyTorch Version", model_meta["torch_version"]),
            ],
            columns=["Property", "Value"],
        )
        st.dataframe(spec_df, width="stretch", hide_index=True)

    with s_col2:
        st.markdown("#### Preprocessing Pipeline")
        prep_df = pd.DataFrame(
            [
                ("1. Validation", "Decode & verify image integrity; handle EXIF orientation"),
                ("2. Color Conversion", "Convert grayscale / RGBA / palette / 16-bit to 8-bit RGB"),
                ("3. Resize", f"{IMAGE_SIZE[0]} × {IMAGE_SIZE[1]} pixels"),
                ("4. Tensor Conversion", "Scale pixel values to [0.0, 1.0], CHW layout"),
                ("5. Normalization Mean", str(IMAGENET_MEAN)),
                ("6. Normalization Std", str(IMAGENET_STD)),
                ("7. Inference Mode", "model.eval() with torch.no_grad()"),
                ("8. Output Activation", "torch.softmax(logits, dim=1)"),
            ],
            columns=["Step", "Configuration"],
        )
        st.dataframe(prep_df, width="stretch", hide_index=True)

    st.markdown(
        """
        <div class="disclaimer-box" style="margin-top:1rem;">
            <strong>Important Medical Disclaimer:</strong> RetinaScreen AI is an AI-assisted
            research and screening application designed to support awareness and academic
            evaluation. It has not been cleared as a clinical diagnostic device. Output
            probabilities indicate model confidence relative to its training data and do
            not guarantee clinical accuracy. Consult a licensed ophthalmologist for diagnosis,
            monitoring, and treatment.
        </div>
        """,
        unsafe_allow_html=True,
    )
