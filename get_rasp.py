import json
import re
from datetime import datetime, timedelta
import requests


# def load_schedule_data():
#     """Загрузка данных расписания из JS файла"""
#     try:
#         with open("schedule.js", "r", encoding="utf-8-sig") as f:
#             content = f.read()

#         if content.startswith("\ufeff"):
#             content = content[1:]

#         match = re.search(r"var\s+NIKA\s*=\s*({.*?});", content, re.DOTALL)

#         if not match:
#             match = re.search(r"NIKA\s*=\s*({.*?});", content, re.DOTALL)

#         if not match:
#             return None

#         json_str = match.group(1)
#         json_str = re.sub(
#             r"([{,]\s*)([a-zA-Z_][a-zA-Z0-9_]*)(\s*:)", r'\1"\2"\3', json_str
#         )
#         json_str = json_str.replace("'", '"')

#         return json.loads(json_str)

#     except Exception as e:
#         print(f"Ошибка загрузки данных: {e}")
        #return None


def get_schedule_for_date(data, class_name="7а", target_date=None):
    """Получить расписание на конкретную дату"""
    #print(type(data))
    if target_date is None:
        target_date = datetime.now()

    #data = load_schedule_data()
    if not data:
        return {"error": "Не удалось загрузить данные расписания"}

    # Находим код класса
    class_code = None
    for code, name in data["CLASSES"].items():
        if name == class_name:
            class_code = code
            break

    if not class_code:
        return {"error": f"Класс {class_name} не найден"}

    period_id = list(data["PERIODS"].keys())[0]

    if class_code not in data["CLASS_SCHEDULE"][period_id]:
        return {"error": f"Расписание для класса {class_name} не найдено"}

    # Определяем день недели (1-пн, 5-пт)
    target_weekday = target_date.weekday() + 1
    if target_weekday > 5:  # Суббота и воскресенье
        return {
            "date": target_date.strftime("%d.%m.%Y"),
            "day_name": data["DAY_NAMES"][target_date.weekday()],
            "lessons": [],
            "is_weekend": True,
        }

    current_date = target_date.strftime("%d.%m.%Y")

    # Получаем основное расписание
    base_schedule = data["CLASS_SCHEDULE"][period_id][class_code]

    # Получаем изменения
    exchanges = data.get("CLASS_EXCHANGE", {}).get(class_code, {})
    date_exchanges = exchanges.get(current_date, {})

    # Собираем уроки на указанную дату
    lessons = []
    day_lessons = {}

    for key, lesson_data in base_schedule.items():
        if len(key) >= 2:
            try:
                lesson_day_num = int(key[0])
                if lesson_day_num == target_weekday:
                    lesson_num = int(key[1:])
                    day_lessons[lesson_num] = lesson_data
            except ValueError:
                continue

    # Применяем изменения
    for lesson_num, exchange_data in date_exchanges.items():
        try:
            lesson_num = int(lesson_num)
            if exchange_data.get("s") == "F":  # Урок отменен
                day_lessons[lesson_num] = {"s": ["F"], "canceled": True}
            else:  # Замена урока
                day_lessons[lesson_num] = exchange_data
        except ValueError:
            continue

    # Форматируем уроки
    for lesson_num in sorted(day_lessons.keys()):
        lesson_data = day_lessons[lesson_num]
        time_slot = data["LESSON_TIMES"].get(str(lesson_num), ["?", "?"])

        subjects = lesson_data.get("s", [])
        teachers = lesson_data.get("t", [])
        rooms = lesson_data.get("r", [])

        if isinstance(subjects, str):
            subjects = [subjects]
        if isinstance(teachers, str):
            teachers = [teachers]
        if isinstance(rooms, str):
            rooms = [rooms]

        lesson_info = []
        for i in range(len(subjects)):
            if subjects[i] == "F":
                subject_name = "ОТМЕНЕН"
                teacher_name = ""
                room_name = ""
            else:
                subject_name = data["SUBJECTS"].get(subjects[i], subjects[i])
                teacher_name = (
                    data["TEACHERS"].get(teachers[i], teachers[i])
                    if i < len(teachers) and teachers[i]
                    else ""
                )
                room_name = (
                    data["ROOMS"].get(rooms[i], rooms[i])
                    if i < len(rooms) and rooms[i]
                    else ""
                )

            lesson_info.append(
                {
                    "subject": subject_name,
                    "teacher": teacher_name,
                    "room": room_name,
                    "is_canceled": subjects[i] == "F",
                }
            )

        lessons.append(
            {
                "number": lesson_num,
                "time_start": time_slot[0],
                "time_end": time_slot[1],
                "items": lesson_info,
            }
        )
    return {
        "date": current_date,
        "day_name": data["DAY_NAMES"][target_date.weekday()],
        "lessons": lessons,
        "has_changes": current_date in exchanges,
    }


def get_week_schedule(dannie:dict,class_name="7а", start_date=None) -> list:
    """Получить расписание на неделю"""
    if start_date is None:
        start_date = datetime.now()

    start_of_week = start_date - timedelta(days=start_date.weekday())
    week_dates = [start_of_week + timedelta(days=i) for i in range(5)]

    week_schedule = []
    for date in week_dates:
        day_schedule = get_schedule_for_date(dannie,class_name, date)
        week_schedule.append(day_schedule)

    return week_schedule


def find_subject_in_week(data:dict,class_name="7а", subject_query=""):
    """Найти предмет в расписании на неделю"""
    week_schedule = get_week_schedule(data,class_name)
    #print(week_schedule)
    results = []

    # Словарь для нормализации названий предметов
    subject_aliases = {
        "физра": "физическая культура",
        "физ-ра": "физическая культура",
        "физкультура": "физическая культура",
        "мат": "математика",
        "матеша": "математика",
        "алг": "алгебра",
        "геом": "геометрия",
        "рус": "русский язык",
        "литра": "литература",
        "инф": "информатика",
        "хим": "химия",
        "физика": "физика",
        "биол": "биология",
        "ист": "история",
        "общ": "обществознание",
        "геог": "география",
        "англ": "иностранный",
        "муз": "музыка",
        "изо": "ИЗО",
        "труд": "труд",
        "техн": "труд",
        "обж": "обж",
    }

    normalized_query = subject_query.lower().strip()
    normalized_query = subject_aliases.get(normalized_query, normalized_query)
    for day_schedule in week_schedule:
        if "error" in day_schedule or day_schedule.get("is_weekend", False):
            continue
        #print(day_schedule)
        for lesson in day_schedule["lessons"]:
            #print(lesson)
            for item in lesson["items"]:
                if item["is_canceled"]:
                    continue

                subject_lower = item["subject"].lower()
                if normalized_query.lower() in subject_lower or any(
                    word in subject_lower for word in normalized_query.split()
                ):
                    print(item["subject"])
                    try:
                        if item["subject"] == results[-1].get('subject').split()[0] and lesson['number'] == results[-1].get('lesson_number'):
                            print("skip")
                            results[-1]['teacher'] += ", " + item["teacher"]
                            continue
                        else:
                            print(item["subject"], results[-1].get('subject').split()[0], lesson['number'], results[-1].get('lesson_number'))
                    except IndexError:
                        print("ошибка")
                    results.append(
                        {
                            "day_name": day_schedule["day_name"],
                            "date": day_schedule["date"],
                            "lesson_number": lesson["number"],
                            #"time_start": lesson["time_start"],
                            #"time_end": lesson["time_end"],
                            "subject": (item["subject"] if item['subject'] != 'ИЗО' else "изо <[i z oo]>")+ " sil <[300]>",
                            "teacher": item["teacher"],
                            "room": item["room"],
                        }
                    )

    return results


def format_subject_search_results(results, subject_query):
    """Форматировать результаты поиска предмета"""
    if not results:
        return f"Предмет {subject_query} не найден в расписании на эту неделю."
    print(f"{results=}")
    lines = [f"📚 Предмет {results[0]['subject']} будет:"]
    #print(f"{results=}")
    for result in results:
        print(result)
        if type(result) == list:
            print(f"{result=}")
            lss = result['lessons'][0]
            line = (
                f"• {result['day_name']} ({result['date']}), {lss.get('number')} урок"
            )

            if lss.get('room'):
                line += f", кабинет {lss.get('room')}"
            if lss.get('teacher'):
                line += f", {' '.join( lss.get('teacher').split()[1:])}"

            lines.append(line)
        else:
                line = (
                    f"• {result['day_name']} ({result['date']}), {result['lesson_number']} урок {result['teacher']}"
                )
                lines.append(line)

    return "\n".join(lines)


def format_schedule_for_alice(schedule_data, period="today"):
    """Форматируем расписание для ответа Алисе"""

    if "error" in schedule_data:
        return schedule_data["error"]

    if isinstance(schedule_data, list):  # Недельное расписание
        return format_week_schedule_for_alice(schedule_data)

    # Расписание на один день
    if schedule_data.get("is_weekend", False):
        date_str = schedule_data["date"]
        day_name = schedule_data["day_name"]
        return f"{day_name} {date_str} - выходной день. Уроков нет."

    date_str = schedule_data["date"]
    day_name = schedule_data["day_name"]
    lessons = schedule_data["lessons"]

    if not lessons:
        return f"{day_name} {date_str} - уроков нет."

    # Формируем ответ
    lines = [f"{day_name} {date_str}:"]

    for lesson in lessons:
        #time_str = f"{lesson['time_start']}-{lesson['time_end']}"
        lesson_lines = []
        print(lesson)
        prev = []
        for item in lesson["items"]:
            if item["is_canceled"]:
                lesson_lines.append("ОТМЕНЕН")
            else:
                if prev == [item['subject'], lesson['number']]:
                    lesson_lines.append(f", {item['teacher']} , {item['room']}")
                    continue
                parts = [item["subject"]+","]

                if item["teacher"]:
                    parts.append(" ".join(item["teacher"].split()[1:]))
                if item["room"]:
                    parts.append(f", кабинет {item['room']}")
                lesson_lines.append(" - ".join(parts))
            prev = [item['subject'], lesson['number']]
        lines.append(f"{lesson['number']}. {'; '.join(lesson_lines)}")

    # Добавляем отметку об изменениях
    if schedule_data.get("has_changes", False):
        lines.append("\nЕсть изменения в расписании")

    return "\n".join(lines)


def format_week_schedule_for_alice(week_schedule):
    """Форматируем недельное расписание для Алисы с уроками"""
    lines = ["Расписание на неделю:"]
    
    for day_schedule in week_schedule:
        prev = []
        if "error" in day_schedule:
            continue

        if day_schedule.get("is_weekend", False):
            lines.append(
                f"{day_schedule['day_name']} {day_schedule['date']} - выходной"
            )
            continue

        lines.append(f"{day_schedule['day_name']}:")

        if not day_schedule["lessons"]:
            lines.append("  Нет уроков")
        else:
            for lesson in day_schedule["lessons"]:
                
                #time_str = f"{lesson['time_start']}-{lesson['time_end']}"
                subjects = []
                #print(lesson)

                try:
                    print(prev[0], lesson["items"][0]["subject"],prev[1],lesson["number"])
                    if prev[0] == lesson["items"][0]["subject"] and prev[1] == lesson["number"]:
                        print("skip")
                        continue
                except IndexError:
                        print("ошибка")
                for item in lesson["items"]:
                    if item["is_canceled"]:
                        subjects.append("❌ ОТМЕНЕН")
                    else:
                        subjects.append(item["subject"])
                    prev = [item["subject"], lesson["number"]]
                lines.append(f"  {lesson['number']}.{subjects[0]}")

    lines.append(
        "\nМожете спросить: 'Когда будет физика?' или 'В какой день алгебра?'"
    )
    return "\n".join(lines)


def get_tomorrow_schedule(data,class_name="7а"):
    """Расписание на завтра"""
    tomorrow = datetime.now() + timedelta(days=1)
    return get_schedule_for_date(data,class_name, tomorrow)


# Для тестирования
if __name__ == "__main__":
    print("=== СЕГОДНЯ ===")
    today = get_schedule_for_date("7а")
    print(format_schedule_for_alice(today, "today"))

    print("\n=== ЗАВТРА ===")
    tomorrow = get_tomorrow_schedule("7а")
    print(format_schedule_for_alice(tomorrow, "tomorrow"))

    print("\n=== НЕДЕЛЯ ===")
    week = get_week_schedule("7а")
    print(format_schedule_for_alice(week, "week"))

    print("\n=== ПОИСК информатика ===")
    physics_results = find_subject_in_week("7а", "информатика")
    print(format_subject_search_results(physics_results, "информатика"))
