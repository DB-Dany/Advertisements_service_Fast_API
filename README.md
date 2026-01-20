# Advertisements Service на FastAPI

REST API сервис объявлений купли/продажи на FastAPI. Данные хранятся в PostgreSQL.
Авторизация/аутентификация не требуется.

## Поля объявления
- заголовок (title)
- описание (description)
- цена (price)
- автор (author)
- дата создания (created_at)

## Эндпоинты
- Создание: `POST /advertisement`
- Обновление: `PATCH /advertisement/{advertisement_id}`
- Удаление: `DELETE /advertisement/{advertisement_id}`
- Получение по id: `GET /advertisement/{advertisement_id}`
- Поиск по полям: `GET /advertisement?{query_string}`