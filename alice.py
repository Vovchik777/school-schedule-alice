from flask import Flask, request, jsonify
from datetime import datetime, timedelta
import json
import re
import os

from main import  update_schedule

app = Flask(__name__)

# Импортируем функции из get_rasp
try:
    from get_rasp import (
        get_schedule_for_date,
        get_week_schedule,
        get_tomorrow_schedule,
        format_schedule_for_alice,
        format_week_schedule_for_alice,
        find_subject_in_week,
        format_subject_search_results,
    )
except ImportError:
    # Заглушки для тестирования
    def get_today_schedule(class_name="7а"):
        return "Расписание временно недоступно"

    def get_weekly_schedule(class_name="7а"):
        return "Расписание временно недоступно"


def extract_date_from_command(command):
    """Извлекаем дату из команды пользователя"""
    command = command.lower()

    today = datetime.now()

    if any(word in command for word in ["сегодня", "сейчас", "уроки сегодня"]):
        return "today", None

    if any(word in command for word in ["завтра", "завтрашний", "уроки завтра"]):
        return "tomorrow", None

    days_mapping = {
        "понедельник": 0,
        "пн": 0,
        "вторник": 1,
        "вт": 1,
        "среда": 2,
        "ср": 2,
        "четверг": 3,
        "чт": 3,
        "пятница": 4,
        "пт": 4,
    }

    for day_name, day_offset in days_mapping.items():
        if day_name in command:
            target_date = (
                today - timedelta(days=today.weekday()) + timedelta(days=day_offset)
            )
            return "day", target_date

    if any(word in command for word in ["недел", "вся недел", "на недел"]):
        return "week", None

    return "today", None


def extract_subject_query(command):
    """Извлекаем запрос на поиск предмета"""
    command = command.lower()

    search_patterns = [
        r"когда будет (.+)",
        r"когда у нас (.+)",
        r"когда (.+)",
        r"в какой день (.+)",
    ]

    for pattern in search_patterns:
        match = re.search(pattern, command)
        if match:
            subject = match.group(1).strip()
            subject = re.sub(r"\?$|\.$|\,$", "", subject)
            return subject

    common_subjects = [
        "математика",
        "алгебра",
        "геометрия",
        "русский",
        "литература",
        "физика",
        "химия",
        "биология",
        "история",
        "обществознание",
        "география",
        "английский",
        "информатика",
        "физра",
        "физкультура",
        "изо"
    ]

    for subject in common_subjects:
        if subject in command and len(command.split()) <= 3:
            return subject

    return None


@app.route("/alice", methods=["POST"])
def handle_alice_request():
    data = request.get_json()
    # return jsonify({}), 200, {'Content-Type': 'application/json'}
    if not data:
        return jsonify(
            {
                "response": {
                    "text": "Ошибка: неверный формат запроса",
                    "end_session": False,
                },
                "version": "1.0",
            }
        )

    request_command = data.get("request", {}).get("command", "").lower().strip()

    if not request_command or any(
        word in request_command for word in ["привет", "запуск", "start", "начать"]
    ):
        response_text = (
            "Привет! Я показываю расписание уроков для 7а класса. "
            "Можете спросить расписание на сегодня, завтра, любой день недели или найти предмет."
        )
    else:
        subject_query = extract_subject_query(request_command)
        dannie = update_schedule()
        if dannie:
            if subject_query:
                try:
                    results = find_subject_in_week(dannie,"7а", subject_query)
                    response_text = format_subject_search_results(results, subject_query)
                except:
                    response_text = f"Поиск предмета '{subject_query}' временно недоступен"
            else:
                period_type, target_date = extract_date_from_command(request_command)

                if period_type == "today":
                    try:
                        schedule_data = get_schedule_for_date(dannie, class_name="7а")
                        response_text = format_schedule_for_alice(schedule_data, "today")
                    except:
                        response_text = "Расписание на сегодня временно недоступно"

                elif period_type == "tomorrow":
                    try:
                        schedule_data = get_tomorrow_schedule(dannie, "7а")
                        response_text = format_schedule_for_alice(schedule_data, "tomorrow")
                    except:
                        response_text = "Расписание на завтра временно недоступно"

                elif period_type == "day" and target_date:
                    try:
                        schedule_data = get_schedule_for_date(dannie,"7а", target_date)
                        response_text = format_schedule_for_alice(schedule_data, "day")
                    except:
                        response_text = "Расписание на этот день временно недоступно"

                elif period_type == "week":
                    try:
                        schedule_data = get_week_schedule(dannie,"7а")
                        response_text = format_schedule_for_alice(schedule_data, "week")
                    except:
                        response_text = "Расписание на неделю временно недоступно"

                else:
                    response_text = (
                        "Не поняла запрос. Скажите 'расписание на сегодня', 'на завтра', "
                        "'на понедельник' или 'когда будет физика'"
                    )
        else:
            response_text = "не получилось загрузить расписание."

    if len(response_text) > 1024:
        response_text = (
            response_text[:1000]
            + "\n...\nСпросите конкретный день для полного расписания."
        )

    return (
        jsonify(
            {
                "response": {
                    "text": response_text,
                    "tts" : response_text,
                    "end_session": False,
                    "buttons": [
                        {"title": "Сегодня", "hide": True},
                        {"title": "Завтра", "hide": True},
                        {"title": "Неделя", "hide": True},
                    ],
                },
                "version": "1.0",
            }
        ),
        200,
        {"Content-Type": "application/json"},
    )



@app.route("/health", methods=["GET"])
def health_check():
    return "OK"


@app.route("/", methods=["GET"])
def index():
    return "Сервер расписания уроков для Алисы работает!"


if __name__ == "__main__":
    #app.run()
    dannie = update_schedule()
    print(format_schedule_for_alice(get_schedule_for_date(dannie)))
    # # #print(dannie)
    # # #exit()
    # print("\n=== ПОИСК информатика ===")
    # physics_results = find_subject_in_week(dannie,"7а", extract_subject_query("когда изо"))
    # print(format_subject_search_results(physics_results, extract_subject_query('когда изо')))
