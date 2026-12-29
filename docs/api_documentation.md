# RetinaScreen AI — API Documentation

Base URL: `http://localhost:8000/api/v1`  
Interactive OpenAPI docs: `http://localhost:8000/docs`

## Authentication

Protected endpoints require a valid Supabase Auth access token:

```http
Authorization: Bearer <supabase_access_token>
```

## Endpoints

### Health & Metadata (Public)
| Method | Path | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Service status, live ResNet50 checkpoint load state, and Supabase config flag |
| `GET` | `/predictions/model-status` | Runtime status of the ResNet50 inference engine |
| `GET` | `/predictions/classes` | Canonical 5-class DR definitions (`0–4`) |
| `GET` | `/predictions/evaluation` | Saved benchmark metrics from `backend/ml/evaluation/` |

### Auth & Administrator
| Method | Path | Role | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/auth/me` | Doctor / Admin | Current user profile |
| `PATCH` | `/auth/me` | Doctor / Admin | Update own clinician metadata |
| `GET` | `/auth/admin/users` | Admin | List user accounts |
| `PATCH` | `/auth/admin/users/{user_id}/role` | Admin | Update user role or active status |
| `GET` | `/auth/admin/stats` | Admin | Platform-wide screening statistics |
| `GET` | `/auth/admin/activity` | Admin | Recent screening activity stream |

### Patients
| Method | Path | Role | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/patients` | Doctor / Admin | Paginated patient search |
| `POST` | `/patients` | Doctor / Admin | Register patient |
| `GET` | `/patients/{patient_id}` | Doctor / Admin | Fetch patient record |
| `PATCH` | `/patients/{patient_id}` | Doctor / Admin | Update patient record |
| `DELETE` | `/patients/{patient_id}` | Doctor / Admin | Delete patient record |

### Screening (PyTorch ResNet50)
| Method | Path | Role | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/screening/preview-predict` | Doctor / Admin | Multipart upload (`file`) → real ResNet50 inference without persisting |
| `POST` | `/screening/analyze` | Doctor / Admin | Multipart upload (`file`, `patient_id`, `eye_side`, `notes`) → store image privately, infer, save prediction |

### Predictions & Clinical Reviews
| Method | Path | Role | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/predictions` | Doctor / Admin | Paginated screening history (`patient_id`, `predicted_class` filters) |
| `GET` | `/predictions/{prediction_id}` | Doctor / Admin | Single prediction with signed image URL and clinician review |
| `POST` | `/predictions/{prediction_id}/review` | Doctor / Admin | Create or update ophthalmologist review |

### Reports (ReportLab PDF)
| Method | Path | Role | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/reports` | Doctor / Admin | List generated PDF reports with signed download URLs |
| `POST` | `/reports/generate` | Doctor / Admin | Generate PDF, store privately in Supabase Storage, persist metadata |
| `GET` | `/reports/{report_id}` | Doctor / Admin | Fetch report metadata & signed URL |
| `GET` | `/reports/prediction/{prediction_id}/download-pdf` | Doctor / Admin | Stream PDF directly for immediate download |
