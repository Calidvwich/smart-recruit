IF COL_LENGTH(N'dbo.interview', N'interview_mode') IS NULL
    ALTER TABLE dbo.interview ADD interview_mode NVARCHAR(20) NOT NULL CONSTRAINT df_interview_mode DEFAULT N'offline'
        CONSTRAINT ck_interview_mode CHECK (interview_mode IN (N'online', N'offline'));
IF COL_LENGTH(N'dbo.interview', N'interview_format') IS NULL
    ALTER TABLE dbo.interview ADD interview_format NVARCHAR(20) NOT NULL CONSTRAINT df_interview_format DEFAULT N'individual'
        CONSTRAINT ck_interview_format CHECK (interview_format IN (N'individual', N'group'));
