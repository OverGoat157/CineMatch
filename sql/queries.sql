-- CineMatch, ПР7: каждый запрос используется веб-интерфейсом.
-- Маркеры name читает db/queries.py; значения ? передаются отдельно.

-- name: movie_list
-- 1. Список фильмов по рейтингу. LIMIT -1: весь каталог; LIMIT 3: главная.
SELECT id, title, genre, year, rating, duration
FROM movies
ORDER BY rating DESC, id
LIMIT ?;

-- name: user_list
-- 2. Список зрителей для выбора получателя рекомендаций.
SELECT id, name, favorite_genre, min_rating
FROM users
ORDER BY name, id;

-- name: movie_search
-- 3. Поиск подстроки и фильтр жанра. Параметры нормализуются через casefold.
-- INSTR трактует %, _ и кавычки как обычные символы, а не SQL-шаблон.
SELECT id, title, genre, year, rating, duration
FROM movies
WHERE INSTR(title_search, ?) > 0
  AND (? = '' OR genre_search = ?)
ORDER BY rating DESC, id;

-- name: movie_detail
-- 4. Один фильм; возраст вычисляется в запросе относительно текущего года.
SELECT id, title, genre, year, rating, duration,
       CAST(STRFTIME('%Y', 'now', 'localtime') AS INTEGER) - year AS age
FROM movies
WHERE id = ?;

-- name: rating_list
-- 5. Связанные данные оценок. Статус -1: все, 0: активные, 1: отменённые.
SELECT r.id, r.movie_id, r.user_id, r.score, r.is_cancelled,
       m.title AS movie_title, m.year AS movie_year, u.name AS user_name
FROM ratings AS r
JOIN movies AS m ON m.id = r.movie_id
JOIN users AS u ON u.id = r.user_id
WHERE (? = -1 OR r.is_cancelled = ?)
ORDER BY r.id DESC;

-- name: rating_detail
-- 6. Одна оценка с названием фильма и предпочтениями зрителя (два JOIN).
SELECT r.id, r.movie_id, r.user_id, r.score, r.is_cancelled,
       m.title AS movie_title, u.name AS user_name,
       u.favorite_genre, u.min_rating
FROM ratings AS r
JOIN movies AS m ON m.id = r.movie_id
JOIN users AS u ON u.id = r.user_id
WHERE r.id = ?;

-- name: recommendations
-- 7. Аналог поиска свободного объекта: подходящие ещё не оценённые фильмы.
-- Отменённые и чужие оценки не исключают фильм. Параметры: user_id дважды.
SELECT m.id, m.title, m.genre, m.year, m.rating, m.duration
FROM movies AS m
JOIN users AS u ON u.favorite_genre_search = m.genre_search
WHERE u.id = ? AND m.rating >= u.min_rating
  AND m.id NOT IN (
      SELECT movie_id FROM ratings
      WHERE user_id = ? AND is_cancelled = 0
  )
ORDER BY m.rating DESC, m.id;

-- name: user_detail
-- 8. Проверка существования выбранного зрителя.
SELECT id, name, favorite_genre, min_rating
FROM users
WHERE id = ?;

-- name: movie_count
-- 9. Количество фильмов для главной страницы и статистики.
SELECT COUNT(*) AS total FROM movies;

-- name: rating_count
-- 10. Количество всех оценок, включая отменённые.
SELECT COUNT(*) AS total FROM ratings;

-- name: genre_stats
-- 11. Группировка каталога по жанрам.
SELECT genre, COUNT(*) AS movie_count, ROUND(AVG(rating), 1) AS avg_rating
FROM movies
GROUP BY genre
ORDER BY movie_count DESC, genre;

-- name: movie_rating_stats
-- 12. Активные оценки по фильмам, включая фильмы без оценок (порог 0).
-- Условие в ON не убирает фильмы без оценок; HAVING фильтрует целые группы.
SELECT m.id, m.title, COUNT(r.id) AS rating_count,
       ROUND(AVG(r.score), 1) AS avg_score
FROM movies AS m
LEFT JOIN ratings AS r ON r.movie_id = m.id AND r.is_cancelled = 0
GROUP BY m.id, m.title
HAVING COUNT(r.id) >= ?
ORDER BY rating_count DESC, m.id;

-- name: user_rating_stats
-- 13. Количество активных оценок по зрителям, включая зрителей без оценок.
SELECT u.id, u.name, COUNT(r.id) AS rating_count,
       ROUND(AVG(r.score), 1) AS avg_score
FROM users AS u
LEFT JOIN ratings AS r ON r.user_id = u.id AND r.is_cancelled = 0
GROUP BY u.id, u.name
ORDER BY rating_count DESC, u.id;

-- name: active_rating_count
-- 14. Число активных оценок.
SELECT COUNT(*) AS total FROM ratings WHERE is_cancelled = 0;

-- name: genre_list
-- 15. Жанры полного каталога для GET-формы поиска.
SELECT DISTINCT genre FROM movies ORDER BY genre;
