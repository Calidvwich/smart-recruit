-- The pending_interviewer_confirmation value is 32 characters long.
ALTER TABLE interviewer_job_assignment
    ALTER COLUMN state TYPE VARCHAR(40);
