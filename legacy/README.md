# RetinaScreen AI — Diabetic Retinopathy Detection System

A professional, clinical-grade web application for **5-class Diabetic Retinopathy (DR) screening** powered by your existing trained **ResNet50** PyTorch checkpoint (`original_resnet50_final.pth`).

> **Medical Disclaimer:** This application is an AI-assisted screening and decision-support tool intended for educational and research purposes. It is **not** a substitute for a professional clinical eye examination or medical diagnosis. Always consult a qualified ophthalmologist or retina specialist.

---

## Key Features

- **Exact Trained Model Integration** — Uses your actual `models/original_resnet50_final.pth` checkpoint without retraining or altering the architecture (`ResNet50` + `Dropout(p=0.5)` + `Linear(2048, 5)`).
- **Safe Checkpoint Verification** — Loads with `torch.load(..., map_location=device, weights_only=True)`, verifies state dict compatibility, and runs inference with `torch.no_grad()` and softmax probabilities.
- **Single Image Screening** — Upload a retinal fundus image (`JPG`, `PNG`, `BMP`, `TIFF`, `WebP`) with automatic RGB conversion, graceful handling of invalid/corrupted uploads, lightweight image-quality checks, and optional `224×224` input preview.
- **Interactive Probability Breakdown** — Visualizes all five class probabilities using an interactive **Plotly** chart and a structured **Pandas** table, with urgency cues and clear screening guidance.
- **Batch Screening** — Upload and evaluate multiple retinal fundus images at once with summary KPIs, severity distribution chart, per-image filterable results, and exportable reports.
- **Model Performance Dashboard** — Surfaces validated benchmark metrics from your saved test evaluation artifacts (confusion matrix, per-class precision/recall/F1, ROC curves, and experiment comparisons).
- **Report Export** — Download predictions as `CSV`, `JSON`, or printable `TXT`, or save them directly to `outputs/reports/`.

---

## Five Classification Categories

| Class ID | Category | Severity Level |
| :---: | :--- | :--- |
| `0` | **No DR** | No Apparent Retinopathy |
| `1` | **Mild Diabetic Retinopathy** | Mild Non-Proliferative (NPDR) |
| `2` | **Moderate Diabetic Retinopathy** | Moderate Non-Proliferative (NPDR) |
| `3` | **Severe Diabetic Retinopathy** | Severe Non-Proliferative (NPDR) |
| `4` | **Proliferative Diabetic Retinopathy** | Proliferative (PDR) |

---

## Project Structure

```text
Diabetic_Retinopathy_Project/
│
├── models/
│   └── original_resnet50_final.pth   # Your trained ResNet50 checkpoint
│
├── assets/
│   └── logo.png                      # Application logo
│
├── outputs/
│   ├── evaluation/                   # Saved test metrics & evaluation plots
│   └── reports/                      # Exported screening reports (CSV / JSON)
│
├── app.py                            # Streamlit web application
├── model.py                          # Model architecture, preprocessing & inference
├── requirements.txt                  # Python dependencies
├── README.md                         # Project documentation
└── .gitignore
```

---

## Model & Preprocessing Specification

```python
# Architecture
model = models.resnet50(weights=None)
model.fc = nn.Sequential(
    nn.Dropout(p=0.5),
    nn.Linear(2048, 5)
)

# Checkpoint Loading
checkpoint = torch.load(model_path, map_location=device, weights_only=True)
model.load_state_dict(checkpoint)
model.eval()

# Preprocessing
transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    )
])
```

---

## Setup & Running Locally

### 1. Create / Activate a Python Environment (Python 3.11 or 3.12)

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Verify the Model Checkpoint (Optional CLI Check)

```bash
python model.py
```

### 4. Launch the Web Application

```bash
streamlit run app.py
```

The app will open in your browser at `http://localhost:8501`.

---

## Verified Test Set Performance (550 Test Images)

| Metric | Value |
| :--- | :---: |
| Test Accuracy | `78.91%` |
| Macro Precision | `0.6250` |
| Macro Recall | `0.5890` |
| Macro F1-Score | `0.6030` |
| Macro ROC-AUC (OvR) | `0.9184` |
| Validation Accuracy | `77.82%` |
