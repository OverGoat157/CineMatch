-- CineMatch, ПР7: таблицы создаются SQL, без Django ORM.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS movies (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    genre TEXT NOT NULL,
    year INTEGER NOT NULL CHECK (year > 0),
    rating REAL NOT NULL CHECK (rating BETWEEN 0 AND 10),
    duration INTEGER NOT NULL CHECK (duration > 0),
    -- Нормализованные строки для поиска кириллицы без учёта регистра.
    title_search TEXT NOT NULL,
    genre_search TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    favorite_genre TEXT NOT NULL,
    min_rating REAL NOT NULL CHECK (min_rating BETWEEN 0 AND 10),
    favorite_genre_search TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ratings (
    id INTEGER PRIMARY KEY,
    movie_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    score INTEGER NOT NULL CHECK (score BETWEEN 1 AND 10),
    is_cancelled INTEGER NOT NULL DEFAULT 0
        CHECK (is_cancelled IN (0, 1)),
    FOREIGN KEY (movie_id) REFERENCES movies(id),
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- Отменённые оценки сохраняются, но активная оценка пары только одна.
CREATE UNIQUE INDEX IF NOT EXISTS one_active_rating
    ON ratings(movie_id, user_id) WHERE is_cancelled = 0;
