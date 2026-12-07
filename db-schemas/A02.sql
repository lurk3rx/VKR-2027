CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    login VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'user' CHECK (role IN ('admin', 'user')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS notes (
    id_note SERIAL PRIMARY KEY,
    note_header TEXT NOT NULL,
    text_of_note TEXT NOT NULL,
    owner_note INT NOT NULL
);


CREATE INDEX IF NOT EXISTS idx_users_login ON users(login);

INSERT INTO users (login, password_hash, role)
VALUES ('admin', '$2y$10$ZT.o3Tjp6Q3jjScH55IexO5tK/VVqw5xBP7e.92pBVhFlJGi.K.2O', 'admin')
ON CONFLICT (login) DO NOTHING;

INSERT INTO users (login, password_hash, role)
VALUES ('user', '$2y$10$yhiP9AkqstDjAXkJzf4zuOOCWLKuG/BIgIrf3gcchQiIeiF.FRlAS', 'user')
ON CONFLICT (login) DO NOTHING;

INSERT INTO notes (note_header, text_of_note, owner_note)
VALUES ('Главная админская заметка', 'TulSU{D1Pl0M}', 1);

DO $$
BEGIN
    RAISE NOTICE 'Таблица users успешно создана и инициализирована';
END $$;