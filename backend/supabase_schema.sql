-- AcademiaIQ — Supabase PostgreSQL Schema & Row Level Security (RLS)
-- Run this script in your Supabase Project SQL Editor when using Supabase Postgres.
-- Synchronized with current SQLAlchemy models (research.py & invoices.py).

create table if not exists public.users (
  id varchar(36) primary key,
  email varchar(255) unique not null,
  full_name varchar(150) not null,
  institution varchar(200),
  department varchar(150),
  bio text,
  research_interests text,
  role varchar(50) not null default 'student',
  secondary_roles text not null default '[]',
  is_verified boolean not null default true,
  password_hash varchar(255),
  auth_provider varchar(30) not null default 'supabase',
  created_at timestamptz not null default now()
);

create table if not exists public.faculty_access_requests (
  id serial primary key,
  full_name varchar(150) not null,
  email varchar(255) not null,
  password_hash varchar(255) not null,
  institution varchar(200),
  department varchar(150),
  designation varchar(150),
  requested_role varchar(50) not null default 'supervisor',
  justification text,
  status varchar(30) not null default 'pending',
  review_note text,
  reviewed_by varchar(36) references public.users(id) on delete set null,
  created_at timestamptz not null default now(),
  reviewed_at timestamptz
);

create table if not exists public.password_reset_tokens (
  id serial primary key,
  user_id varchar(36) not null references public.users(id) on delete cascade,
  token_hash varchar(64) unique not null,
  used boolean not null default false,
  expires_at timestamptz not null,
  created_at timestamptz not null default now()
);

create table if not exists public.projects (
  id serial primary key,
  user_id varchar(36) not null references public.users(id) on delete cascade,
  title varchar(255) not null,
  domain varchar(120) not null,
  department varchar(150),
  academic_year varchar(20),
  abstract text not null,
  problem_statement text not null,
  objectives text,
  proposed_solution text,
  methodology text,
  limitations text,
  keywords text,
  status varchar(40) not null default 'draft',
  review_status varchar(40) not null default 'pending',
  supervisor_id varchar(36) references public.users(id) on delete set null,
  co_supervisor_id varchar(36) references public.users(id) on delete set null,
  is_public_repository boolean not null default false,
  deadline varchar(40),
  progress_percent integer not null default 0,
  version integer not null default 1,
  novelty_score double precision,
  duplication_score double precision,
  clarity_score double precision,
  analysis_summary text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.project_revisions (
  id serial primary key,
  project_id integer not null references public.projects(id) on delete cascade,
  version integer not null default 1,
  title varchar(255) not null,
  abstract text not null,
  problem_statement text not null,
  objectives text,
  proposed_solution text,
  methodology text,
  novelty_score double precision,
  duplication_score double precision,
  change_note text,
  created_at timestamptz not null default now()
);

create table if not exists public.proposal_reviews (
  id serial primary key,
  project_id integer not null references public.projects(id) on delete cascade,
  reviewer_id varchar(36) references public.users(id) on delete set null,
  reviewer_name varchar(150) not null,
  reviewer_role varchar(50) not null,
  project_version integer not null default 1,
  ai_novelty_score double precision,
  ai_duplication_score double precision,
  ai_classification varchar(40),
  ai_snapshot text not null default '{}',
  decision varchar(40) not null,
  reason text not null,
  comments text,
  created_at timestamptz not null default now()
);

create table if not exists public.supervision_notes (
  id serial primary key,
  project_id integer not null references public.projects(id) on delete cascade,
  author_id varchar(36) references public.users(id) on delete set null,
  author_name varchar(150) not null,
  note_type varchar(40) not null default 'meeting',
  title varchar(200) not null,
  content text not null,
  status varchar(40) not null default 'open',
  due_date varchar(40),
  created_at timestamptz not null default now()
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
  language varchar(30) not null default 'english',
  is_anonymous boolean not null default true,
  rating integer not null check (rating between 1 and 5),
  comment text not null,
  created_at timestamptz not null default now()
);

create table if not exists public.coordinator_alerts (
  id serial primary key,
  severity varchar(20) not null default 'medium',
  category varchar(40) not null default 'student_voice',
  aspect varchar(120) not null,
  trend text not null,
  supporting_feedback text not null default '[]',
  recommendation text not null,
  created_at timestamptz not null default now()
);

create table if not exists public.notifications (
  id serial primary key,
  user_id varchar(36) not null references public.users(id) on delete cascade,
  title varchar(200) not null,
  message text not null,
  category varchar(40) not null default 'system',
  link varchar(255),
  is_read boolean not null default false,
  created_at timestamptz not null default now()
);

create table if not exists public.research_records (
  id serial primary key,
  user_id varchar(36) not null references public.users(id) on delete cascade,
  title varchar(500) not null,
  abstract text not null default '',
  authors text not null default '[]',
  year integer,
  publication varchar(300) not null default '',
  source varchar(50) not null,
  external_id varchar(255) not null,
  url varchar(500) not null default '',
  created_at timestamptz not null default now(),
  unique (source, external_id)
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

-- Faculty Directory & Student Invoice / Request Workflow tables
create table if not exists public.instructors (
  id serial primary key,
  name varchar(150) not null,
  email varchar(255),
  role varchar(30) not null default 'teacher',
  department varchar(150),
  user_id varchar(36) unique references public.users(id) on delete set null,
  instructor_type varchar(20),
  designation varchar(150),
  area_of_interest text,
  created_at timestamptz not null default now()
);

create index if not exists ix_instructors_email on public.instructors (email);

create table if not exists public.applications (
  id serial primary key,
  student_id varchar(36) not null references public.users(id) on delete cascade,
  file_name varchar(255) not null,
  file_path varchar(500) not null,
  file_size integer,
  extracted_text text not null default '',
  route varchar(30) not null default 'hod_then_instructor',
  recipient_name varchar(150) not null,
  recipient_id integer references public.instructors(id) on delete set null,
  teacher_id integer references public.instructors(id) on delete set null,
  note text,
  is_urgent boolean not null default false,
  urgency_reason text,
  status varchar(40) not null default 'Pending at HOD',
  rejection_note text,
  approved_by_hod integer references public.instructors(id) on delete set null,
  approved_by_instructor integer references public.instructors(id) on delete set null,
  rejected_by integer references public.instructors(id) on delete set null,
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

create table if not exists public.supervisor_requests (
  id serial primary key,
  student_id varchar(36) not null references public.users(id) on delete cascade,
  project_id integer references public.projects(id) on delete set null,
  request_type varchar(20) not null,
  route varchar(30) not null default 'instructor_only',
  instructor_id integer references public.instructors(id) on delete set null,
  co_supervisor_id integer references public.instructors(id) on delete set null,
  hod_id integer references public.instructors(id) on delete set null,
  message text not null default '',
  status varchar(40) not null default 'Pending at Instructor',
  rejection_note text,
  approved_by_hod integer references public.instructors(id) on delete set null,
  approved_by_instructor integer references public.instructors(id) on delete set null,
  rejected_by integer references public.instructors(id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.supervisor_request_tokens (
  id serial primary key,
  request_id integer not null references public.supervisor_requests(id) on delete cascade,
  step varchar(20) not null,
  token varchar(128) unique not null,
  used boolean not null default false,
  expires_at timestamptz not null,
  created_at timestamptz not null default now()
);

create table if not exists public.research_requests (
  id serial primary key,
  student_id varchar(36) not null references public.users(id) on delete cascade,
  faculty_id integer references public.instructors(id) on delete set null,
  topic_note text not null,
  email_subject varchar(500) not null default '',
  email_body text not null default '',
  sent_at timestamptz,
  status varchar(20) not null default 'failed',
  created_at timestamptz not null default now()
);

-- Enable Row Level Security (RLS) on all public tables
alter table public.users enable row level security;
alter table public.faculty_access_requests enable row level security;
alter table public.password_reset_tokens enable row level security;
alter table public.projects enable row level security;
alter table public.project_revisions enable row level security;
alter table public.proposal_reviews enable row level security;
alter table public.supervision_notes enable row level security;
alter table public.paper_analyses enable row level security;
alter table public.feedback enable row level security;
alter table public.coordinator_alerts enable row level security;
alter table public.notifications enable row level security;
alter table public.research_records enable row level security;
alter table public.reports enable row level security;
alter table public.instructors enable row level security;
alter table public.applications enable row level security;
alter table public.application_tokens enable row level security;
alter table public.supervisor_requests enable row level security;
alter table public.supervisor_request_tokens enable row level security;
alter table public.research_requests enable row level security;

-- Core ownership policies (FastAPI service role bypasses RLS when using DATABASE_URL)
drop policy if exists "users_select_own" on public.users;
create policy "users_select_own" on public.users
  for select using (auth.uid()::text = id);
drop policy if exists "users_update_own" on public.users;
create policy "users_update_own" on public.users
  for update using (auth.uid()::text = id);

drop policy if exists "projects_crud_own" on public.projects;
create policy "projects_crud_own" on public.projects
  for all using (auth.uid()::text = user_id or is_public_repository = true)
  with check (auth.uid()::text = user_id);

drop policy if exists "papers_crud_own" on public.paper_analyses;
create policy "papers_crud_own" on public.paper_analyses
  for all using (auth.uid()::text = user_id) with check (auth.uid()::text = user_id);

drop policy if exists "feedback_crud_own" on public.feedback;
create policy "feedback_crud_own" on public.feedback
  for all using (auth.uid()::text = user_id) with check (auth.uid()::text = user_id);

drop policy if exists "notifications_crud_own" on public.notifications;
create policy "notifications_crud_own" on public.notifications
  for all using (auth.uid()::text = user_id) with check (auth.uid()::text = user_id);

drop policy if exists "reports_crud_own" on public.reports;
create policy "reports_crud_own" on public.reports
  for all using (auth.uid()::text = user_id) with check (auth.uid()::text = user_id);

drop policy if exists "applications_select_own" on public.applications;
create policy "applications_select_own" on public.applications
  for select using (auth.uid()::text = student_id);
drop policy if exists "applications_insert_own" on public.applications;
create policy "applications_insert_own" on public.applications
  for insert with check (auth.uid()::text = student_id);

drop policy if exists "supervisor_requests_crud_own" on public.supervisor_requests;
create policy "supervisor_requests_crud_own" on public.supervisor_requests
  for all using (auth.uid()::text = student_id) with check (auth.uid()::text = student_id);

drop policy if exists "research_requests_crud_own" on public.research_requests;
create policy "research_requests_crud_own" on public.research_requests
  for all using (auth.uid()::text = student_id) with check (auth.uid()::text = student_id);

drop policy if exists "instructors_read_authenticated" on public.instructors;
create policy "instructors_read_authenticated" on public.instructors
  for select using (auth.role() = 'authenticated');
