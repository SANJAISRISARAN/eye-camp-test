-- RetinaScreen AI — 006 Quality Status Enhancement (Additive & Non-Destructive)
-- Extends retinal_images.quality_status CHECK constraint to support 3-tier clinical
-- quality grading ('acceptable', 'warning', 'unsuitable') while preserving legacy
-- values ('good', 'review_recommended') so existing records remain valid.

do $$
declare
    existing_constraint text;
begin
    select c.conname
    into existing_constraint
    from pg_constraint c
    join pg_attribute a
      on a.attrelid = c.conrelid and a.attnum = any(c.conkey)
    where c.conrelid = 'public.retinal_images'::regclass
      and c.contype = 'c'
      and a.attname = 'quality_status'
    limit 1;

    if existing_constraint is not null then
        execute format('alter table public.retinal_images drop constraint %I', existing_constraint);
    end if;

    alter table public.retinal_images
    add constraint chk_retinal_images_quality_status
    check (
        quality_status in (
            'good',
            'review_recommended',
            'acceptable',
            'warning',
            'unsuitable'
        )
    );
end $$;
