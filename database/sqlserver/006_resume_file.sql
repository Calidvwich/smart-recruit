-- 将申请人当前简历作为 PDF 二进制保存。每位申请人只保留一份当前版本。
IF OBJECT_ID(N'dbo.resume_file', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.resume_file (
        resume_id UNIQUEIDENTIFIER NOT NULL CONSTRAINT pk_resume_file PRIMARY KEY DEFAULT NEWID(),
        applicant_id UNIQUEIDENTIFIER NOT NULL CONSTRAINT uq_resume_file_applicant UNIQUE
            CONSTRAINT fk_resume_file_applicant FOREIGN KEY REFERENCES dbo.applicant(applicant_id) ON DELETE CASCADE,
        original_filename NVARCHAR(255) NOT NULL,
        content_type NVARCHAR(100) NOT NULL CONSTRAINT ck_resume_file_content_type CHECK (content_type = N'application/pdf'),
        file_size INT NOT NULL CONSTRAINT ck_resume_file_size CHECK (file_size > 0 AND file_size <= 10485760),
        content VARBINARY(MAX) NOT NULL,
        sha256 CHAR(64) NOT NULL,
        uploaded_at DATETIME2(3) NOT NULL CONSTRAINT df_resume_file_uploaded_at DEFAULT SYSUTCDATETIME()
    );
END;
