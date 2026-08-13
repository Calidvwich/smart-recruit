-- 将申请人当前简历作为 PDF 二进制保存。每位申请人只保留一份当前版本。
CREATE TABLE IF NOT EXISTS resume_file (
    resume_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    applicant_id UUID NOT NULL UNIQUE REFERENCES applicant(applicant_id) ON DELETE CASCADE,
    original_filename VARCHAR(255) NOT NULL,
    content_type VARCHAR(100) NOT NULL CHECK (content_type = 'application/pdf'),
    file_size INTEGER NOT NULL CHECK (file_size > 0 AND file_size <= 10485760),
    content BYTEA NOT NULL,
    sha256 CHAR(64) NOT NULL,
    uploaded_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
