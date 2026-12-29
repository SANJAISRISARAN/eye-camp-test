-- RetinaScreen AI — 008 Report Email Audit Logs (Additive & Non-Destructive)
-- Preserves the exact recipient email and doctor Reply-To used at send time for audit purposes.

create table if not exists public.report_email_logs (
    id uuid primary key default gen_random_uuid(),
    patient_id uuid not null references public.patients (id) on delete cascade,
    doctor_id uuid not null references public.profiles (id) on delete restrict,
    report_id uuid references public.screening_reports (id) on delete set null,
    prediction_id uuid not null references public.predictions (id) on delete cascade,
    recipient_email text not null,
    doctor_email text not null,
    sender_email text not null,
    delivery_status text not null check (delivery_status in ('sent', 'failed')),
    provider_message_id text,
    error_message text,
    sent_at timestamptz not null default timezone('utc', now()),
    created_at timestamptz not null default timezone('utc', now())
);

create index if not exists idx_report_email_logs_prediction on public.report_email_logs (prediction_id);
create index if not exists idx_report_email_logs_patient on public.report_email_logs (patient_id);
create index if not exists idx_report_email_logs_doctor on public.report_email_logs (doctor_id);
create index if not exists idx_report_email_logs_report on public.report_email_logs (report_id);
create index if not exists idx_report_email_logs_sent_at on public.report_email_logs (sent_at desc);

alter table public.report_email_logs enable row level security;

drop policy if exists "report_email_logs_select_authorized" on public.report_email_logs;
create policy "report_email_logs_select_authorized"
on public.report_email_logs for select
to authenticated
using (
    doctor_id = auth.uid()
    or public.is_admin()
    or exists (
        select 1 from public.patients pt
        where pt.id = report_email_logs.patient_id
          and pt.assigned_doctor_id = auth.uid()
    )
);

drop policy if exists "report_email_logs_insert_authorized" on public.report_email_logs;
create policy "report_email_logs_insert_authorized"
on public.report_email_logs for insert
to authenticated
with check (doctor_id = auth.uid() or public.is_admin());

grant select, insert on public.report_email_logs to authenticated;
