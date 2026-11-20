# Модуль для чтения данных спектра из текстового файла.

"""Чтение спектров из .txt-файла спектрометра.

Формат файла: 9 строк шапки (последняя - "x,capture"), дальше строки
"длина_волны,интенсивность".

Было (Streamlit): read_spectrum(путь) - только файл на диске.
Стало: к нему добавили parse_spectrum(текст), потому что на Android
FilePicker может отдать не путь, а байты (with_data=True).
"""
from pathlib import Path

HEADER_LINES = 9


def parse_spectrum(text: str) :
    """Разбирает текст спектра в список (длина_волны, интенсивность)."""
    data = []
    for line in text.splitlines()[HEADER_LINES:]:
        parts = line.strip().split(",")
        if len(parts) != 2:
            continue
        try:
            data.append((float(parts[0]), float(parts[1])))
        except ValueError:
            continue  # битая строка - пропускаем
    return data


def parse_spectrum_bytes(raw: bytes) :
    """То же, но из байтов (Android: pick_files(with_data=True))."""
    return parse_spectrum(raw.decode("utf-8", errors="ignore"))


def read_spectrum(filename): 
    """Читает спектр с диска. Пустой список, если файла нет."""
    path = Path(filename)
    if not path.exists():
        print(f"Ошибка: файл {path} не найден")
        return []
    return parse_spectrum(path.read_text(encoding="utf-8", errors="ignore"))
