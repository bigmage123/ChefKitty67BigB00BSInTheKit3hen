# Запуск проекта ChefKitty

## Требования
- Python **3.12**
- Установленный `pip` (или `uv` по желанию)

## Быстрый старт
1. Клонируйте репозиторий и перейдите в него:
   ```bash
   git clone https://github.com/lubaaabul/ChefKitty67BigB00BSInTheKit3hen.git
   cd ChefKitty67BigB00BSInTheKit3hen
   ```

2. (Опционально) создайте виртуальное окружение:
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   ```

3. Установите зависимости:
   ```bash
   pip install -e .
   ```
   или через `uv`:
   ```bash
   uv sync
   ```

4. Создайте локальный файл окружения:

   ```powershell
   cd backend
   Copy-Item .env.template .env
   ```

   На Linux/macOS:

   ```bash
   cd backend
   cp .env.template .env
   ```

   Файл `backend/.env` локальный и игнорируется Git через `backend/.gitignore`.
   Не добавляйте его в Git и не отправляйте секреты в pull request.

5. Заполните персональные данные в `backend/.env`:

   ```dotenv
   APP_CONFIG__EMAIL__USERNAME=<SMTP login>
   APP_CONFIG__EMAIL__PASSWORD=<SMTP ключ>
   APP_CONFIG__EMAIL__FROM_EMAIL=<подтвержденный адрес отправителя>
   ```

   Остальные значения можно оставить из `.env.template`. База SQLite создаётся автоматически при запуске.

   Значения из `backend/.env` имеют приоритет над `.env.template`. Поэтому безопасный шаблон можно хранить в репозитории, а приватные значения — только в локальном `.env`.

6. Запустите приложение (команда выполняется из каталога `backend/app`):
   ```bash
   cd app
   python -m uvicorn main:main_app --reload
   ```

7. Откройте документацию API:
   - Swagger UI: http://localhost:8000/docs
   - ReDoc: http://localhost:8000/redoc

### Настройка отправки писем
Для подтверждения email при регистрации настройте SMTP-параметры в `backend/.env`:

```dotenv
APP_CONFIG__EMAIL__ENABLED=True
APP_CONFIG__EMAIL__HOST=smtp.example.com
APP_CONFIG__EMAIL__PORT=587
APP_CONFIG__EMAIL__USERNAME=sender@example.com
APP_CONFIG__EMAIL__PASSWORD=your-password-or-app-password
APP_CONFIG__EMAIL__USE_TLS=True
APP_CONFIG__EMAIL__USE_SSL=False
APP_CONFIG__EMAIL__FROM_EMAIL=sender@example.com
APP_CONFIG__EMAIL__FROM_NAME=ChefKitty
APP_CONFIG__EMAIL__VERIFICATION_URL=http://localhost:8000/api/auth/verify
APP_CONFIG__EMAIL__RESET_PASSWORD_URL=http://localhost:8000/api/auth/reset-password
```

При успешной регистрации автоматически отправляется письмо с токеном подтверждения. До подтверждения email вход через `/api/auth/login` запрещён.

### Использование PostgreSQL (опционально)
Замените строку подключения, например:
```dotenv
APP_CONFIG__DB__URL=postgresql+asyncpg://user:password@localhost:5432/elijahapi
```

## Что происходит при запуске
- Приложение автоматически создаёт таблицы в базе данных при старте.
- База данных SQLite будет создана в файле `./test.db` (если используется значение по умолчанию).

## Полезные команды
- Проверка форматирования кода:
  ```bash
  black --check --target-version py312 .
  ```

> В проекте нет настроенных тестов, поэтому отдельной команды для запуска тестового набора нет.
