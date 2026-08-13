-- Interviewer-to-job assignments require interviewer consent.

IF OBJECT_ID(N'dbo.interviewer_job_assignment', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.interviewer_job_assignment (
        assignment_id UNIQUEIDENTIFIER NOT NULL CONSTRAINT pk_interviewer_job_assignment PRIMARY KEY DEFAULT NEWID(),
        interviewer_id UNIQUEIDENTIFIER NOT NULL CONSTRAINT fk_ija_interviewer FOREIGN KEY REFERENCES dbo.interviewer(interviewer_id),
        job_id UNIQUEIDENTIFIER NOT NULL CONSTRAINT fk_ija_job FOREIGN KEY REFERENCES dbo.job(job_id),
        source NVARCHAR(30) NOT NULL CONSTRAINT ck_ija_source CHECK (source IN (N'interviewer_request', N'admin_invitation')),
        state NVARCHAR(40) NOT NULL CONSTRAINT df_ija_state DEFAULT N'pending_interviewer_confirmation' CONSTRAINT ck_ija_state CHECK (state IN (N'pending_interviewer_confirmation', N'active', N'rejected', N'revoked')),
        requested_at DATETIME2(3) NOT NULL CONSTRAINT df_ija_requested_at DEFAULT SYSUTCDATETIME(),
        confirmed_at DATETIME2(3) NULL,
        CONSTRAINT uq_interviewer_job_assignment UNIQUE (interviewer_id, job_id),
        CONSTRAINT ck_ija_confirmed_at CHECK ((state = N'active' AND confirmed_at IS NOT NULL) OR state <> N'active')
    );
END;

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'idx_interviewer_job_assignment_state' AND object_id = OBJECT_ID(N'dbo.interviewer_job_assignment'))
    CREATE INDEX idx_interviewer_job_assignment_state ON dbo.interviewer_job_assignment(interviewer_id, state);
