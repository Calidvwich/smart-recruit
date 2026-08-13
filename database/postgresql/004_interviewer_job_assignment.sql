-- Interviewer-to-job assignments require interviewer consent.

CREATE TABLE IF NOT EXISTS interviewer_job_assignment (
    assignment_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    interviewer_id UUID NOT NULL REFERENCES interviewer(interviewer_id),
    job_id UUID NOT NULL REFERENCES job(job_id),
    source VARCHAR(30) NOT NULL CHECK (source IN ('interviewer_request', 'admin_invitation')),
    state VARCHAR(40) NOT NULL DEFAULT 'pending_interviewer_confirmation' CHECK (state IN ('pending_interviewer_confirmation', 'active', 'rejected', 'revoked')),
    requested_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    confirmed_at TIMESTAMPTZ,
    CONSTRAINT uq_interviewer_job_assignment UNIQUE (interviewer_id, job_id),
    CONSTRAINT ck_assignment_confirmed_at CHECK ((state = 'active' AND confirmed_at IS NOT NULL) OR (state <> 'active'))
);

CREATE INDEX IF NOT EXISTS idx_interviewer_job_assignment_state
    ON interviewer_job_assignment(interviewer_id, state);
