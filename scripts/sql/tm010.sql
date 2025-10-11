-- This mirrors the Alembic upgrade() for TM-010 (PostgreSQL)

CREATE TABLE IF NOT EXISTS job_seekers (
  id UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  full_name VARCHAR(200) NOT NULL,
  timezone VARCHAR(64),
  desired_salary INTEGER,
  skills JSONB NOT NULL DEFAULT '[]'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS startups (
  id UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  company_name VARCHAR(200) NOT NULL,
  timezone VARCHAR(64),
  budget INTEGER,
  required_skills JSONB NOT NULL DEFAULT '[]'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS resumes (
  id UUID PRIMARY KEY,
  job_seeker_id UUID NOT NULL REFERENCES job_seekers(id) ON DELETE CASCADE,
  object_key VARCHAR(512) NOT NULL,
  text TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_resumes_job_seeker_id ON resumes(job_seeker_id);

CREATE TABLE IF NOT EXISTS profiles_github (
  id UUID PRIMARY KEY,
  job_seeker_id UUID NOT NULL REFERENCES job_seekers(id) ON DELETE CASCADE,
  username VARCHAR(100) NOT NULL,
  profile_url VARCHAR(300),
  repo_count INTEGER,
  followers INTEGER,
  data JSONB NOT NULL DEFAULT '{}'::jsonb,
  last_fetched TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CONSTRAINT uq_profiles_github_username UNIQUE (username)
);
CREATE INDEX IF NOT EXISTS ix_profiles_github_job_seeker_id ON profiles_github(job_seeker_id);

CREATE TABLE IF NOT EXISTS jobs (
  id UUID PRIMARY KEY,
  startup_id UUID NOT NULL REFERENCES startups(id) ON DELETE CASCADE,
  title VARCHAR(200) NOT NULL,
  level VARCHAR(50),
  must_have_skills JSONB NOT NULL DEFAULT '[]'::jsonb,
  nice_to_have_skills JSONB NOT NULL DEFAULT '[]'::jsonb,
  timezone_overlap VARCHAR(100),
  salary_min INTEGER,
  salary_max INTEGER,
  status VARCHAR(32) NOT NULL DEFAULT 'open',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_jobs_startup_id ON jobs(startup_id);
CREATE INDEX IF NOT EXISTS ix_jobs_status ON jobs(status);

CREATE TABLE IF NOT EXISTS embeddings (
  id UUID PRIMARY KEY,
  object_type VARCHAR(32) NOT NULL,
  object_id UUID NOT NULL,
  model VARCHAR(100) NOT NULL,
  vector JSONB NOT NULL,
  dims INTEGER NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_embeddings_object ON embeddings(object_type, object_id);
CREATE INDEX IF NOT EXISTS ix_embeddings_model ON embeddings(model);

CREATE TABLE IF NOT EXISTS matches (
  id UUID PRIMARY KEY,
  job_id UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
  job_seeker_id UUID NOT NULL REFERENCES job_seekers(id) ON DELETE CASCADE,
  score DOUBLE PRECISION NOT NULL,
  reasons JSONB NOT NULL DEFAULT '[]'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CONSTRAINT uq_matches_job_seeker UNIQUE (job_id, job_seeker_id)
);
CREATE INDEX IF NOT EXISTS ix_matches_job_id ON matches(job_id);
CREATE INDEX IF NOT EXISTS ix_matches_job_seeker_id ON matches(job_seeker_id);

CREATE TABLE IF NOT EXISTS interview_predictions (
  id UUID PRIMARY KEY,
  job_id UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
  job_seeker_id UUID NOT NULL REFERENCES job_seekers(id) ON DELETE CASCADE,
  prob_pass NUMERIC(5,4) NOT NULL,
  features JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CONSTRAINT uq_predictions_job_seeker UNIQUE (job_id, job_seeker_id)
);
CREATE INDEX IF NOT EXISTS ix_predictions_job_id ON interview_predictions(job_id);
CREATE INDEX IF NOT EXISTS ix_predictions_job_seeker_id ON interview_predictions(job_seeker_id);

CREATE TABLE IF NOT EXISTS cv_suggestions (
  id UUID PRIMARY KEY,
  job_seeker_id UUID NOT NULL REFERENCES job_seekers(id) ON DELETE CASCADE,
  resume_id UUID REFERENCES resumes(id) ON DELETE SET NULL,
  category VARCHAR(50) NOT NULL,
  suggestion TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_cv_suggestions_job_seeker_id ON cv_suggestions(job_seeker_id);
CREATE INDEX IF NOT EXISTS ix_cv_suggestions_resume_id ON cv_suggestions(resume_id);
