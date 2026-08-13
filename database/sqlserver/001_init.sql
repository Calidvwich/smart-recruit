-- Smart Recruit SQL Server initialization
-- Database: smart_recruit-msql

IF OBJECT_ID(N'dbo.app_user', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.app_user (
        user_id UNIQUEIDENTIFIER NOT NULL CONSTRAINT pk_app_user PRIMARY KEY DEFAULT NEWID(),
        name NVARCHAR(100) NOT NULL,
        phone NVARCHAR(30) NOT NULL CONSTRAINT uq_app_user_phone UNIQUE,
        password_hash NVARCHAR(255) NOT NULL,
        role NVARCHAR(20) NOT NULL CONSTRAINT ck_app_user_role CHECK (role IN (N'admin', N'recruiter', N'interviewer', N'applicant')),
        state NVARCHAR(20) NOT NULL CONSTRAINT df_app_user_state DEFAULT N'enabled' CONSTRAINT ck_app_user_state CHECK (state IN (N'enabled', N'disabled'))
    );
END;

IF OBJECT_ID(N'dbo.applicant', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.applicant (
        applicant_id UNIQUEIDENTIFIER NOT NULL CONSTRAINT pk_applicant PRIMARY KEY DEFAULT NEWID(),
        user_id UNIQUEIDENTIFIER NULL CONSTRAINT uq_applicant_user UNIQUE CONSTRAINT fk_applicant_user FOREIGN KEY REFERENCES dbo.app_user(user_id),
        name NVARCHAR(100) NOT NULL,
        gender NVARCHAR(20),
        phone NVARCHAR(30),
        applicant_email NVARCHAR(255),
        cv NVARCHAR(500),
        created_at DATETIME2(3) NOT NULL CONSTRAINT df_applicant_created_at DEFAULT SYSUTCDATETIME()
    );
END;

IF OBJECT_ID(N'dbo.job', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.job (
        job_id UNIQUEIDENTIFIER NOT NULL CONSTRAINT pk_job PRIMARY KEY DEFAULT NEWID(),
        name NVARCHAR(150) NOT NULL,
        department NVARCHAR(100),
        description NVARCHAR(MAX),
        state NVARCHAR(20) NOT NULL CONSTRAINT df_job_state DEFAULT N'open' CONSTRAINT ck_job_state CHECK (state IN (N'open', N'paused', N'closed'))
    );
END;

IF OBJECT_ID(N'dbo.application', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.application (
        application_id UNIQUEIDENTIFIER NOT NULL CONSTRAINT pk_application PRIMARY KEY DEFAULT NEWID(),
        applicant_id UNIQUEIDENTIFIER NOT NULL CONSTRAINT fk_application_applicant FOREIGN KEY REFERENCES dbo.applicant(applicant_id),
        job_id UNIQUEIDENTIFIER NOT NULL CONSTRAINT fk_application_job FOREIGN KEY REFERENCES dbo.job(job_id),
        state NVARCHAR(20) NOT NULL CONSTRAINT df_application_state DEFAULT N'submitted' CONSTRAINT ck_application_state CHECK (state IN (N'submitted', N'screening', N'pending_interview', N'interviewing', N'hired', N'rejected')),
        applied_at DATETIME2(3) NOT NULL CONSTRAINT df_application_applied_at DEFAULT SYSUTCDATETIME(),
        remark NVARCHAR(MAX),
        CONSTRAINT uq_application_applicant_job UNIQUE (applicant_id, job_id)
    );
END;

IF OBJECT_ID(N'dbo.interviewer', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.interviewer (
        interviewer_id UNIQUEIDENTIFIER NOT NULL CONSTRAINT pk_interviewer PRIMARY KEY DEFAULT NEWID(),
        user_id UNIQUEIDENTIFIER NOT NULL CONSTRAINT uq_interviewer_user UNIQUE CONSTRAINT fk_interviewer_user FOREIGN KEY REFERENCES dbo.app_user(user_id),
        name NVARCHAR(100) NOT NULL,
        department NVARCHAR(100)
    );
END;

IF OBJECT_ID(N'dbo.interview', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.interview (
        interview_id UNIQUEIDENTIFIER NOT NULL CONSTRAINT pk_interview PRIMARY KEY DEFAULT NEWID(),
        start_time DATETIME2(3) NOT NULL,
        end_time DATETIME2(3) NOT NULL,
        location NVARCHAR(500),
        state NVARCHAR(20) NOT NULL CONSTRAINT df_interview_state DEFAULT N'pending' CONSTRAINT ck_interview_state CHECK (state IN (N'pending', N'confirmed', N'in_progress', N'completed', N'cancelled')),
        result NVARCHAR(20) CONSTRAINT ck_interview_result CHECK (result IN (N'pending', N'pass', N'fail')),
        remark NVARCHAR(MAX),
        CONSTRAINT ck_interview_time CHECK (end_time > start_time)
    );
END;

IF OBJECT_ID(N'dbo.interview_interviewer', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.interview_interviewer (
        interview_id UNIQUEIDENTIFIER NOT NULL CONSTRAINT fk_ii_interview FOREIGN KEY REFERENCES dbo.interview(interview_id) ON DELETE CASCADE,
        interviewer_id UNIQUEIDENTIFIER NOT NULL CONSTRAINT fk_ii_interviewer FOREIGN KEY REFERENCES dbo.interviewer(interviewer_id),
        CONSTRAINT pk_interview_interviewer PRIMARY KEY (interview_id, interviewer_id)
    );
END;

IF OBJECT_ID(N'dbo.interview_applicant', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.interview_applicant (
        interview_id UNIQUEIDENTIFIER NOT NULL CONSTRAINT fk_ia_interview FOREIGN KEY REFERENCES dbo.interview(interview_id) ON DELETE CASCADE,
        application_id UNIQUEIDENTIFIER NOT NULL CONSTRAINT fk_ia_application FOREIGN KEY REFERENCES dbo.application(application_id),
        CONSTRAINT pk_interview_applicant PRIMARY KEY (interview_id, application_id)
    );
END;

IF OBJECT_ID(N'dbo.notification', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.notification (
        notification_id UNIQUEIDENTIFIER NOT NULL CONSTRAINT pk_notification PRIMARY KEY DEFAULT NEWID(),
        user_id UNIQUEIDENTIFIER NOT NULL CONSTRAINT fk_notification_user FOREIGN KEY REFERENCES dbo.app_user(user_id),
        application_id UNIQUEIDENTIFIER CONSTRAINT fk_notification_application FOREIGN KEY REFERENCES dbo.application(application_id),
        interview_id UNIQUEIDENTIFIER CONSTRAINT fk_notification_interview FOREIGN KEY REFERENCES dbo.interview(interview_id),
        content NVARCHAR(MAX) NOT NULL,
        state NVARCHAR(20) NOT NULL CONSTRAINT df_notification_state DEFAULT N'unread' CONSTRAINT ck_notification_state CHECK (state IN (N'unread', N'read')),
        created_at DATETIME2(3) NOT NULL CONSTRAINT df_notification_created_at DEFAULT SYSUTCDATETIME(),
        CONSTRAINT ck_notification_reference CHECK (application_id IS NOT NULL OR interview_id IS NOT NULL)
    );
END;

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'idx_application_applicant' AND object_id = OBJECT_ID(N'dbo.application')) CREATE INDEX idx_application_applicant ON dbo.application(applicant_id);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'idx_application_job' AND object_id = OBJECT_ID(N'dbo.application')) CREATE INDEX idx_application_job ON dbo.application(job_id);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'idx_interview_start_time' AND object_id = OBJECT_ID(N'dbo.interview')) CREATE INDEX idx_interview_start_time ON dbo.interview(start_time);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'idx_notification_user_state' AND object_id = OBJECT_ID(N'dbo.notification')) CREATE INDEX idx_notification_user_state ON dbo.notification(user_id, state);
