# Модуль содержит функции для численного сравнения двух спектров.

def compare(data1, data2):
    # Вычисляет среднюю абсолютную разницу между двумя спектрами.
    min_length = min(len(data1), len(data2))
    if min_length == 0:
        return float('inf') # Возвращаем бесконечность, если один из спектров пуст
        
    dif = [abs(data1[i][1] - data2[i][1]) for i in range(min_length)]
    return sum(dif) / min_length

def normalized_spectrum(spectrum, lamp_spectrum):
    normalized = []
    min_length = min(len(spectrum), len(lamp_spectrum))
    for i in range(min_length):
        wave_length = spectrum[i][0]
        spectrum_intensivity = spectrum[i][1]
        lamp_intensivity = lamp_spectrum[i][0]
        transmitance = 0 if lamp_intensivity < 1e-6 else spectrum_intensivity/lamp_intensivity
        normalized.append((wave_length, transmitance))
    return normalized

def top_matches(new_spectrum,etalons,limit=3):
    scores = [
        (name , compare(new_spectrum,spectrum)) for name, spectrum in etalons.items() if spectrum 
    ]
    scores.sort()
    return scores[:limit]
