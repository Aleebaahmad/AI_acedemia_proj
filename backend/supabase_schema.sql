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
