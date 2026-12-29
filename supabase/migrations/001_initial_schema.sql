-- RetinaScreen AI — 001 Initial Relational Schema
-- Tables: profiles, patients, retinal_images, predictions, clinical_reviews, screening_reports

create extension if not exists pgcrypto;

-- ---------------------------------------------------------------------------
-- Utility trigger for updated_at timestamps
-- ---------------------------------------------------------------------------
create or replace function public.set_updated_at()
returns trigger
language plpgsql
as $$
begin
    new.updated_at = timezone('utc', now());
    return new;
end;
$$;

-- ---------------------------------------------------------------------------
-- 1. profiles (extends auth.users with role and clinician metadata)
-- ---------------------------------------------------------------------------
create table if not exists public.profiles (
    id uuid primary key references auth.users (id) on delete cascade,
    email text not null unique,
    full_name text not null default '',
    role text not null default 'doctor' check (role in ('doctor', 'admin')),
    specialization text,
    license_number text,
    clinic_name text,
    is_active boolean not null default true,
    created_at timestamptz not null default timezone('utc', now()),
    updated_at timestamptz not null default timezone('utc', now())
);

create trigger trg_profiles_updated_at
before update on public.profiles
for each row execute function public.set_updated_at();

-- Auto-create clinician profile on signup (always defaults to 'doctor' — never trusts user metadata for role)
create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
    insert into public.profiles (id, email, full_name, role)
    values (
        new.id,
        coalesce(new.email, ''),
        coalesce(new.raw_user_meta_data ->> 'full_name', ''),
        'doctor'
    )
    on conflict (id) do nothing;
    return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
after insert on auth.users
for each row execute function public.handle_new_user();

-- ---------------------------------------------------------------------------
-- 2. patients
-- ---------------------------------------------------------------------------
create table if not exists public.patients (
    id uuid primary key default gen_random_uuid(),
    medical_record_number text not null unique,
    full_name text not null,
    date_of_birth date,
    sex text not null default 'undisclosed' check (sex in ('female', 'male', 'other', 'undisclosed')),
    phone text,
    email text,
    diabetes_type text,
    diabetes_duration_years numeric(5, 2) check (diabetes_duration_years is null or diabetes_duration_years >= 0),
    notes text,
    assigned_doctor_id uuid references public.profiles (id) on delete set null,
    created_by uuid references public.profiles (id) on delete set null,
    created_at timestamptz not null default timezone('utc', now()),
    updated_at timestamptz not null default timezone('utc', now())
);

create index if not exists idx_patients_assigned_doctor on public.patients (assigned_doctor_id);
create index if not exists idx_patients_mrn on public.patients (medical_record_number);
create index if not exists idx_patients_full_name on public.patients (full_name);

create trigger trg_patients_updated_at
before update on public.patients
for each row execute function public.set_updated_at();

-- ---------------------------------------------------------------------------
-- 3. retinal_images (metadata for files stored in private Storage bucket)
-- ---------------------------------------------------------------------------
create table if not exists public.retinal_images (
    id uuid primary key default gen_random_uuid(),
    patient_id uuid not null references public.patients (id) on delete cascade,
    uploaded_by uuid not null references public.profiles (id) on delete restrict,
    eye_side text not null default 'unknown' check (eye_side in ('left', 'right', 'unknown')),
    storage_path text not null unique,
    original_filename text not null,
    mime_type text not null,
    file_size_bytes bigint not null check (file_size_bytes > 0),
    width integer check (width is null or width > 0),
    height integer check (height is null or height > 0),
    original_mode text,
    quality_metrics jsonb not null default '{}'::jsonb,
    quality_status text not null default 'good' check (quality_status in ('good', 'review_recommended')),
    screening_status text not null default 'uploaded' check (screening_status in ('uploaded', 'analyzed', 'reviewed', 'failed')),
    capture_notes text,
    created_at timestamptz not null default timezone('utc', now()),
    updated_at timestamptz not null default timezone('utc', now())
);

create index if not exists idx_retinal_images_patient on public.retinal_images (patient_id);
create index if not exists idx_retinal_images_uploaded_by on public.retinal_images (uploaded_by);
create index if not exists idx_retinal_images_status on public.retinal_images (screening_status);

create trigger trg_retinal_images_updated_at
before update on public.retinal_images
for each row execute function public.set_updated_at();

-- ---------------------------------------------------------------------------
-- 4. predictions (AI screening results — not final clinical diagnoses)
-- ---------------------------------------------------------------------------
create table if not exists public.predictions (
    id uuid primary key default gen_random_uuid(),
    retinal_image_id uuid not null references public.retinal_images (id) on delete cascade,
    patient_id uuid not null references public.patients (id) on delete cascade,
    requested_by uuid not null references public.profiles (id) on delete restrict,
    predicted_class smallint not null check (predicted_class between 0 and 4),
    predicted_label text not null,
    confidence numeric(7, 6) not null check (confidence >= 0 and confidence <= 1),
    probabilities jsonb not null,
    model_version text not null,
    inference_time_ms numeric(10, 2),
    referable_dr boolean not null default false,
    created_at timestamptz not null default timezone('utc', now())
);

create index if not exists idx_predictions_image on public.predictions (retinal_image_id);
create index if not exists idx_predictions_patient on public.predictions (patient_id);
create index if not exists idx_predictions_requested_by on public.predictions (requested_by);
create index if not exists idx_predictions_class on public.predictions (predicted_class);
create index if not exists idx_predictions_created_at on public.predictions (created_at desc);

-- ---------------------------------------------------------------------------
-- 5. clinical_reviews (ophthalmologist confirmation / override)
-- ---------------------------------------------------------------------------
create table if not exists public.clinical_reviews (
    id uuid primary key default gen_random_uuid(),
    prediction_id uuid not null unique references public.predictions (id) on delete cascade,
    reviewer_id uuid not null references public.profiles (id) on delete restrict,
    ai_predicted_class smallint not null check (ai_predicted_class between 0 and 4),
    final_grade smallint not null check (final_grade between 0 and 4),
    review_status text not null default 'confirmed' check (review_status in ('pending', 'confirmed', 'overridden', 'inconclusive')),
    clinical_notes text,
    follow_up_recommendation text,
    referral_required boolean not null default false,
    reviewed_at timestamptz not null default timezone('utc', now()),
    created_at timestamptz not null default timezone('utc', now()),
    updated_at timestamptz not null default timezone('utc', now())
);

create index if not exists idx_clinical_reviews_reviewer on public.clinical_reviews (reviewer_id);
create index if not exists idx_clinical_reviews_final_grade on public.clinical_reviews (final_grade);

create trigger trg_clinical_reviews_updated_at
before update on public.clinical_reviews
for each row execute function public.set_updated_at();

-- ---------------------------------------------------------------------------
-- 6. screening_reports (metadata for generated PDF reports in private Storage)
-- ---------------------------------------------------------------------------
create table if not exists public.screening_reports (
    id uuid primary key default gen_random_uuid(),
    prediction_id uuid not null references public.predictions (id) on delete cascade,
    patient_id uuid not null references public.patients (id) on delete cascade,
    generated_by uuid not null references public.profiles (id) on delete restrict,
    report_number text not null unique,
    storage_path text not null unique,
    include_probabilities boolean not null default true,
    additional_notes text,
    created_at timestamptz not null default timezone('utc', now())
);

create index if not exists idx_screening_reports_prediction on public.screening_reports (prediction_id);
create index if not exists idx_screening_reports_patient on public.screening_reports (patient_id);
create index if not exists idx_screening_reports_generated_by on public.screening_reports (generated_by);
