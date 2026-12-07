-- Run this in Supabase -> SQL Editor
create table customers (
  id bigint generated always as identity primary key,
  name text not null,
  email text unique not null,
  plan text default 'free',
  created_at timestamptz default now()
);

create table tickets (
  id bigint generated always as identity primary key,
  customer_email text not null,
  subject text not null,
  description text,
  priority text default 'medium',
  status text default 'open',
  escalated boolean default false,
  escalation_reason text,
  created_at timestamptz default now()
);

create table messages (
  id bigint generated always as identity primary key,
  session_id text not null,
  role text not null,
  content text not null,
  created_at timestamptz default now()
);

-- Sample customers to test with
insert into customers (name, email, plan) values
  ('Asha Patel', 'asha@example.com', 'pro'),
  ('Rohan Mehta', 'rohan@example.com', 'free');

-- Simple setup for learning: disable RLS (enable it for real production use)
alter table customers disable row level security;
alter table tickets disable row level security;
alter table messages disable row level security;
