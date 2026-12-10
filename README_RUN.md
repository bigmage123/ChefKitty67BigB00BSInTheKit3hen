# Запуск проекта ChefKitty

## Требования
- Python **3.12**
- Установленный `pip` (или `uv` по желанию)
- Node.js **22** или новее и npm

## Быстрый запуск на Windows
Сначала установите зависимости (достаточно сделать один раз):

```powershell
cd backend
uv sync
cd ..\frontend
npm ci
cd ..
```

Запустите оба приложения из корня репозитория:

```powershell
powershell -ExecutionPolicy Bypass -File .\run-local.ps1
```

Скрипт откроет отдельные окна backend и frontend. При первом запуске, если `backend/.env` отсутствует, он создаст локальную конфигурацию с SQLite и случайными ключами авторизации. Уже существующий `backend/.env` скрипт не меняет. Откройте http://localhost:5173; Swagger API доступен на http://localhost:8000/docs.

Чтобы локально использовать PostgreSQL/Aiven или другие настройки, укажите их в `backend/.env` до запуска скрипта.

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
APP_CONFIG__EMAIL__VERIFICATION_URL=http://localhost:5173/verify-email
APP_CONFIG__EMAIL__RESET_PASSWORD_URL=http://localhost:5173/reset-password
```

При успешной регистрации автоматически отправляется письмо с токеном подтверждения. До подтверждения email вход через `/api/auth/login` запрещён.

### Использование PostgreSQL (опционально)
Замените строку подключения, например:
```dotenv
APP_CONFIG__DB__URL=postgresql+asyncpg://user:password@localhost:5432/elijahapi
```