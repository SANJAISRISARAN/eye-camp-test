# RetinaScreen AI — Supabase Setup (`supabase/`)

This directory contains the SQL migrations for PostgreSQL, Row Level Security (RLS), and private Storage buckets.

## Migrations

Run these files **in order** in the Supabase SQL Editor (or via the Supabase CLI `supabase db push`):

1. [`migrations/001_initial_schema.sql`](migrations/001_initial_schema.sql) — creates `profiles`, `patients`, `retinal_images`, `predictions`, `clinical_reviews`, `screening_reports`, indexes, `updated_at` triggers, and the `on_auth_user_created` signup trigger.
2. [`migrations/002_rls_policies.sql`](migrations/002_rls_policies.sql) — enables RLS on all tables and configures least-privilege `doctor` and `admin` policies using a `SECURITY DEFINER` `public.is_admin()` helper.
3. [`migrations/003_storage_buckets.sql`](migrations/003_storage_buckets.sql) — creates private (`public = false`) `retinal-images` and `screening-reports` Storage buckets with access policies.

## Security Notes

- Every new user created via Supabase Auth defaults to `role = 'doctor'`.
- Users **cannot** promote themselves to `admin` via client metadata or RLS-protected updates.
- Never place `SUPABASE_SERVICE_ROLE_KEY` or `SUPABASE_JWT_SECRET` in `frontend/.env`.
- Promote your first real administrator using the SQL comment in [`seed.sql`](seed.sql).
