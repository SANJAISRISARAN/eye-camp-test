# RetinaScreen AI — Database Schema (`supabase/migrations/`)

## Tables

| Table | Purpose | Key Relationships |
| :--- | :--- | :--- |
| `profiles` | Extends `auth.users` with `role` (`doctor` \| `admin`), specialization, license number, clinic | `id -> auth.users.id` |
| `patients` | Registered patient demographics and diabetes history | `assigned_doctor_id -> profiles.id` |
| `retinal_images` | Fundus image metadata, OpenCV/NumPy quality metrics, and private storage path | `patient_id -> patients.id`, `uploaded_by -> profiles.id` |
| `predictions` | AI ResNet50 screening grade (`0–4`), confidence, softmax JSONB probabilities, model version | `retinal_image_id -> retinal_images.id`, `patient_id -> patients.id` |
| `clinical_reviews` | Ophthalmologist confirmation/override, clinical notes, follow-up, referral flag | `prediction_id -> predictions.id` (1:1 unique), `reviewer_id -> profiles.id` |
| `screening_reports` | Metadata and private storage path for ReportLab-generated PDF screening reports | `prediction_id -> predictions.id`, `patient_id -> patients.id` |

## Storage Buckets (Private)

- `retinal-images` (`public = false`, 10 MB limit, image MIME types only)
- `screening-reports` (`public = false`, 15 MB limit, `application/pdf` only)

## Row Level Security Summary

- RLS is enabled on all 6 tables.
- Doctors can only read/write their assigned patients and related images, predictions, reviews, and reports.
- Admins (`public.is_admin()`) can oversee all profiles, patients, screenings, reviews, and reports.
- Users cannot self-escalate `role` or `is_active` on `profiles`.
