-- Bind login accounts to business individuals.
-- Administrators and recruiters remain standalone rows in app_user.

ALTER TABLE app_user DROP CONSTRAINT IF EXISTS ck_app_user_role;
ALTER TABLE app_user ADD CONSTRAINT ck_app_user_role CHECK (role IN ('admin', 'recruiter', 'interviewer', 'applicant'));

ALTER TABLE applicant ADD COLUMN IF NOT EXISTS user_id UUID;
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'uq_applicant_user') THEN
        ALTER TABLE applicant ADD CONSTRAINT uq_applicant_user UNIQUE (user_id);
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_applicant_user') THEN
        ALTER TABLE applicant ADD CONSTRAINT fk_applicant_user FOREIGN KEY (user_id) REFERENCES app_user(user_id);
    END IF;
END $$;

-- Existing interviewer.user_id is already required and unique in 001_init.sql.
