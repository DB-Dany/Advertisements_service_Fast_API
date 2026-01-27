# Advertisements Service

Сервис объявлений на FastAPI. Реализованы пользователи, группы (user/admin), login с JWT (48 часов),
и разграничение прав (401/403) согласно ТЗ.

## Эндпоинты

### Auth
- POST `/login` -> возвращает `{ "token": "..." }`  
  Если логин/пароль неверные -> 401

### Users
- GET `/user` (admin only) — список пользователей
- GET `/user/{user_id}` (public) — получить пользователя по id
- POST `/user` (public) — создать пользователя  
  Создать `admin` можно только будучи `admin` (иначе 403)
- PATCH `/user/{user_id}` — user: только себя, admin: любого
- DELETE `/user/{user_id}` — user: только себя, admin: любого

### Advertisements
- POST `/advertisement` — только авторизованный user/admin
- PATCH `/advertisement/{id}` — владелец или admin
- DELETE `/advertisement/{id}` — владелец или admin
- GET `/advertisement/{id}` — public
- GET `/advertisement?...` — public (поиск по полям)

## Права доступа

**Неавторизованный**
- POST /user
- GET /user/{id}
- GET /advertisement/{id}
- GET /advertisement?...

**Авторизованный user**
- всё выше
- PATCH/DELETE себя
- POST объявления
- PATCH/DELETE только свои объявления

**Авторизованный admin**
- любые действия с любыми сущностями

Если прав недостаточно -> 403.