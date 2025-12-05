# Модуль содержит функции для численного сравнения двух спектров.

import matplotlib.pyplot as plt
from data_etalons import load_all_spectra 
from data_reader import read_spectrum

def compare(data1, data2):
    # Вычисляет среднюю абсолютную разницу между двумя спектрами.
    min_length = min(len(data1), len(data2))
    if min_length == 0:
        return float('inf') # Возвращаем бесконечность, если один из спектров пуст
        
    dif = [abs(data1[i][1] - data2[i][1]) for i in range(min_length)]
    return sum(dif) / min_length

def plot_difference(data1, data2, label1, label2):
    # Строит и сохраняет график разницы интенсивностей двух спектров.
    min_length = min(len(data1), len(data2))
    if min_length == 0:
        print("Невозможно построить график: один из спектров пуст.")
        return

    x1, y1 = zip(*data1[:min_length])
    _, y2 = zip(*data2[:min_length])
    diff = [y1[i] - y2[i] for i in range(min_length)]

    plt.figure(figsize=(10, 5))
    plt.plot(x1, diff, label=f"{label1}-{label2}", color="purple")
    plt.axhline(0, color='black', linestyle='--')
    plt.xlabel("Длина волны (нм)")
    plt.ylabel("Разница интенсивности")
    plt.title(f"Разница между {label1} и {label2}")
    plt.legend()
    plt.grid(True)
    
    filename = f"images/plot_difference_{label1}_{label2}.png"
    plt.savefig(filename)
    print(f"График разницы сохранен в {filename}")


if __name__ == '__main__':
    print("--- Сравнение спектров красок с источником (автоматически) ---")
    lamp_spectrum, color_etalons = load_all_spectra()
    
    if lamp_spectrum and color_etalons:
        # В цикле сравниваем каждый найденный спектр с источником
        for name, spectrum_data in color_etalons.items():
            score = compare(lamp_spectrum, spectrum_data)
            print(f"Lamp vs {name}: {score}")

        print("\n--- Построение графика разницы между 'Red' и 'Green' ---")
        if "Red" in color_etalons and "Green" in color_etalons:
            plot_difference(color_etalons["Red"], color_etalons["Green"], "Red", "Green")
    else:
        print("Не удалось загрузить спектры для демонстрации.")