-- Use a phone number as the unique login identifier.
-- Passwords must contain Argon2id or bcrypt hashes, never plaintext or reversible ciphertext.

ALTER TABLE app_user ADD COLUMN IF NOT EXISTS name VARCHAR(100);
ALTER TABLE app_user ADD COLUMN IF NOT EXISTS phone VARCHAR(30);

-- Existing installations used username. Copy it only when it looks like a phone number.
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'app_user' AND column_name = 'username'
    ) THEN
        EXECUTE $sql$
            UPDATE app_user
            SET phone = username
            WHERE phone IS NULL
              AND username ~ '^[0-9+ -]{6,30}$'
        $sql$;
    END IF;
END $$;

ALTER TABLE app_user DROP CONSTRAINT IF EXISTS uq_app_user_phone;
ALTER TABLE app_user ADD CONSTRAINT uq_app_user_phone UNIQUE (phone);

-- For a populated legacy database, fill name and phone before enforcing NOT NULL and removing username.
-- New registrations must always provide both fields.
