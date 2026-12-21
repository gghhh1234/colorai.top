import os
import shutil
from pathlib import Path
from backend.config import DATA_DIR
from backend.data_compare import ReferenceLibrary
from backend.data_reader import read_spectrum

def load_all_spectra(data_directory=None):
    """Читает папку с данными.

    Возвращает (ReferenceLibrary, {имя: спектр}).
    Файлы data_lamp*.txt - источники (по одному на режим съёмки), остальные
    data_<цвет>[_N].txt - эталоны. data_new.txt - рабочий файл, пропускаем.
    """
    directory = Path(data_directory) if data_directory else DATA_DIR
    lamps = ReferenceLibrary()
    if not directory.is_dir():
        return lamps, {}
    color_etalons = {}
    for path in sorted(directory.glob("data_*.txt")):
        if path.name == "data_new.txt":
            continue
        spectrum = read_spectrum(path)
        if not spectrum:
            continue
        name_part = path.stem[len('data_'):]
        if name_part.lower().startswith('lamp'):
            lamps.add(spectrum)
        else:
            color_etalons[name_part.replace('_', ' ').capitalize()] = spectrum
    return lamps, color_etalons

def get_etalons_dict():
    # Возвращает (библиотека ламп, словарь эталонов).
    return load_all_spectra()

def save_as_etalon(source_file, etalon_name, data_directory=None):
    """
    Сохраняет файл спектра в базу эталонов с указанным именем.
    
    Args:
        source_file: путь к исходному файлу спектра
        etalon_name: имя эталона (например, 'red', 'orange')
        data_directory: директория для сохранения
    
    Returns:
        tuple: (success: bool, message: str, filename: str)
    """
    try:
        # Проверяем существование исходного файла
        if not os.path.exists(source_file):
            return False, f"Файл {source_file} не найден", None
        
        # Очищаем имя от недопустимых символов
        safe_name = "".join(c for c in etalon_name if c.isalnum() or c in ('_', '-')).lower()
        if not safe_name:
            return False, "Недопустимое имя эталона", None
        
        data_directory = str(data_directory or DATA_DIR)
        # Формируем имя файла
        target_filename = f"data_{safe_name}.txt"
        target_path = os.path.join(data_directory, target_filename)
        
        # Проверяем, не существует ли уже такой эталон
        if os.path.exists(target_path):
            return False, f"Эталон с именем '{safe_name}' уже существует", None
        
        # Копируем файл
        shutil.copy2(source_file, target_path)
        
        return True, f"Эталон '{safe_name}' успешно сохранен", target_filename
        
    except Exception as e:
        return False, f"Ошибка при сохранении: {str(e)}", None


