ALTER TABLE interview ADD COLUMN IF NOT EXISTS interview_mode VARCHAR(20) NOT NULL DEFAULT 'offline'
    CHECK (interview_mode IN ('online', 'offline'));
ALTER TABLE interview ADD COLUMN IF NOT EXISTS interview_format VARCHAR(20) NOT NULL DEFAULT 'individual'
    CHECK (interview_format IN ('individual', 'group'));
