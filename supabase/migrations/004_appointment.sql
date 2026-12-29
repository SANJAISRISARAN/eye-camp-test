
-- RetinaScreen AI — 004 Appointment Management

-- 1. Appointments table
create table if not exists public.appointments (
    id uuid primary key default gen_random_uuid(),

    patient_id uuid not null
        references public.patients(id) on delete cascade,

    doctor_id uuid not null
        references public.profiles(id) on delete restrict,

    prediction_id uuid
        references public.predictions(id) on delete set null,

    appointment_date timestamptz not null,

    reason text not null,

    notes text,

    status text not null default 'scheduled'
        check (
            status in (
                'scheduled',
                'completed',
                'cancelled',
                'missed'
            )
        ),

    created_at timestamptz not null default timezone('utc', now()),

    updated_at timestamptz not null default timezone('utc', now())
);

-- 2. Indexes for faster queries
create index if not exists idx_appointments_patient
on public.appointments(patient_id);

create index if not exists idx_appointments_doctor
on public.appointments(doctor_id);

create index if not exists idx_appointments_date
on public.appointments(appointment_date);

create index if not exists idx_appointments_status
on public.appointments(status);

create index if not exists idx_appointments_prediction
on public.appointments(prediction_id);

-- 3. Updated timestamp trigger
drop trigger if exists trg_appointments_updated_at
on public.appointments;

create trigger trg_appointments_updated_at
before update on public.appointments
for each row
execute function public.set_updated_at();

-- 4. Enable Row Level Security
alter table public.appointments enable row level security;

-- 5. SELECT: Doctors see their appointments; admins see all
drop policy if exists "appointments_select_authorized"
on public.appointments;

create policy "appointments_select_authorized"
on public.appointments
for select
to authenticated
using (
    doctor_id = auth.uid()
    or public.is_admin()
);

-- 6. INSERT: Doctors schedule for their assigned patients
-- Admins can schedule for any active doctor and valid patient.
drop policy if exists "appointments_insert_authorized"
on public.appointments;

create policy "appointments_insert_authorized"
on public.appointments
for insert
to authenticated
with check (
    (
        doctor_id = auth.uid()
        and exists (
            select 1
            from public.profiles p
            where p.id = auth.uid()
              and p.role = 'doctor'
              and p.is_active = true
        )
        and exists (
            select 1
            from public.patients pt
            where pt.id = patient_id
              and pt.assigned_doctor_id = auth.uid()
        )
    )
    or
    (
        public.is_admin()
        and exists (
            select 1
            from public.profiles p
            where p.id = doctor_id
              and p.role = 'doctor'
              and p.is_active = true
        )
    )
);

-- 7. UPDATE: Doctors update their appointments; admins update all
drop policy if exists "appointments_update_authorized"
on public.appointments;

create policy "appointments_update_authorized"
on public.appointments
for update
to authenticated
using (
    doctor_id = auth.uid()
    or public.is_admin()
)
with check (
    (
        doctor_id = auth.uid()
        and exists (
            select 1
            from public.patients pt
            where pt.id = patient_id
              and pt.assigned_doctor_id = auth.uid()
        )
    )
    or public.is_admin()
);

-- 8. DELETE: Only the assigned doctor or admin
drop policy if exists "appointments_delete_authorized"
on public.appointments;

create policy "appointments_delete_authorized"
on public.appointments
for delete
to authenticated
using (
    doctor_id = auth.uid()
    or public.is_admin()
);

-- 9. Grant permissions to authenticated users
grant select, insert, update, delete
on public.appointments
to authenticated;
