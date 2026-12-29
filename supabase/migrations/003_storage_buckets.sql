-- RetinaScreen AI — 003 Private Storage Buckets & Policies
-- Both buckets are PRIVATE (`public = false`).
-- Clients access files strictly through short-lived signed URLs issued by FastAPI.

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values (
    'retinal-images',
    'retinal-images',
    false,
    10485760, -- 10 MB
    array['image/jpeg', 'image/png', 'image/bmp', 'image/tiff', 'image/webp']
)
on conflict (id) do update
set public = false,
    file_size_limit = excluded.file_size_limit,
    allowed_mime_types = excluded.allowed_mime_types;

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values (
    'screening-reports',
    'screening-reports',
    false,
    15728640, -- 15 MB
    array['application/pdf']
)
on conflict (id) do update
set public = false,
    file_size_limit = excluded.file_size_limit,
    allowed_mime_types = excluded.allowed_mime_types;

-- Restrict direct authenticated access to assigned doctors / admins only
drop policy if exists "retinal_images_select_policy" on storage.objects;
create policy "retinal_images_select_policy"
on storage.objects for select
using (
    bucket_id = 'retinal-images'
    and (
        public.is_admin()
        or exists (
            select 1
            from public.retinal_images ri
            join public.patients pt on pt.id = ri.patient_id
            where ri.storage_path = storage.objects.name
              and pt.assigned_doctor_id = auth.uid()
        )
    )
);

drop policy if exists "screening_reports_select_policy" on storage.objects;
create policy "screening_reports_select_policy"
on storage.objects for select
using (
    bucket_id = 'screening-reports'
    and (
        public.is_admin()
        or exists (
            select 1
            from public.screening_reports sr
            join public.patients pt on pt.id = sr.patient_id
            where sr.storage_path = storage.objects.name
              and pt.assigned_doctor_id = auth.uid()
        )
    )
);
