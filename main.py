
import requests
import re
import json
def get_latest_schedule_url():
    """Автоматически определяет актуальный URL расписания"""

    check_url = "https://raspisanie.nikasoft.ru/check/86510059.html"

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
    }

    try:
        response = requests.get(check_url, headers=headers)
        response.raise_for_status()
        print(response.text)
        # Ищем все JS файлы расписания
        schedule_files = re.findall(
            #r"https://raspisanie.nikasoft.ru/static/public/86510059_\d+\.js",
            r"86510059_\d+\.js",
            response.text,
        )
        print(schedule_files)
        if schedule_files:
            start = "https://raspisanie.nikasoft.ru/static/public/"
            latest_file = sorted(schedule_files)[-1]
            url = start + latest_file
            print(f"Найден актуальный файл: {latest_file}")
            return url
        else:
            print("Файлы расписания не найдены на странице проверки")

    except Exception as e:
        print(f"Ошибка при определении актуального URL: {e}")

    # Запасные варианты
    backup_urls = [
        "https://raspisanie.nikasoft.ru/static/public/86510059_20251015163344.js",
        "https://raspisanie.nikasoft.ru/static/public/86510059_20250919123111.js",
    ]

    for url in backup_urls:
        try:
            response = requests.head(url, headers=headers, timeout=5)
            if response.status_code == 200:
                print(f"Используется запасной URL: {url}")
                return url
        except:
            continue

    print("Все URL недоступны, используем последний известный")
    return backup_urls[0]


def update_schedule():
    url = get_latest_schedule_url()
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        "Accept": "*/*",
        "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
        "Accept-Encoding": "gzip, deflate, br",
        "Referer": "https://raspisanie.nikasoft.ru/",
        "Connection": "keep-alive",
        "Sec-Fetch-Dest": "script",
        "Sec-Fetch-Mode": "no-cors",
        "Sec-Fetch-Site": "same-origin",
    }

    try:
        response = requests.get(url, headers=headers)
        print(f"Status Code: {response.status_code}")

        if response.status_code == 200:
            response.encoding = 'utf-8'
            content = response.text

            if content.startswith("\ufeff"):
                content = content[1:]

            match = re.search(r"var\s+NIKA\s*=\s*({.*?});", content, re.DOTALL)

            if not match:
                match = re.search(r"NIKA\s*=\s*({.*?});", content, re.DOTALL)

            if not match:
                return None

            json_str = match.group(1)
            json_str = re.sub(
                r"([{,]\s*)([a-zA-Z_][a-zA-Z0-9_]*)(\s*:)", r'\1"\2"\3', json_str
            )
            json_str = json_str.replace("'", '"')
            return json.loads(json_str)
    except requests.exceptions.RequestException as e:
        return None
update_schedule()