import json
import os
from pathlib import Path
import schedule
import time
import threading
import telebot
import requests
from user_info import UserData
from GPT_connection import LLM
from telebot import types
from dotenv import load_dotenv


load_dotenv()

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
key = os.getenv("GIPHY_API_KEY")
weather_key = os.getenv("OPENWEATHER_API_KEY")

missing_vars = [
    name for name, value in {
        "TELEGRAM_BOT_TOKEN": TOKEN,
        "GIPHY_API_KEY": key,
        "OPENWEATHER_API_KEY": weather_key,
        "OPENAI_API_KEY": os.getenv("OPENAI_API_KEY"),
    }.items()
    if not value
]

if missing_vars:
    raise RuntimeError(f"Missing required environment variables: {', '.join(missing_vars)}")

# Инициализируем бота
bot = telebot.TeleBot(TOKEN)
# Настройка команд, доступных в боте
bot.set_my_commands([
    telebot.types.BotCommand("/start", "main menu"),
    telebot.types.BotCommand("/help", "помощь"),
    telebot.types.BotCommand("/gif", "поиск гифки"),
    telebot.types.BotCommand("/random_gif", "случайная гифка"),
    telebot.types.BotCommand("/weather", "дай погоду"),
    telebot.types.BotCommand("/joke", "пошути немножечко"),
    telebot.types.BotCommand("/short_story", "короткие истории"),
    telebot.types.BotCommand("/fact", "ФАКты"),
    telebot.types.BotCommand("/biography", "Хто я"),
])
# Глобальная переменная для сессии и имя файла базы данных пользователей
session = {}
db_name = Path('users.json')


def ensure_users_db():
    """Создает локальный users.json, если файла еще нет. Этот файл не коммитим."""
    if not db_name.exists():
        db_name.write_text(json.dumps({'users': []}, indent=4), encoding='utf-8')



# Добавление ID пользователя в файл
def add_user_id(user_id):
    """Добавляет ID пользователя в файл для отслеживания."""
    ensure_users_db()
    with open(db_name, 'r+', encoding='utf-8') as file:
        data = json.load(file)
        data.setdefault('users', [])
        if user_id not in data['users']:
            data['users'].append(user_id)
            file.seek(0)
            json.dump(data, file, indent=4)
            file.truncate()


# Инициализация данных пользователя
def initialise_user_from_telegram_user(tg_user):
    """Инициализирует данные пользователя Telegram при первом обращении к боту."""
    global session
    if tg_user.id not in session:
        session[tg_user.id] = UserData(tg_user.id, tg_user.username, tg_user.first_name)
        add_user_id(tg_user.id)


def initialise_user(message):
    """Инициализирует данные пользователя из сообщения Telegram."""
    initialise_user_from_telegram_user(message.from_user)


# Обработка команды /start
@bot.message_handler(commands=['start'])
def start_handler(message):
    """Отвечает на команду /start, приветствуя пользователя."""
    initialise_user(message)
    bot.send_message(message.from_user.id, f"Привет! Как твои дела?")


# Обработка callback-кнопок
@bot.callback_query_handler(func=lambda call: True)
def callback_worker(call):
    """Обрабатывает нажатия на inline-кнопки."""
    if call.data == 'more_jokes':
        initialise_user_from_telegram_user(call.from_user)
        chat = LLM()
        s = chat.predict('придумай очень смешную шутку')
        markup = types.InlineKeyboardMarkup(row_width=1)
        button = types.InlineKeyboardButton(text='Еще шутку', callback_data='more_jokes')
        markup.add(button)
        bot.send_message(call.from_user.id, text=s, reply_markup=markup)


# Обработка команды /help
@bot.message_handler(commands=['help'])
def help_handler(message):
    """Предоставляет информацию о доступных командах."""
    initialise_user(message)
    bot.send_message(message.chat.id,
                     f"/start - начать разговор\n/help - посмотреть команды бота\n/gif - получить гифку для поднятия "
                     f"настроения\n/random_gif - случайная гифка\n/weather - погода "
                     f"\n/joke - шутка\n/short_story - история\n/fact - факт "
                     f"\n/biography - биография персонажа")


# Получение URL гифки по запросу
def get_gif_url(query):
    """Возвращает URL гифки по заданному запросу через API Giphy."""
    global key
    giphy_api_key = key
    url = f'https://api.giphy.com/v1/gifs/search?api_key={giphy_api_key}&q={query}&limit=1'
    response = requests.get(url).json()
    gif_url = response['data'][0]['images']['original']['url']
    return gif_url


# Обработка команды /gif
@bot.message_handler(commands=['gif'])
def text_handler(message):
    """Обрабатывает запрос на поиск конкретной гифки."""
    initialise_user(message)
    global session
    session[message.from_user.id].is_gif_requested = True
    bot.send_message(message.from_user.id, f"Напиши название гифки")


# Получение случайной гифки
def get_random_gif_url():
    """Возвращает URL случайной гифки через API Giphy."""
    global key
    url = f'https://api.giphy.com/v1/gifs/random?api_key={key}'
    response = requests.get(url).json()
    gif_url = response['data']['images']['original']['url']
    return gif_url


# Обработка команды /random_gif
@bot.message_handler(commands=['random_gif'])
def text_handler(message):
    """Отправляет случайную гифку пользователю."""
    initialise_user(message)
    gif_url = get_random_gif_url()
    bot.send_animation(message.chat.id, gif_url)


# Получение погоды
def get_weather(city_name):
    """Возвращает данные о погоде для указанного города через API OpenWeatherMap."""
    global weather_key
    base_url = "http://api.openweathermap.org/data/2.5/weather"

    params = {
        'q': city_name,
        'appid': weather_key,
        'units': 'metric'
    }

    response = requests.get(base_url, params=params)
    weather_data = response.json()
    weather = {
        'city': weather_data['name'],
        'temperature': weather_data['main']['temp'],
        'description': weather_data['weather'][0]['description'],
        'humidity': weather_data['main']['humidity'],
        'wind': weather_data['wind']['speed']
    }
    return weather


# Обработка команды /weather
@bot.message_handler(commands=['weather'])
def text_handler(message):
    """Запрашивает у пользователя название города для получения погоды."""
    initialise_user(message)
    global session
    bot.send_message(message.chat.id, 'Где вы хотите узнать погоду?')
    session[message.from_user.id].is_weather_requested = True


# Обработка команды /joke
@bot.message_handler(commands=['joke'])
def text_handler(message):
    """Отправляет пользователю шутку. OpenAI API"""
    initialise_user(message)
    chat = LLM()
    s = chat.predict('придумай очень смешную шутку')
    markup = types.InlineKeyboardMarkup(row_width=1)
    button = types.InlineKeyboardButton(text='Еще шутку', callback_data='more_jokes')
    markup.add(button)
    bot.send_message(message.from_user.id, text=s, reply_markup=markup)


# Обработка команды /short_story
@bot.message_handler(commands=['short_story'])
def text_handler(message):
    """Рассказывает короткую историю связанную с персонажем. OpenAI API"""
    initialise_user(message)
    chat = LLM()
    s = chat.predict('придумай интересную историю связанную с твоим персонажем')
    bot.send_message(message.from_user.id, text=s)


# Обработка команды /fact
@bot.message_handler(commands=['fact'])
def text_handler(message):
    """Сообщает интересный факт о персонаже. OpenAI API"""
    initialise_user(message)
    chat = LLM()
    s = chat.predict('расскажи один очень интересный факт о своем персонаже')
    bot.send_message(message.from_user.id, text=s)


# Обработка команды /biography
@bot.message_handler(commands=['biography'])
def text_handler(message):
    """Рассказывает краткую биографию. OpenAI API"""
    initialise_user(message)
    chat = LLM()
    s = chat.predict('расскажи о себе в 5-7 предложениях')
    bot.send_message(message.from_user.id, text=s)


# Обработка текстовых сообщений
@bot.message_handler(content_types=['text'])
def start_handler(message):
    """Обрабатывает текстовые сообщения, в том числе запросы на гифки и погоду."""
    initialise_user(message)
    global session
    user = session[message.from_user.id]
    if user.is_gif_requested:
        gif_url = get_gif_url(message.text)
        bot.send_animation(message.chat.id, gif_url)
        user.is_gif_requested = False
    elif user.is_weather_requested:
        weather = get_weather(message.text)
        answer = f"Погода в {weather['city']}\nТемпература: {weather['temperature']}\nВлажность: " \
                 f"{weather['humidity']}\nВетер: {weather['wind']} "
        bot.send_message(user.id, answer)
        user.is_weather_requested = False
    else:
        chat = LLM()
        s = chat.predict(message.text)
        bot.send_message(message.from_user.id, text=s)


# Отправка случайной гифки всем пользователям
def send_random_gif_to_all_users():
    """Отправляет случайную гифку всем зарегистрированным пользователям."""
    global key
    gif_url = get_random_gif_url()
    ensure_users_db()
    with open(db_name, 'r+', encoding='utf-8') as f:
        users = json.loads(f.read())
        for user_id in users.get('users', []):
            bot.send_animation(chat_id=user_id, animation=gif_url)


# Запуск планировщика для выполнения задач по расписанию
def run_scheduler():
    """Запускает планировщик для автоматической отправки гифок."""
    schedule.every().wednesday.do(send_random_gif_to_all_users)

    while True:
        schedule.run_pending()
        time.sleep(1)


# Запуск планировщика в отдельном потоке
thread = threading.Thread(target=run_scheduler)
thread.start()

# Зацикливаем нашего бота, чтобы он всё обрабатывал
bot.polling(none_stop=True, interval=0)
