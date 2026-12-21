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

def clean_spectrum(points):
    result = []
    for x,y in points:
        if result and x<result[-1][0]:
            break
        result.append((x,y))
    return result

def smooth_spectrum(points, window=5):
    if window<=1 or len(points)<window:
        return points
    half = window//2
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    result = []
    for i in range(len(points)):
        left = max(0,i-half)
        right = min(len(points),1+half+i)
        segment = ys[left : right]
        result.append((xs[i], sum(segment) / len(segment)))
    return result

def prepare_spectrum(points, window=5):
    return smooth_spectrum(clean_spectrum(points), window)




