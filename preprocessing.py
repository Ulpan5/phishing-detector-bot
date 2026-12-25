import re


def clean_text(text):
    """Приводим текст к единому виду. Домены ссылок оставляем: это важный признак."""
    text = str(text).lower()
    text = re.sub(r"(https?://|www\.)", " urltoken ", text)
    text = re.sub(r"\d", "0", text)  # конкретные суммы и даты не важны
    return re.sub(r"\s+", " ", text).strip()
