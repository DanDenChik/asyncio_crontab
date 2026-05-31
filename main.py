import aiohttp
import asyncio
import os
from aiohttp import ClientTimeout
from dotenv import load_dotenv

# fixme унесли в settings.py и использовать pydantic-settings
load_dotenv()
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "TOKEN_NOT_SET")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "CHAT_ID_NOT_SET")
URLS_FILE = os.path.join(os.path.dirname(__file__), "urls.txt")


# fixme функцию можно обозначить protected добавив _ в имя
# fixme давай функция будет возвращать bool на доступность урла, а отчёт будет готовиться в main только?
async def check_url(session: aiohttp.ClientSession, url: str) -> str:
    """Проверяет доступность одной ссылки."""
    try:
        # timeout 10 секунд, чтобы скрипт не завис намертво
        timeout = ClientTimeout(total=10)
        async with session.get(url, timeout=timeout) as response:
            if response.status == 200:
                return f"✅ {url}: 200"
            return f"❌ {url}: {response.status}"
    except Exception as e:
        return f"💥 {url}: Error ({type(e).__name__})"


# fixme функцию можно обозначить protected добавив _ в имя
async def send_telegram_report(session: aiohttp.ClientSession, text: str) -> None:
    """Отправляет итоговый отчет в Телеграм."""
    api_url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {"chat_id": CHAT_ID, "text": text, "parse_mode": "HTML"}
    try:
        async with session.post(api_url, json=payload) as response:
            if response.status != 200:
                print(f"Failed to send TG message: {await response.text()}")
    except Exception as e:
        print(f"Telegram sending error: {e}")


# fixme меин должен быть на самом верху
async def main() -> None:
    if not os.path.exists(URLS_FILE):
        # fixme логи пишутся через logging. Принт в проде не используется.
        print(f"Error: {URLS_FILE} not found.")
        return

    # fixme двойные кавычки для строк мы не используем без нужды, юзай одинарные
    with open(URLS_FILE, "r", encoding="utf-8") as f:
        # fixme для кастомного формата файла урлов нужен пример в ридми/репе
        urls = [line.strip() for line in f if line.strip() and not line.startswith("#")]

    if not urls:
        print("No URLs to check.")
        return

    # Инициализируем сессию с пулом соединений
    async with aiohttp.ClientSession() as session:
        tasks = [check_url(session, url) for url in urls]
        results = await asyncio.gather(*tasks)

        # Формируем отчет
        report_lines = ["<b>📊 Отчет о проверке ссылок:</b>\n"]
        report_lines.extend(results)
        report = "\n".join(report_lines)

        # Telegram лимит на одно сообщение — 4096 символов.
        # Если 100 ссылок не влезут, можно разбить, но для 100 строк должно хватить.
        await send_telegram_report(session, report[:4000])


if __name__ == "__main__":
    # fixme тут не хватает сетапа логгинга
    # fixme и хочется юнит тестов на все функции
    # fixme и чтобы тесты запускались в github actions
    asyncio.run(main())
