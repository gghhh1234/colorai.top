# Модуль для автоматической загрузки и визуализации эталонных спектров из папки data.

import os
import shutil
import matplotlib.pyplot as plt
from data_reader import read_spectrum

def load_all_spectra(data_directory="data/"):
    """
    Автоматически сканирует директорию, загружает все спектры.
    Названия эталонов генерируются из имен файлов.
    Например, 'data_фиолетовый.txt' станет ключом 'Фиолетовый'.
    """
    lamp_spectrum = None
    color_etalons = {}
    
    try:
        files = os.listdir(data_directory)
    except FileNotFoundError:
        print(f"Ошибка: Директория '{data_directory}' не найдена.")
        return None, {}

    for filename in files:
        if filename.startswith("data_") and filename.endswith(".txt"):
            if filename == "data_new.txt":
                continue  # Пропускаем временный файл нового спектра
            full_path = os.path.join(data_directory, filename)
            spectrum_data = read_spectrum(full_path)
            # Извлекаем "чистое" имя: 'data_Black.txt' -> 'Black'
            name_part = filename.replace("data_", "").replace(".txt", "")
            if name_part.lower() == "lamp":
                lamp_spectrum = spectrum_data
            else:
                # 'Black' -> 'Black'; 'green' -> 'Green'
                display_name = name_part.capitalize()
                color_etalons[display_name] = spectrum_data
                
    return lamp_spectrum, color_etalons

def get_etalons_dict():
    # Возвращает единый словарь со всеми эталонами, включая источник.
    lamp, colors = load_all_spectra()
    all_etalons = {"Источник": lamp} if lamp else {}
    all_etalons.update(colors)
    return all_etalons

def save_as_etalon(source_file, etalon_name, data_directory="data/"):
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

def plot_etalons(etalons_data):
    plt.figure(figsize=(10, 6))
    for name, data in etalons_data.items():
        if data:
            x, y = zip(*data)
            plt.plot(x, y, label=name)
    plt.xlabel("Длина волны (нм)")
    plt.ylabel("Интенсивность (a.u.)")
    plt.title("База эталонных спектров")
    plt.legend()
    plt.grid(True)
    plt.savefig("images/data_etalons.png")
    print("График эталонов сохранен в images/data_etalons.png")

if __name__ == '__main__':
    all_spectra = get_etalons_dict()
    if all_spectra:
        print("Автоматически загруженные эталоны:", all_spectra.keys())
        plot_etalons(all_spectra)