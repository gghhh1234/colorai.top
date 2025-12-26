# Модуль для чтения данных спектра из текстового файла.

def read_spectrum(filename):
    """
    Читает спектральные данные из текстового файла.
    
    Args:
        filename: путь к файлу со спектром
    
    Returns:
        list: список кортежей (длина_волны, интенсивность)
    """
    data = []
    try:
        with open(filename, "r", encoding='utf-8') as f:
            lines = f.readlines()
        
        # Пропускаем заголовок, который занимает первые 9 строк в файле
        for line in lines[9:]:
            try:
                parts = line.strip().split(',')
                if len(parts) == 2:
                    data.append((float(parts[0]), float(parts[1])))
            except (ValueError, IndexError):
                # Пропускаем строки с некорректным форматом
                continue
                
    except FileNotFoundError:
        print(f"Ошибка: файл {filename} не найден")
        return []
    except Exception as e:
        print(f"Ошибка при чтении файла {filename}: {str(e)}")
        return []
        
    return data