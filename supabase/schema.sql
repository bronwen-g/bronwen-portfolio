-- Run this in the Supabase SQL Editor before using the admin uploader.

create table if not exists public.papers (
  id uuid primary key default gen_random_uuid(),
  title text not null,
  authors text not null,
  abstract text not null,
  year smallint not null check (year between 1000 and 9999),
  venue text,
  citation_url text,
  created_at timestamptz not null default now()
);

create table if not exists public.paper_files (
  paper_id uuid primary key references public.papers(id) on delete cascade,
  private_pdf_path text not null unique,
  created_by uuid not null references auth.users(id),
  created_at timestamptz not null default now()
);

create table if not exists public.media (
  id uuid primary key default gen_random_uuid(),
  title text not null,
  description text,
  media_type text not null check (media_type in ('audio', 'video')),
  storage_path text not null unique,
  created_at timestamptz not null default now()
);

create index if not exists papers_year_idx on public.papers (year desc, created_at desc);
create index if not exists media_created_at_idx on public.media (created_at desc);

grant select on public.papers, public.media to anon, authenticated;
grant insert, delete on public.papers to authenticated;
grant insert, select on public.paper_files to authenticated;
grant insert on public.media to authenticated;

alter table public.papers enable row level security;
alter table public.paper_files enable row level security;
alter table public.media enable row level security;

create policy "Public can view paper metadata"
  on public.papers for select
  using (true);

create policy "Admins can add papers"
  on public.papers for insert
  with check (
    (auth.jwt() -> 'app_metadata' ->> 'role') = 'admin'
  );

create policy "Admins can remove papers"
  on public.papers for delete
  using (
    (auth.jwt() -> 'app_metadata' ->> 'role') = 'admin'
  );

create policy "Admins can view private paper records"
  on public.paper_files for select
  using (
    created_by = auth.uid()
    and (auth.jwt() -> 'app_metadata' ->> 'role') = 'admin'
  );

create policy "Admins can add private paper records"
  on public.paper_files for insert
  with check (
    created_by = auth.uid()
    and (auth.jwt() -> 'app_metadata' ->> 'role') = 'admin'
  );

create policy "Public can view media metadata"
  on public.media for select
  using (true);

create policy "Admins can add media"
  on public.media for insert
  with check (
    (auth.jwt() -> 'app_metadata' ->> 'role') = 'admin'
  );

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values
  ('private-papers', 'private-papers', false, 52428800, array['application/pdf']),
  ('public-media', 'public-media', true, 52428800, array[
    'video/mp4', 'video/webm', 'video/quicktime', 'video/ogg',
    'audio/mpeg', 'audio/mp4', 'audio/wav', 'audio/ogg', 'audio/webm', 'audio/aac'
  ])
on conflict (id) do update
set public = excluded.public,
    file_size_limit = excluded.file_size_limit,
    allowed_mime_types = excluded.allowed_mime_types;

create policy "Admins can upload private papers"
  on storage.objects for insert
  with check (
    bucket_id = 'private-papers'
    and (storage.foldername(name))[1] = auth.uid()::text
    and (auth.jwt() -> 'app_metadata' ->> 'role') = 'admin'
  );

create policy "Admins can view private papers"
  on storage.objects for select
  using (
    bucket_id = 'private-papers'
    and (storage.foldername(name))[1] = auth.uid()::text
    and (auth.jwt() -> 'app_metadata' ->> 'role') = 'admin'
  );

create policy "Admins can clean up private papers"
  on storage.objects for delete
  using (
    bucket_id = 'private-papers'
    and (storage.foldername(name))[1] = auth.uid()::text
    and (auth.jwt() -> 'app_metadata' ->> 'role') = 'admin'
  );

create policy "Admins can upload public media"
  on storage.objects for insert
  with check (
    bucket_id = 'public-media'
    and (storage.foldername(name))[1] = auth.uid()::text
    and (auth.jwt() -> 'app_metadata' ->> 'role') = 'admin'
  );

create policy "Admins can clean up public media"
  on storage.objects for delete
  using (
    bucket_id = 'public-media'
    and (storage.foldername(name))[1] = auth.uid()::text
    and (auth.jwt() -> 'app_metadata' ->> 'role') = 'admin'
  );
