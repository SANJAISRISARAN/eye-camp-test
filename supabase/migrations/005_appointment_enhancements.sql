-- RetinaScreen AI — 005 Appointment Enhancements (Additive & Non-Destructive)
-- Does NOT recreate public.appointments or remove existing records/policies.
-- Companion to 004_appointment.sql.

-- 1. Composite indexes for dashboard stats, calendar queries, and reminder lists
create index if not exists idx_appointments_doctor_date
on public.appointments (doctor_id, appointment_date);

create index if not exists idx_appointments_status_date
on public.appointments (status, appointment_date);

create index if not exists idx_appointments_patient_date
on public.appointments (patient_id, appointment_date desc);

-- 2. Non-blank reason validation (NOT VALID avoids failing on any legacy row)
do $$
begin
    if not exists (
        select 1
        from pg_constraint
        where conname = 'chk_appointments_reason_not_blank'
          and conrelid = 'public.appointments'::regclass
    ) then
        alter table public.appointments
        add constraint chk_appointments_reason_not_blank
        check (length(btrim(reason)) > 0) not valid;
    end if;
end $$;

-- 3. Defense-in-depth trigger: ensure optional prediction_id belongs to the same patient_id
create or replace function public.validate_appointment_prediction_patient()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
declare
    pred_patient_id uuid;
begin
    if new.prediction_id is null then
        return new;
    end if;

    select p.patient_id
    into pred_patient_id
    from public.predictions p
    where p.id = new.prediction_id;

    if pred_patient_id is null then
        raise exception 'Associated prediction (%) does not exist.', new.prediction_id
            using errcode = '23503';
    end if;

    if pred_patient_id <> new.patient_id then
        raise exception 'Associated prediction (%) does not belong to patient (%).',
            new.prediction_id, new.patient_id
            using errcode = '23514';
    end if;

    return new;
end;
$$;

drop trigger if exists trg_appointments_validate_prediction
on public.appointments;

create trigger trg_appointments_validate_prediction
before insert or update of prediction_id, patient_id
on public.appointments
for each row
execute function public.validate_appointment_prediction_patient();
