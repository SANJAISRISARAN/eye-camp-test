-- RetinaScreen AI — 007 Bilateral Screening (OD / OS) Migration
-- Additive & non-destructive. Keeps all existing tables and RLS policies intact.

-- 1. Screening sessions (groups Right Eye OD and Left Eye OS under one exam)
create table if not exists public.screening_sessions (
    id uuid primary key default gen_random_uuid(),
    patient_id uuid not null references public.patients (id) on delete cascade,
    doctor_id uuid not null references public.profiles (id) on delete restrict,
    screening_date timestamptz not null default timezone('utc', now()),
    overall_status text not null default 'not_started'
        check (overall_status in ('not_started', 'incomplete', 'completed', 'failed')),
    notes text,
    created_at timestamptz not null default timezone('utc', now()),
    updated_at timestamptz not null default timezone('utc', now())
);

create index if not exists idx_screening_sessions_patient on public.screening_sessions (patient_id);
create index if not exists idx_screening_sessions_doctor on public.screening_sessions (doctor_id);
create index if not exists idx_screening_sessions_date on public.screening_sessions (screening_date desc);

drop trigger if exists trg_screening_sessions_updated_at on public.screening_sessions;
create trigger trg_screening_sessions_updated_at
before update on public.screening_sessions
for each row execute function public.set_updated_at();

-- 2. Eye-specific screening records (one OD + one OS per session max)
create table if not exists public.eye_screenings (
    id uuid primary key default gen_random_uuid(),
    screening_id uuid not null references public.screening_sessions (id) on delete cascade,
    eye_side text not null check (eye_side in ('OD', 'OS')),
    retinal_image_id uuid references public.retinal_images (id) on delete set null,
    prediction_id uuid references public.predictions (id) on delete set null,
    image_path text,
    predicted_grade text,
    predicted_class smallint check (predicted_class is null or predicted_class between 0 and 4),
    confidence numeric(7, 6) check (confidence is null or (confidence >= 0 and confidence <= 1)),
    probabilities jsonb,
    image_quality_status text,
    model_version text,
    screening_status text not null default 'NOT_SCREENED'
        check (screening_status in ('NOT_SCREENED', 'IMAGE_UPLOADED', 'PROCESSING', 'COMPLETED', 'FAILED')),
    error_message text,
    created_at timestamptz not null default timezone('utc', now()),
    updated_at timestamptz not null default timezone('utc', now()),
    constraint uq_eye_screenings_session_side unique (screening_id, eye_side)
);

create index if not exists idx_eye_screenings_session on public.eye_screenings (screening_id);
create index if not exists idx_eye_screenings_prediction on public.eye_screenings (prediction_id);
create index if not exists idx_eye_screenings_status on public.eye_screenings (screening_status);

drop trigger if exists trg_eye_screenings_updated_at on public.eye_screenings;
create trigger trg_eye_screenings_updated_at
before update on public.eye_screenings
for each row execute function public.set_updated_at();

-- 3. Row Level Security
alter table public.screening_sessions enable row level security;
alter table public.eye_screenings enable row level security;

drop policy if exists "screening_sessions_select_authorized" on public.screening_sessions;
create policy "screening_sessions_select_authorized"
on public.screening_sessions for select
to authenticated
using (doctor_id = auth.uid() or public.is_admin());

drop policy if exists "screening_sessions_insert_authorized" on public.screening_sessions;
create policy "screening_sessions_insert_authorized"
on public.screening_sessions for insert
to authenticated
with check (
    (
        doctor_id = auth.uid()
        and exists (
            select 1 from public.patients pt
            where pt.id = patient_id
              and pt.assigned_doctor_id = auth.uid()
        )
    )
    or public.is_admin()
);

drop policy if exists "screening_sessions_update_authorized" on public.screening_sessions;
create policy "screening_sessions_update_authorized"
on public.screening_sessions for update
to authenticated
using (doctor_id = auth.uid() or public.is_admin())
with check (doctor_id = auth.uid() or public.is_admin());

drop policy if exists "eye_screenings_select_authorized" on public.eye_screenings;
create policy "eye_screenings_select_authorized"
on public.eye_screenings for select
to authenticated
using (
    public.is_admin()
    or exists (
        select 1 from public.screening_sessions ss
        where ss.id = eye_screenings.screening_id
          and ss.doctor_id = auth.uid()
    )
);

drop policy if exists "eye_screenings_insert_authorized" on public.eye_screenings;
create policy "eye_screenings_insert_authorized"
on public.eye_screenings for insert
to authenticated
with check (
    public.is_admin()
    or exists (
        select 1 from public.screening_sessions ss
        where ss.id = eye_screenings.screening_id
          and ss.doctor_id = auth.uid()
    )
);

drop policy if exists "eye_screenings_update_authorized" on public.eye_screenings;
create policy "eye_screenings_update_authorized"
on public.eye_screenings for update
to authenticated
using (
    public.is_admin()
    or exists (
        select 1 from public.screening_sessions ss
        where ss.id = eye_screenings.screening_id
          and ss.doctor_id = auth.uid()
    )
);

grant select, insert, update, delete on public.screening_sessions to authenticated;
grant select, insert, update, delete on public.eye_screenings to authenticated;
