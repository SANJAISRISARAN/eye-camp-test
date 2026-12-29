-- RetinaScreen AI — 002 Row Level Security (RLS) Policies
-- Principle of least privilege: doctors access only their assigned/created records;
-- administrators have oversight across all clinical records and profiles.

-- Helper function (SECURITY DEFINER avoids recursive RLS lookup on public.profiles)
create or replace function public.is_admin(check_user_id uuid default auth.uid())
returns boolean
language sql
stable
security definer
set search_path = public
as $$
    select exists (
        select 1
        from public.profiles p
        where p.id = check_user_id
          and p.role = 'admin'
          and p.is_active = true
    );
$$;

-- Enable RLS on all clinical & identity tables
alter table public.profiles enable row level security;
alter table public.patients enable row level security;
alter table public.retinal_images enable row level security;
alter table public.predictions enable row level security;
alter table public.clinical_reviews enable row level security;
alter table public.screening_reports enable row level security;

-- ---------------------------------------------------------------------------
-- profiles
-- ---------------------------------------------------------------------------
drop policy if exists "profiles_select_own_or_admin" on public.profiles;
create policy "profiles_select_own_or_admin"
on public.profiles for select
using (id = auth.uid() or public.is_admin());

drop policy if exists "profiles_update_own_safe_fields" on public.profiles;
create policy "profiles_update_own_safe_fields"
on public.profiles for update
using (id = auth.uid())
with check (
    id = auth.uid()
    and role = (select role from public.profiles where id = auth.uid())
    and is_active = (select is_active from public.profiles where id = auth.uid())
);

drop policy if exists "profiles_admin_update_all" on public.profiles;
create policy "profiles_admin_update_all"
on public.profiles for update
using (public.is_admin())
with check (public.is_admin());

-- ---------------------------------------------------------------------------
-- patients
-- ---------------------------------------------------------------------------
drop policy if exists "patients_select_assigned_or_admin" on public.patients;
create policy "patients_select_assigned_or_admin"
on public.patients for select
using (assigned_doctor_id = auth.uid() or public.is_admin());

drop policy if exists "patients_insert_doctor_or_admin" on public.patients;
create policy "patients_insert_doctor_or_admin"
on public.patients for insert
with check (assigned_doctor_id = auth.uid() or public.is_admin());

drop policy if exists "patients_update_assigned_or_admin" on public.patients;
create policy "patients_update_assigned_or_admin"
on public.patients for update
using (assigned_doctor_id = auth.uid() or public.is_admin())
with check (assigned_doctor_id = auth.uid() or public.is_admin());

drop policy if exists "patients_delete_assigned_or_admin" on public.patients;
create policy "patients_delete_assigned_or_admin"
on public.patients for delete
using (assigned_doctor_id = auth.uid() or public.is_admin());

-- ---------------------------------------------------------------------------
-- retinal_images
-- ---------------------------------------------------------------------------
drop policy if exists "images_select_owner_or_admin" on public.retinal_images;
create policy "images_select_owner_or_admin"
on public.retinal_images for select
using (
    uploaded_by = auth.uid()
    or public.is_admin()
    or exists (
        select 1 from public.patients pt
        where pt.id = retinal_images.patient_id
          and pt.assigned_doctor_id = auth.uid()
    )
);

drop policy if exists "images_insert_owner_or_admin" on public.retinal_images;
create policy "images_insert_owner_or_admin"
on public.retinal_images for insert
with check (uploaded_by = auth.uid() or public.is_admin());

drop policy if exists "images_update_owner_or_admin" on public.retinal_images;
create policy "images_update_owner_or_admin"
on public.retinal_images for update
using (uploaded_by = auth.uid() or public.is_admin());

-- ---------------------------------------------------------------------------
-- predictions
-- ---------------------------------------------------------------------------
drop policy if exists "predictions_select_owner_or_admin" on public.predictions;
create policy "predictions_select_owner_or_admin"
on public.predictions for select
using (
    requested_by = auth.uid()
    or public.is_admin()
    or exists (
        select 1 from public.patients pt
        where pt.id = predictions.patient_id
          and pt.assigned_doctor_id = auth.uid()
    )
);

drop policy if exists "predictions_insert_owner_or_admin" on public.predictions;
create policy "predictions_insert_owner_or_admin"
on public.predictions for insert
with check (requested_by = auth.uid() or public.is_admin());

-- ---------------------------------------------------------------------------
-- clinical_reviews
-- ---------------------------------------------------------------------------
drop policy if exists "reviews_select_authorized" on public.clinical_reviews;
create policy "reviews_select_authorized"
on public.clinical_reviews for select
using (
    reviewer_id = auth.uid()
    or public.is_admin()
    or exists (
        select 1 from public.predictions pr
        join public.patients pt on pt.id = pr.patient_id
        where pr.id = clinical_reviews.prediction_id
          and pt.assigned_doctor_id = auth.uid()
    )
);

drop policy if exists "reviews_insert_reviewer_or_admin" on public.clinical_reviews;
create policy "reviews_insert_reviewer_or_admin"
on public.clinical_reviews for insert
with check (reviewer_id = auth.uid() or public.is_admin());

drop policy if exists "reviews_update_reviewer_or_admin" on public.clinical_reviews;
create policy "reviews_update_reviewer_or_admin"
on public.clinical_reviews for update
using (reviewer_id = auth.uid() or public.is_admin());

-- ---------------------------------------------------------------------------
-- screening_reports
-- ---------------------------------------------------------------------------
drop policy if exists "reports_select_owner_or_admin" on public.screening_reports;
create policy "reports_select_owner_or_admin"
on public.screening_reports for select
using (
    generated_by = auth.uid()
    or public.is_admin()
    or exists (
        select 1 from public.patients pt
        where pt.id = screening_reports.patient_id
          and pt.assigned_doctor_id = auth.uid()
    )
);

drop policy if exists "reports_insert_owner_or_admin" on public.screening_reports;
create policy "reports_insert_owner_or_admin"
on public.screening_reports for insert
with check (generated_by = auth.uid() or public.is_admin());
