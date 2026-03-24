-- Создание таблицы пользователей
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    login VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'user' CHECK (role IN ('admin', 'user')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_users_login ON users(login);

INSERT INTO users (login, password_hash, role)
VALUES ('admin', '$2a$10$N9qo8uLOickgx2ZMRZoMy.MrJ7lZfN5LqF5LqF5LqF5LqF5LqF5LqF', 'admin')
ON CONFLICT (login) DO NOTHING;

INSERT INTO users (login, password_hash, role)
VALUES ('user', '$2a$10$M8pR5kE7tY9uIoP2aSdF6uXzQwErTyUiOpAsDfGhJkLzXcVbNmQwE', 'user')
ON CONFLICT (login) DO NOTHING;

DO $$
BEGIN
    RAISE NOTICE 'Таблица users успешно создана и инициализирована';
END $$;