-- Academia IQ — Supabase PostgreSQL Schema & Row Level Security (RLS)
-- Run this script in your Supabase Project SQL Editor when using Supabase Postgres.

create table if not exists public.users (
  id varchar(36) primary key,
  email varchar(255) unique not null,
  full_name varchar(150) not null,
  institution varchar(200),
  role varchar(50) not null default 'researcher',
  password_hash varchar(255),
  auth_provider varchar(30) not null default 'supabase',
  created_at timestamptz not null default now()
);

create table if not exists public.projects (
  id serial primary key,
  user_id varchar(36) not null references public.users(id) on delete cascade,
  title varchar(255) not null,
  domain varchar(120) not null,
  abstract text not null,
  problem_statement text not null,
  methodology text,
  keywords text,
  status varchar(40) not null default 'draft',
  novelty_score double precision,
  duplication_score double precision,
  clarity_score double precision,
  analysis_summary text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.paper_analyses (
  id serial primary key,
  user_id varchar(36) not null references public.users(id) on delete cascade,
  project_id integer references public.projects(id) on delete set null,
  filename varchar(255) not null,
  file_type varchar(20) not null,
  word_count integer not null default 0,
  page_count integer not null default 1,
  detected_sections text not null default '[]',
  top_keywords text not null default '[]',
  duplication_score double precision not null default 0,
  matched_projects text not null default '[]',
  summary_notes text not null default '{}',
  created_at timestamptz not null default now()
);

create table if not exists public.feedback (
  id serial primary key,
  user_id varchar(36) not null references public.users(id) on delete cascade,
  project_id integer references public.projects(id) on delete set null,
  category varchar(50) not null default 'general',
  rating integer not null check (rating between 1 and 5),
  comment text not null,
  created_at timestamptz not null default now()
);

create table if not exists public.reports (
  id serial primary key,
  user_id varchar(36) not null references public.users(id) on delete cascade,
  project_id integer not null references public.projects(id) on delete cascade,
  title varchar(255) not null,
  report_markdown text not null,
  report_data text not null default '{}',
  created_at timestamptz not null default now()
);

-- Enable Row Level Security
alter table public.users enable row level security;
alter table public.projects enable row level security;
alter table public.paper_analyses enable row level security;
alter table public.feedback enable row level security;
alter table public.reports enable row level security;

-- Users can manage only their own profile
create policy "users_select_own" on public.users
  for select using (auth.uid()::text = id);
create policy "users_update_own" on public.users
  for update using (auth.uid()::text = id);

-- Projects ownership policies
create policy "projects_crud_own" on public.projects
  for all using (auth.uid()::text = user_id) with check (auth.uid()::text = user_id);

-- Paper analyses ownership policies
create policy "papers_crud_own" on public.paper_analyses
  for all using (auth.uid()::text = user_id) with check (auth.uid()::text = user_id);

-- Feedback ownership policies
create policy "feedback_crud_own" on public.feedback
  for all using (auth.uid()::text = user_id) with check (auth.uid()::text = user_id);

-- Reports ownership policies
create policy "reports_crud_own" on public.reports
  for all using (auth.uid()::text = user_id) with check (auth.uid()::text = user_id);

-- Student Invoice module tables
create table if not exists public.instructors (
  id serial primary key,
  name varchar(150) not null,
  email varchar(255) unique not null,
  role varchar(30) not null default 'teacher',
  department varchar(150),
  created_at timestamptz not null default now()
);

create table if not exists public.applications (
  id serial primary key,
  student_id varchar(36) not null references public.users(id) on delete cascade,
  file_name varchar(255) not null,
  file_path varchar(500) not null,
  extracted_text text not null default '',
  recipient_name varchar(150) not null,
  recipient_id integer references public.instructors(id) on delete set null,
  teacher_id integer references public.instructors(id) on delete set null,
  note text,
  status varchar(40) not null default 'Pending with HOD',
  rejection_note text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.application_tokens (
  id serial primary key,
  application_id integer not null references public.applications(id) on delete cascade,
  step varchar(20) not null,
  token varchar(128) unique not null,
  used boolean not null default false,
  expires_at timestamptz not null,
  created_at timestamptz not null default now()
);

alter table public.instructors enable row level security;
alter table public.applications enable row level security;
alter table public.application_tokens enable row level security;

-- Students can see and create only their own applications
create policy "applications_select_own" on public.applications
  for select using (auth.uid()::text = student_id);
create policy "applications_insert_own" on public.applications
  for insert with check (auth.uid()::text = student_id);

-- Signed-in users can read the instructor directory
create policy "instructors_read_authenticated" on public.instructors
  for select using (auth.role() = 'authenticated');
