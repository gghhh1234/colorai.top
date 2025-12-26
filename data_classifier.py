# Классификатор спектров на основе численной метрики. Находит наиболее похожий эталон из базы.

import matplotlib.pyplot as plt
from data_reader import read_spectrum
from data_compare import compare
from data_etalons import load_all_spectra

def plot_match(new_spectrum, etalon_spectrum, etalon_name):
    # Строит и сохраняет график сравнения нового спектра с лучшим эталоном.
    x_new, y_new = zip(*new_spectrum)
    x_etalon, y_etalon = zip(*etalon_spectrum)
    
    plt.figure(figsize=(10, 6))
    plt.plot(x_new, y_new, label="Новый спектр", color="orange")
    plt.plot(x_etalon, y_etalon, label=f"Эталон ({etalon_name})", color="black", linestyle="--")
    plt.xlabel("Длина волны (нм)")
    plt.ylabel("Интенсивность (a.u.)")
    plt.title(f"Сравнение нового спектра с эталоном ({etalon_name})")
    plt.legend()
    plt.grid(True)
    
    filename = f"images/match_{etalon_name}.png"
    plt.savefig(filename)
    print(f"График сравнения сохранен в {filename}")

def find_closest_match(new_spectrum_data, etalons_data):
    # Находит эталон, наиболее близкий к новому спектру.
    results = {}
    for name, etalon in etalons_data.items():
        results[name] = compare(new_spectrum_data, etalon)
    # Находим ключ (имя) с минимальным значением в словаре результатов
    closest_name = min(results, key=results.get)
    closest_etalon_data = etalons_data[closest_name]
    
    return closest_name, closest_etalon_data, results

# Основной блок для запуска простого классификатора
if __name__ == '__main__':
    # Загружаем только эталоны красок, отбрасывая спектр источника (lamp)
    # Знак '_' используется, чтобы показать, что мы намеренно игнорируем первую возвращаемую переменную
    _, color_etalons = load_all_spectra()
    new_spectrum = read_spectrum("data/data_new.txt")
    
    if new_spectrum and color_etalons:
        closest_name, closest_data, results = find_closest_match(new_spectrum, color_etalons)
        print("Результаты сравнения (чем меньше, тем лучше):", results)
        print("\nНаиболее похожий эталон:", closest_name)
        plot_match(new_spectrum, closest_data, closest_name)
    else:
        print("Не удалось загрузить спектры для анализа. Проверьте наличие файлов в папке data/.")