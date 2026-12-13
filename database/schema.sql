-- PostgreSQL schema (production). Demo mode mirrors this in SQLite (backend/app/db.py).
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE TABLE departments(id UUID PRIMARY KEY DEFAULT gen_random_uuid(),name TEXT UNIQUE NOT NULL,created_at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE TABLE agents(id UUID PRIMARY KEY DEFAULT gen_random_uuid(),name TEXT NOT NULL,email TEXT UNIQUE NOT NULL,
  role TEXT NOT NULL CHECK(role IN ('admin','supervisor','agent')),department_id UUID REFERENCES departments(id),
  password_hash TEXT NOT NULL,created_at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE TABLE customers(id UUID PRIMARY KEY DEFAULT gen_random_uuid(),name TEXT NOT NULL,email TEXT UNIQUE,
  phone TEXT,telegram_id TEXT UNIQUE,created_at TIMESTAMPTZ NOT NULL DEFAULT now(),updated_at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE TABLE tickets(id UUID PRIMARY KEY DEFAULT gen_random_uuid(),customer_id UUID NOT NULL REFERENCES customers(id),
  subject TEXT NOT NULL,category TEXT NOT NULL CHECK(category IN ('Billing','Technical Support','Account Issues','Refund Requests','General Inquiries','Complaints')),
  priority TEXT NOT NULL CHECK(priority IN ('Low','Medium','High','Critical')),
  sentiment TEXT NOT NULL CHECK(sentiment IN ('Positive','Neutral','Negative','Frustrated')),
  status TEXT NOT NULL DEFAULT 'open' CHECK(status IN ('open','in_progress','waiting_customer','resolved','closed')),
  department TEXT NOT NULL,assigned_agent_id UUID REFERENCES agents(id),source TEXT NOT NULL,
  external_id TEXT UNIQUE,idempotency_key TEXT UNIQUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),resolved_at TIMESTAMPTZ);
CREATE TABLE messages(id UUID PRIMARY KEY DEFAULT gen_random_uuid(),ticket_id UUID NOT NULL REFERENCES tickets(id) ON DELETE CASCADE,
  sender_type TEXT NOT NULL CHECK(sender_type IN ('customer','agent','ai_draft','system')),body TEXT NOT NULL,
  approved BOOLEAN NOT NULL DEFAULT false,created_at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE TABLE ticket_assignments(id UUID PRIMARY KEY DEFAULT gen_random_uuid(),ticket_id UUID NOT NULL REFERENCES tickets(id),
  agent_id UUID REFERENCES agents(id),department TEXT NOT NULL,reason TEXT,created_at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE TABLE ai_analysis_results(id UUID PRIMARY KEY DEFAULT gen_random_uuid(),ticket_id UUID NOT NULL REFERENCES tickets(id),
  intent TEXT,category TEXT,sentiment TEXT,priority TEXT,language TEXT,entities_json JSONB,summary TEXT,
  confidence REAL,mode TEXT,raw_json JSONB,created_at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE TABLE knowledge_base_articles(id UUID PRIMARY KEY DEFAULT gen_random_uuid(),title TEXT NOT NULL,
  category TEXT NOT NULL,content TEXT NOT NULL,created_at TIMESTAMPTZ NOT NULL DEFAULT now(),updated_at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE TABLE notifications(id UUID PRIMARY KEY DEFAULT gen_random_uuid(),ticket_id UUID REFERENCES tickets(id),
  channel TEXT NOT NULL,recipient TEXT NOT NULL,body TEXT NOT NULL,status TEXT NOT NULL,created_at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE TABLE audit_logs(id UUID PRIMARY KEY DEFAULT gen_random_uuid(),actor TEXT NOT NULL,action TEXT NOT NULL,
  entity TEXT NOT NULL,entity_id TEXT,details_json JSONB,created_at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE INDEX idx_tickets_status ON tickets(status);
CREATE INDEX idx_tickets_priority ON tickets(priority);
CREATE INDEX idx_tickets_category ON tickets(category);
CREATE INDEX idx_tickets_created ON tickets(created_at DESC);
CREATE INDEX idx_messages_ticket ON messages(ticket_id);
