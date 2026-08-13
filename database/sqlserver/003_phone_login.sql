-- Use a phone number as the unique login identifier.
-- Passwords must contain Argon2id or bcrypt hashes, never plaintext or reversible ciphertext.

IF COL_LENGTH(N'dbo.app_user', N'name') IS NULL
    ALTER TABLE dbo.app_user ADD name NVARCHAR(100) NULL;

IF COL_LENGTH(N'dbo.app_user', N'phone') IS NULL
    ALTER TABLE dbo.app_user ADD phone NVARCHAR(30) NULL;

-- Existing installations used username. Copy it only when it looks like a phone number.
IF COL_LENGTH(N'dbo.app_user', N'username') IS NOT NULL
    UPDATE dbo.app_user SET phone = username WHERE phone IS NULL AND username NOT LIKE N'%[^0-9 + -]%';

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'uq_app_user_phone' AND object_id = OBJECT_ID(N'dbo.app_user'))
    ALTER TABLE dbo.app_user ADD CONSTRAINT uq_app_user_phone UNIQUE (phone);

-- For a populated legacy database, fill name and phone before enforcing NOT NULL and removing username.
-- New registrations must always provide both fields.
