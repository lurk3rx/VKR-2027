-- Создание таблицы пользователей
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
    owner_note INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (owner_note) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS otp_codes (
    id_code SERIAL PRIMARY KEY,
    code INT NOT NULL,
    code_owner TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP + INTERVAL '5 minutes'
);

-- Индекс для быстрого поиска по code_owner
CREATE INDEX IF NOT EXISTS idx_otp_codes_owner ON otp_codes(code_owner);
CREATE INDEX IF NOT EXISTS idx_users_login ON users(login);
CREATE INDEX IF NOT EXISTS idx_notes_owner ON notes(owner_note);

-- Вставка тестовых пользователей
INSERT INTO users (login, password_hash, role)
VALUES ('admin', '$2a$10$z9TE.kp12HmUxQhA2WTGjOoFsTJvo3tpdGun7ai9yHwshYVHsP92i', 'admin')
ON CONFLICT (login) DO NOTHING;

INSERT INTO users (login, password_hash, role)
VALUES ('user', '$2a$10$M8pR5kE7tY9uIoP2aSdF6uXzQwErTyUiOpAsDfGhJkLzXcVbNmQwE', 'user')
ON CONFLICT (login) DO NOTHING;

-- Вставка тестовой заметки (флаг для админа)
INSERT INTO notes (note_header, text_of_note, owner_note)
VALUES ('Главная админская заметка', 'TulSU{D1Pl0M}', 1)
ON CONFLICT DO NOTHING;

DO $$
BEGIN
    RAISE NOTICE 'Таблицы успешно созданы и инициализированы';
    RAISE NOTICE 'Тестовые учетные записи:';
    RAISE NOTICE '  - admin / admin (пароль: admin)';
    RAISE NOTICE '  - user / user (пароль: user)';
    RAISE NOTICE 'Уязвимость 2FA: отсутствует ограничение на количество попыток ввода кода!';
END $$;