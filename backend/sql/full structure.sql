-- Enable required extensions
create extension if not exists "uuid-ossp";

-- 1) Auth-backed users mapping table
-- Supabase Auth stores auth.users; we mirror essential info + role here.
create table if not exists public.users (
  id uuid primary key default uuid_generate_v4(),
  auth_user_id uuid unique not null, -- references auth.users.id
  name text not null,
  email text unique not null,
  role text not null check (role in ('student', 'parent', 'admin')),
  password_hash text, -- optional: avoid storing plaintext; Supabase Auth remains source of truth
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

-- Keep email in sync on update
create index if not exists users_email_idx on public.users (email);

-- 2) Classes
create table if not exists public.classes (
  id uuid primary key default uuid_generate_v4(),
  class_name text not null,
  section text not null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (class_name, section)
);

-- 3) Parents
create table if not exists public.parents (
  id uuid primary key default uuid_generate_v4(),
  name text not null,
  user_id uuid not null references public.users (id) on delete cascade,
  contact_info jsonb,
  phone_number text, -- parent phone number
  password_hash text, -- optional per request; prefer not to duplicate auth secrets
  linked_student_ids uuid[], -- array of student UUIDs linked to this parent
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists parents_user_id_idx on public.parents (user_id);
create index if not exists parents_linked_student_ids_idx on public.parents using gin (linked_student_ids);

-- 4) Students
create table if not exists public.students (
  id uuid primary key default uuid_generate_v4(),
  name text not null,
  class_id uuid references public.classes (id) on delete set null,
  parent_id uuid not null references public.parents (id) on delete cascade,
  linked_parent_id uuid, -- direct UUID reference to parent for bidirectional linking
  dob date,
  admission_no text unique not null,
  password_hash text, -- optional per request; students authenticate via Auth; avoid plaintext
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists students_class_id_idx on public.students (class_id);
create index if not exists students_parent_id_idx on public.students (parent_id);
create index if not exists students_linked_parent_id_idx on public.students (linked_parent_id);
create index if not exists students_admission_no_idx on public.students (admission_no);

-- 5) Row Level Security (RLS)
alter table public.users enable row level security;
alter table public.parents enable row level security;
alter table public.students enable row level security;
alter table public.classes enable row level security;

-- 6) RLS Policies

-- USERS: Allow each authenticated user to see/update their own profile row; admins can read all.
drop policy if exists "Users: read own or admin read all" on public.users;
create policy "Users: read own or admin read all"
on public.users
for select
to authenticated
using (
  auth.uid() = auth_user_id
  or exists (
    select 1 from public.users u2
    where u2.auth_user_id = auth.uid() and u2.role = 'admin'
  )
);

drop policy if exists "Users: update own" on public.users;
create policy "Users: update own"
on public.users
for update
to authenticated
using (auth.uid() = auth_user_id);

-- Only admins can insert/delete users via service role; typically done via server-side or edge function.
drop policy if exists "Users: admin insert/delete" on public.users;
create policy "Users: admin insert/delete"
on public.users
for all
to authenticated
using (
  exists (
    select 1 from public.users u2
    where u2.auth_user_id = auth.uid() and u2.role = 'admin'
  )
) with check (
  exists (
    select 1 from public.users u2
    where u2.auth_user_id = auth.uid() and u2.role = 'admin'
  )
);

-- CLASSES: Anyone authenticated can read; only admin can write
drop policy if exists "Classes: read all" on public.classes;
create policy "Classes: read all"
on public.classes
for select
to authenticated
using (true);

drop policy if exists "Classes: admin write" on public.classes;
create policy "Classes: admin write"
on public.classes
for all
to authenticated
using (
  exists (select 1 from public.users u where u.auth_user_id = auth.uid() and u.role = 'admin')
) with check (
  exists (select 1 from public.users u where u.auth_user_id = auth.uid() and u.role = 'admin')
);

-- PARENTS: Parent can read/update their own row; admin can read/write all
drop policy if exists "Parents: read own or admin read all" on public.parents;
create policy "Parents: read own or admin read all"
on public.parents
for select
to authenticated
using (
  exists (
    select 1 from public.users u where u.id = parents.user_id and (
      u.auth_user_id = auth.uid() or u.role = 'admin'
    )
  )
);

drop policy if exists "Parents: update own" on public.parents;
create policy "Parents: update own"
on public.parents
for update
to authenticated
using (
  exists (
    select 1 from public.users u where u.id = parents.user_id and u.auth_user_id = auth.uid()
    )
  );

drop policy if exists "Parents: admin write" on public.parents;
create policy "Parents: admin write"
on public.parents
for all
to authenticated
using (
  exists (select 1 from public.users u where u.auth_user_id = auth.uid() and u.role = 'admin')
) with check (
  exists (select 1 from public.users u where u.auth_user_id = auth.uid() and u.role = 'admin')
);

-- STUDENTS:
-- Parent can read their own children; admin can read all; student could read self via future mapping
drop policy if exists "Students: read by parent or admin" on public.students;
create policy "Students: read by parent or admin"
on public.students
for select
to authenticated
using (
  exists (
    select 1 from public.parents p
    join public.users u on u.id = p.user_id
    where p.id = students.parent_id
      and (u.auth_user_id = auth.uid() or u.role = 'admin')
  )
);

-- Admin can insert/update/delete
drop policy if exists "Students: admin write" on public.students;
create policy "Students: admin write"
on public.students
for all
to authenticated
using (
  exists (select 1 from public.users u where u.auth_user_id = auth.uid() and u.role = 'admin')
) with check (
  exists (select 1 from public.users u where u.auth_user_id = auth.uid() and u.role = 'admin')
);

-- 7) Triggers to maintain updated_at
create or replace function public.set_updated_at()
returns trigger as $$
begin
  new.updated_at = now();
  return new;
end;
$$ language plpgsql;

drop trigger if exists set_users_updated_at on public.users;
create trigger set_users_updated_at before update on public.users
for each row execute function public.set_updated_at();

drop trigger if exists set_classes_updated_at on public.classes;
create trigger set_classes_updated_at before update on public.classes
for each row execute function public.set_updated_at();

drop trigger if exists set_parents_updated_at on public.parents;
create trigger set_parents_updated_at before update on public.parents
for each row execute function public.set_updated_at();

drop trigger if exists set_students_updated_at on public.students;
create trigger set_students_updated_at before update on public.students
for each row execute function public.set_updated_at();

-- 8) Function to maintain bidirectional linking between parents and students
create or replace function public.link_parent_student(p_parent_id uuid, p_student_id uuid)
returns void
language plpgsql
as $$
begin
  -- Update student with linked_parent_id
  update public.students 
  set linked_parent_id = p_parent_id
  where id = p_student_id;
  
  -- Add student to parent's linked_student_ids array
  update public.parents 
  set linked_student_ids = array_append(
    coalesce(linked_student_ids, '{}'), 
    p_student_id
  )
  where id = p_parent_id
  and not (linked_student_ids @> array[p_student_id]);
end;
$$;

-- Function to unlink parent and student
create or replace function public.unlink_parent_student(p_parent_id uuid, p_student_id uuid)
returns void
language plpgsql
as $$
begin
  -- Remove linked_parent_id from student
  update public.students 
  set linked_parent_id = null
  where id = p_student_id;
  
  -- Remove student from parent's linked_student_ids array
  update public.parents 
  set linked_student_ids = array_remove(
    coalesce(linked_student_ids, '{}'), 
    p_student_id
  )
  where id = p_parent_id;
end;
$$;

-- 9) Helper view for admin to see student with class and parent
create or replace view public.v_students_full as
select
  s.id as student_id,
  s.name as student_name,
  s.dob,
  s.admission_no,
  s.linked_parent_id,
  c.class_name,
  c.section,
  p.id as parent_id,
  p.name as parent_name,
  p.contact_info,
  p.linked_student_ids
from public.students s
left join public.classes c on c.id = s.class_id
join public.parents p on p.id = s.parent_id;

-- 9) Recommended: function to create user profile row after Auth sign up (call from client)
create or replace function public.ensure_user_profile(p_auth_user_id uuid, p_name text, p_email text, p_role text)
returns public.users
language plpgsql
as $$
declare
  u public.users;
begin
  insert into public.users (auth_user_id, name, email, role)
  values (p_auth_user_id, p_name, p_email, p_role)
  on conflict (auth_user_id) do update
  set name = excluded.name, email = excluded.email, role = excluded.role
  returning * into u;
  return u;
end;
$$;