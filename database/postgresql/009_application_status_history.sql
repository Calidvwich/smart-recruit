CREATE TABLE IF NOT EXISTS application_status_history (
    history_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    application_id UUID NOT NULL REFERENCES application(application_id) ON DELETE CASCADE,
    previous_state VARCHAR(20),
    current_state VARCHAR(20) NOT NULL CHECK (current_state IN ('submitted', 'screening', 'pending_interview', 'interviewing', 'hired', 'rejected')),
    changed_by_user_id UUID REFERENCES app_user(user_id),
    remark TEXT,
    changed_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_application_history_application_time ON application_status_history(application_id, changed_at DESC);
