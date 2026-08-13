-- Align legacy app_user role constraints with the phone-login role model.
-- Run this whole block in smart_recruit-msql. No dynamic SQL is used so DBeaver
-- can safely execute it statement by statement.

IF EXISTS (
    SELECT 1 FROM sys.check_constraints
    WHERE name = N'ck_app_user_role'
      AND parent_object_id = OBJECT_ID(N'dbo.app_user')
)
    ALTER TABLE dbo.app_user DROP CONSTRAINT ck_app_user_role;

IF EXISTS (
    SELECT 1 FROM sys.check_constraints
    WHERE name = N'app_user_role_check'
      AND parent_object_id = OBJECT_ID(N'dbo.app_user')
)
    ALTER TABLE dbo.app_user DROP CONSTRAINT app_user_role_check;

ALTER TABLE dbo.app_user
    ADD CONSTRAINT ck_app_user_role
    CHECK (role IN (N'admin', N'recruiter', N'interviewer', N'applicant'));
