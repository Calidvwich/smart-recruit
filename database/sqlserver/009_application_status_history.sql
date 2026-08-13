IF OBJECT_ID(N'dbo.application_status_history', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.application_status_history (
        history_id UNIQUEIDENTIFIER NOT NULL CONSTRAINT pk_application_status_history PRIMARY KEY DEFAULT NEWID(),
        application_id UNIQUEIDENTIFIER NOT NULL CONSTRAINT fk_application_status_history_application FOREIGN KEY REFERENCES dbo.application(application_id) ON DELETE CASCADE,
        previous_state NVARCHAR(20) NULL,
        current_state NVARCHAR(20) NOT NULL CONSTRAINT ck_application_status_history_state CHECK (current_state IN (N'submitted', N'screening', N'pending_interview', N'interviewing', N'hired', N'rejected')),
        changed_by_user_id UNIQUEIDENTIFIER NULL CONSTRAINT fk_application_status_history_user FOREIGN KEY REFERENCES dbo.app_user(user_id),
        remark NVARCHAR(MAX) NULL,
        changed_at DATETIME2(3) NOT NULL CONSTRAINT df_application_status_history_changed_at DEFAULT SYSUTCDATETIME()
    );
END;
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name=N'idx_application_history_application_time' AND object_id=OBJECT_ID(N'dbo.application_status_history'))
    CREATE INDEX idx_application_history_application_time ON dbo.application_status_history(application_id, changed_at DESC);
