-- Smart Recruit PostgreSQL initialization
-- Database: smart_recruit-pg

CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS app_user (
    user_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100) NOT NULL,
    phone VARCHAR(30) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL CHECK (role IN ('admin', 'recruiter', 'interviewer', 'applicant')),
    state VARCHAR(20) NOT NULL DEFAULT 'enabled' CHECK (state IN ('enabled', 'disabled'))
);

CREATE TABLE IF NOT EXISTS applicant (
    applicant_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID UNIQUE REFERENCES app_user(user_id),
    name VARCHAR(100) NOT NULL,
    gender VARCHAR(20),
    phone VARCHAR(30),
    applicant_email VARCHAR(255),
    cv VARCHAR(500),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS job (
    job_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(150) NOT NULL,
    department VARCHAR(100),
    description TEXT,
    state VARCHAR(20) NOT NULL DEFAULT 'open' CHECK (state IN ('open', 'paused', 'closed'))
);

CREATE TABLE IF NOT EXISTS application (
    application_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    applicant_id UUID NOT NULL REFERENCES applicant(applicant_id),
    job_id UUID NOT NULL REFERENCES job(job_id),
    state VARCHAR(20) NOT NULL DEFAULT 'submitted' CHECK (state IN ('submitted', 'screening', 'pending_interview', 'interviewing', 'hired', 'rejected')),
    applied_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    remark TEXT,
    CONSTRAINT uq_application_applicant_job UNIQUE (applicant_id, job_id)
);

CREATE TABLE IF NOT EXISTS interviewer (
    interviewer_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL UNIQUE REFERENCES app_user(user_id),
    name VARCHAR(100) NOT NULL,
    department VARCHAR(100)
);

CREATE TABLE IF NOT EXISTS interview (
    interview_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    start_time TIMESTAMPTZ NOT NULL,
    end_time TIMESTAMPTZ NOT NULL,
    location VARCHAR(500),
    state VARCHAR(20) NOT NULL DEFAULT 'pending' CHECK (state IN ('pending', 'confirmed', 'in_progress', 'completed', 'cancelled')),
    result VARCHAR(20) CHECK (result IN ('pending', 'pass', 'fail')),
    remark TEXT,
    CONSTRAINT ck_interview_time CHECK (end_time > start_time)
);

CREATE TABLE IF NOT EXISTS interview_interviewer (
    interview_id UUID NOT NULL REFERENCES interview(interview_id) ON DELETE CASCADE,
    interviewer_id UUID NOT NULL REFERENCES interviewer(interviewer_id),
    PRIMARY KEY (interview_id, interviewer_id)
);

CREATE TABLE IF NOT EXISTS interview_applicant (
    interview_id UUID NOT NULL REFERENCES interview(interview_id) ON DELETE CASCADE,
    application_id UUID NOT NULL REFERENCES application(application_id),
    PRIMARY KEY (interview_id, application_id)
);

CREATE TABLE IF NOT EXISTS notification (
    notification_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES app_user(user_id),
    application_id UUID REFERENCES application(application_id),
    interview_id UUID REFERENCES interview(interview_id),
    content TEXT NOT NULL,
    state VARCHAR(20) NOT NULL DEFAULT 'unread' CHECK (state IN ('unread', 'read')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_notification_reference CHECK (application_id IS NOT NULL OR interview_id IS NOT NULL)
);

CREATE INDEX IF NOT EXISTS idx_application_applicant ON application(applicant_id);
CREATE INDEX IF NOT EXISTS idx_application_job ON application(job_id);
CREATE INDEX IF NOT EXISTS idx_interview_start_time ON interview(start_time);
CREATE INDEX IF NOT EXISTS idx_notification_user_state ON notification(user_id, state);
