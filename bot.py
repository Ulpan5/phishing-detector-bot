import asyncio
import os
import re
from urllib.parse import urlparse

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")

# ---------------------------------------------------------------
# 1. ОПРЕДЕЛЕНИЕ ЯЗЫКА (kk / ru / en)
# Бот отвечает на том языке, на котором написано сообщение.
# ---------------------------------------------------------------
KK_LETTERS = set("әғқңөұүһіӘҒҚҢӨҰҮҺІ")


def detect_lang(text: str) -> str:
    if any(ch in KK_LETTERS for ch in text):
        return "kk"
    cyr = len(re.findall(r"[а-яёА-ЯЁ]", text))
    lat = len(re.findall(r"[a-zA-Z]", text))
    if cyr > lat:
        return "ru"
    return "en"


# ---------------------------------------------------------------
# 2. МОДЕЛЬ
# Пока модели нет, работает заглушка по ключевым словам трёх языков.
# Когда ML-инженер пришлёт model.pkl, положи его рядом с bot.py:
# бот подхватит его сам. Модель должна быть sklearn Pipeline
# (TF-IDF + классификатор) с predict_proba, классы 0 = безопасно,
# 1 = фишинг. Если формат другой, меняй только функцию predict().
# ---------------------------------------------------------------
MODEL = None
if os.path.exists("model.pkl"):
    import joblib

    MODEL = joblib.load("model.pkl")

STUB_WORDS = [
    # русский
    "заблокирован", "код из смс", "выигрыш", "выиграли", "срочно",
    "перейдите по ссылке", "подтвердите", "пароль", "карта",
    # қазақша
    "бұғатталды", "жеңіп", "шұғыл", "сілтеме", "растаңыз", "құпиясөз",
    # english
    "blocked", "sms code", "you won", "urgent", "click the link",
    "verify your", "password", "suspended", "kaspi",
]


def predict(text: str) -> tuple[int, float]:
    """Возвращает (метка, вероятность фишинга). 1 = фишинг, 0 = безопасно."""
    if MODEL is None:
        hits = sum(w in text.lower() for w in STUB_WORDS)
        prob = min(0.15 + 0.25 * hits, 0.97)
        return int(prob >= 0.5), prob
    prob = float(MODEL.predict_proba([text])[0][1])
    return int(prob >= 0.5), prob


# ---------------------------------------------------------------
# 3. ТЕКСТЫ НА ТРЁХ ЯЗЫКАХ
# ---------------------------------------------------------------
T = {
    "ru": {
        "help": ("Перешли мне подозрительное сообщение или SMS, и я проверю, "
                 "не фишинг ли это.\n\nПонимаю русский, казахский и английский. "
                 "Сообщения не сохраняю."),
        "hi": "👋 Привет! Я бот для обнаружения фишинга.",
        "phish": "⚠️ Похоже на фишинг ({p})",
        "link_bad": "🟡 Текст выглядит нормально ({p}), но со ссылкой есть проблемы",
        "safe": "✅ Скорее всего безопасно ({p})",
        "links_title": "🔗 Что не так со ссылками:",
        "advice": "Не переходите по ссылкам и не сообщайте коды из SMS и данные карты.",
        "w_short": "сокращённая ссылка ({h}): не видно, куда она ведёт",
        "w_ip": "ссылка ведёт на IP-адрес вместо сайта ({h})",
        "w_idn": "подозрительный домен с похожими символами ({h})",
        "w_tld": "необычная доменная зона ({h})",
        "w_brand": "имитация сайта {r}: настоящий адрес {r}, а здесь {h}",
        "w_http": "нет защищённого соединения (https) у {h}",
    },
    "kk": {
        "help": ("Маған күдікті хабарламаны немесе SMS-ті жібер, мен оның "
                 "фишинг екенін тексеремін.\n\nҚазақ, орыс және ағылшын тілдерін "
                 "түсінемін. Хабарламаларды сақтамаймын."),
        "hi": "👋 Сәлем! Мен фишингті анықтайтын ботпын.",
        "phish": "⚠️ Фишингке ұқсайды ({p})",
        "link_bad": "🟡 Мәтін қалыпты көрінеді ({p}), бірақ сілтемеде мәселе бар",
        "safe": "✅ Қауіпсіз болуы мүмкін ({p})",
        "links_title": "🔗 Сілтемелердегі күмәнді жайттар:",
        "advice": "Сілтемелерді ашпаңыз, SMS кодтарын және карта деректерін айтпаңыз.",
        "w_short": "қысқартылған сілтеме ({h}): қайда апаратыны көрінбейді",
        "w_ip": "сілтеме сайттың орнына IP-мекенжайға апарады ({h})",
        "w_idn": "ұқсас таңбалары бар күмәнді домен ({h})",
        "w_tld": "әдеттен тыс домен аймағы ({h})",
        "w_brand": "{r} сайтына еліктеу: шын мекенжайы {r}, ал мында {h}",
        "w_http": "{h} сайтында қауіпсіз байланыс (https) жоқ",
    },
    "en": {
        "help": ("Forward me a suspicious message or SMS and I will check whether "
                 "it is phishing.\n\nI understand English, Russian and Kazakh. "
                 "I do not store your messages."),
        "hi": "👋 Hi! I am a phishing detection bot.",
        "phish": "⚠️ Looks like phishing ({p})",
        "link_bad": "🟡 The text looks fine ({p}), but the link is suspicious",
        "safe": "✅ Most likely safe ({p})",
        "links_title": "🔗 What is wrong with the links:",
        "advice": "Do not open the links and do not share SMS codes or card details.",
        "w_short": "shortened link ({h}): you cannot see where it leads",
        "w_ip": "link points to an IP address instead of a website ({h})",
        "w_idn": "suspicious domain with look-alike characters ({h})",
        "w_tld": "unusual domain zone ({h})",
        "w_brand": "imitates {r}: the real address is {r}, but this is {h}",
        "w_http": "no secure connection (https) on {h}",
    },
}

# ---------------------------------------------------------------
# 4. ПРОВЕРКА ССЫЛОК (правила, без датасета, язык не важен)
# ---------------------------------------------------------------
SHORT_LIST = ["bit.ly", "tinyurl.com", "cutt.ly", "clck.ru", "is.gd",
              "goo.gl", "t.co", "rebrand.ly", "ow.ly"]
SHORTENERS = set(SHORT_LIST)
URL_RE = re.compile(
    r"(https?://[^\s]+|www\.[^\s]+|(?:" + "|".join(re.escape(s) for s in SHORT_LIST) + r")/[^\s]+)",
    re.IGNORECASE,
)
BRANDS = {"kaspi": "kaspi.kz", "halyk": "halykbank.kz", "egov": "egov.kz",
          "freedom": "ffin.kz", "jusan": "jusan.kz"}
BAD_TLDS = (".xyz", ".top", ".click", ".icu", ".tk", ".ml", ".cf", ".gq")


def check_links(text: str, lang: str) -> list[str]:
    t = T[lang]
    warnings = []
    for raw in URL_RE.findall(text):
        url = raw if raw.startswith("http") else "http://" + raw
        host = (urlparse(url).hostname or "").lower()
        if not host:
            continue
        if host in SHORTENERS:
            warnings.append(t["w_short"].format(h=host))
        if re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", host):
            warnings.append(t["w_ip"].format(h=host))
        if host.startswith("xn--") or ".xn--" in host:
            warnings.append(t["w_idn"].format(h=host))
        if host.endswith(BAD_TLDS):
            warnings.append(t["w_tld"].format(h=host))
        for brand, real in BRANDS.items():
            if brand in host and not (host == real or host.endswith("." + real)):
                warnings.append(t["w_brand"].format(r=real, h=host))
        if not url.startswith("https://"):
            warnings.append(t["w_http"].format(h=host))
    return list(dict.fromkeys(warnings))


# ---------------------------------------------------------------
# 5. БОТ
# ---------------------------------------------------------------
dp = Dispatcher()


@dp.message(Command("start"))
async def start(message: Message):
    # приветствие сразу на трёх языках
    await message.answer("\n\n".join(f"{T[l]['hi']}\n{T[l]['help']}" for l in ("kk", "ru", "en")))


@dp.message(Command("help"))
async def help_cmd(message: Message):
    await message.answer("\n\n".join(T[l]["help"] for l in ("kk", "ru", "en")))


@dp.message(F.text)
async def analyze(message: Message):
    text = message.text
    lang = detect_lang(text)
    t = T[lang]
    label, prob = predict(text)
    links = check_links(text, lang)

    if label == 1:
        verdict = t["phish"].format(p=f"{prob:.0%}")
    elif links:
        verdict = t["link_bad"].format(p=f"{1 - prob:.0%}")
    else:
        verdict = t["safe"].format(p=f"{1 - prob:.0%}")

    parts = [verdict]
    if links:
        parts.append("\n" + t["links_title"] + "\n" + "\n".join(f"• {w}" for w in links))
    if label == 1 or links:
        parts.append("\n" + t["advice"])
    await message.answer("\n".join(parts))


async def main():
    if not TOKEN:
        raise SystemExit("Нет BOT_TOKEN. Создай файл .env (см. .env.example)")
    bot = Bot(TOKEN)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
