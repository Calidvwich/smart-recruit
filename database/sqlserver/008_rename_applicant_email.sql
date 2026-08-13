-- 将申请人邮箱字段统一命名为 applicant_email，保留既有数据。
IF COL_LENGTH(N'dbo.applicant', N'email') IS NOT NULL
   AND COL_LENGTH(N'dbo.applicant', N'applicant_email') IS NULL
BEGIN
    EXEC sp_rename N'dbo.applicant.email', N'applicant_email', N'COLUMN';
END;
