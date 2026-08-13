-- The pending_interviewer_confirmation value is 32 characters long.
ALTER TABLE dbo.interviewer_job_assignment
    ALTER COLUMN state NVARCHAR(40) NOT NULL;
