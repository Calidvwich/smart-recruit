-- 将申请人邮箱字段统一命名为 applicant_email，保留既有数据。
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'applicant' AND column_name = 'email'
    ) AND NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'applicant' AND column_name = 'applicant_email'
    ) THEN
        ALTER TABLE applicant RENAME COLUMN email TO applicant_email;
    END IF;
END $$;
