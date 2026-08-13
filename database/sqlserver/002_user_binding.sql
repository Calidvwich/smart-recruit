-- Bind login accounts to business individuals.
-- Administrators and recruiters remain standalone rows in dbo.app_user.

IF EXISTS (SELECT 1 FROM sys.check_constraints WHERE name = N'ck_app_user_role' AND parent_object_id = OBJECT_ID(N'dbo.app_user'))
    ALTER TABLE dbo.app_user DROP CONSTRAINT ck_app_user_role;

ALTER TABLE dbo.app_user ADD CONSTRAINT ck_app_user_role CHECK (role IN (N'admin', N'recruiter', N'interviewer', N'applicant'));

IF COL_LENGTH(N'dbo.applicant', N'user_id') IS NULL
    ALTER TABLE dbo.applicant ADD user_id UNIQUEIDENTIFIER NULL;

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'uq_applicant_user' AND object_id = OBJECT_ID(N'dbo.applicant'))
    ALTER TABLE dbo.applicant ADD CONSTRAINT uq_applicant_user UNIQUE (user_id);

IF NOT EXISTS (SELECT 1 FROM sys.foreign_keys WHERE name = N'fk_applicant_user')
    ALTER TABLE dbo.applicant ADD CONSTRAINT fk_applicant_user FOREIGN KEY (user_id) REFERENCES dbo.app_user(user_id);

-- Existing interviewer.user_id is already required and unique in 001_init.sql.
