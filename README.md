# Telegram AI Pet Bot

Пет-проект Telegram-бота с командами для общения, шуток, историй, GIF и погоды.

## Возможности

- `/start` — приветствие
- `/help` — список команд
- `/gif` — поиск GIF по запросу
- `/random_gif` — случайная GIF
- `/weather` — погода по городу
- `/joke` — шутка через LLM
- `/short_story` — короткая история
- `/fact` — факт о персонаже
- `/biography` — краткая биография персонажа

## Быстрый запуск

1. Создай виртуальное окружение:

```bash
python -m venv .venv
```

2. Активируй его.

Windows PowerShell:

```bash
.venv\Scripts\Activate.ps1
```

macOS / Linux:

```bash
source .venv/bin/activate
```

3. Установи зависимости:

```bash
pip install -r requirements.txt
```

4. Создай локальный `.env` из примера:

```bash
cp .env.example .env
```

5. Впиши реальные ключи в `.env`:

```env
TELEGRAM_BOT_TOKEN=...
GIPHY_API_KEY=...
OPENWEATHER_API_KEY=...
OPENAI_API_KEY=...
```

6. Запусти бота:

```bash
python main.py
```

## Безопасность

Файл `.env` и локальный `users.json` не коммитятся в GitHub. В репозиторий добавлен только `.env.example`, чтобы другие разработчики понимали, какие переменные нужны для запуска.

Если токен или API-ключ случайно попал в GitHub, его нужно сразу перевыпустить в сервисе, где он был создан.
