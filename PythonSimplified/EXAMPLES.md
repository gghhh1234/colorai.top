# 📚 Примеры использования

## Использование модулей программно

### Пример 1: Чтение спектра

```python
from data_reader import read_spectrum

# Чтение спектра из файла
spectrum = read_spectrum("data/data_red.txt")

# Вывод первых 5 точек
for wavelength, intensity in spectrum[:5]:
    print(f"λ={wavelength} нм, I={intensity}")
```

**Вывод:**
```
λ=380.5 нм, I=0.0234
λ=381.0 нм, I=0.0245
λ=381.5 нм, I=0.0256
...
```

---

### Пример 2: Загрузка всех эталонов

```python
from data_etalons import load_all_spectra, get_etalons_dict

# Загрузка с разделением на лампу и краски
lamp, colors = load_all_spectra()
print(f"Найдено эталонов: {len(colors)}")
print(f"Названия: {list(colors.keys())}")

# Или получить все вместе
all_etalons = get_etalons_dict()
print(f"Всего спектров: {len(all_etalons)}")
```

**Вывод:**
```
Найдено эталонов: 7
Названия: ['Red', 'Green', 'Orange', 'Pink', 'Yellow', 'Black']
Всего спектров: 8
```

---

### Пример 3: Сравнение двух спектров

```python
from data_reader import read_spectrum
from data_compare import compare

# Загрузка спектров
spectrum1 = read_spectrum("data/data_red.txt")
spectrum2 = read_spectrum("data/data_orange.txt")

# Вычисление метрики различия
score = compare(spectrum1, spectrum2)
print(f"Разница между спектрами: {score:.4f}")
print(f"Чем меньше значение, тем ближе спектры")
```

**Вывод:**
```
Разница между спектрами: 0.1234
Чем меньше значение, тем ближе спектры
```

---

### Пример 4: Нормализация спектра

```python
from data_reader import read_spectrum
from data_etalons import load_all_spectra
from gemini_ai import normalize_spectrum

# Загрузка данных
lamp, colors = load_all_spectra()
red_spectrum = colors['Red']

# Нормализация
normalized = normalize_spectrum(red_spectrum, lamp)

# Сравнение до и после
print("До нормализации (первые 3 точки):")
for w, i in red_spectrum[:3]:
    print(f"  λ={w:.1f} нм, I={i:.4f}")

print("\nПосле нормализации (первые 3 точки):")
for w, t in normalized[:3]:
    print(f"  λ={w:.1f} нм, T={t:.4f}")
```

**Вывод:**
```
До нормализации (первые 3 точки):
  λ=380.5 нм, I=0.0234
  λ=381.0 нм, I=0.0245
  λ=381.5 нм, I=0.0256

После нормализации (первые 3 точки):
  λ=380.5 нм, T=0.0012
  λ=381.0 нм, T=0.0013
  λ=381.5 нм, T=0.0014
```

---

### Пример 5: Поиск ближайшего эталона

```python
from data_reader import read_spectrum
from data_etalons import load_all_spectra
from data_classifier import find_closest_match

# Загрузка данных
_, colors = load_all_spectra()
new_spectrum = read_spectrum("data/data_new.txt")

# Поиск ближайшего
name, etalon_data, all_scores = find_closest_match(new_spectrum, colors)

print(f"Ближайший эталон: {name}")
print(f"\nВсе результаты:")
for etalon_name, score in sorted(all_scores.items(), key=lambda x: x[1]):
    print(f"  {etalon_name}: {score:.4f}")
```

**Вывод:**
```
Ближайший эталон: Red

Все результаты:
  Red: 0.0234
  Orange: 0.0456
  Pink: 0.0678
  Yellow: 0.0891
  Green: 0.1234
  Black: 0.1567
```

---

### Пример 6: Полный AI-анализ

```python
from gemini_ai import analyze_spectrum
import json

# Выполнение анализа
result = analyze_spectrum()

# Красивый вывод результата
print(json.dumps(result, ensure_ascii=False, indent=2))

# Извлечение ключевой информации
if 'error' not in result:
    decision = result['decision']
    print(f"\n🎨 Определенный цвет: {decision['identified_color']}")
    print(f"📊 Ближайший эталон: {decision['closest_etalon_ru']}")
    print(f"💡 Уверенность: {decision['confidence']}")
    print(f"📝 Объяснение: {decision['explanation']}")
```

**Вывод:**
```json
{
  "top": [
    {"name": "Red", "score": 0.0234},
    {"name": "Orange", "score": 0.0456}
  ],
  "decision": {
    "identified_color": "Красный",
    "identified_hex_code": "#FF0000",
    "file_name_en": "red",
    "closest_etalon": "Red",
    "closest_etalon_ru": "Красный",
    "closest_etalon_hex_code": "#FF0000",
    "confidence": "high",
    "explanation": "Спектр показывает характерный пик..."
  },
  "advice": "Эталон найден с высокой точностью"
}

🎨 Определенный цвет: Красный
📊 Ближайший эталон: Красный
💡 Уверенность: high
📝 Объяснение: Спектр показывает характерный пик...
```

---

### Пример 7: Сохранение нового эталона

```python
from data_etalons import save_as_etalon

# Сохранение файла как эталона
success, message, filename = save_as_etalon(
    source_file="data/data_new.txt",
    etalon_name="purple"
)

if success:
    print(f"✅ {message}")
    print(f"📁 Файл: {filename}")
else:
    print(f"❌ {message}")
```

**Вывод:**
```
✅ Эталон 'purple' успешно сохранен
📁 Файл: data_purple.txt
```

---

### Пример 8: Построение графика

```python
from data_reader import read_spectrum
from data_etalons import load_all_spectra
from gemini_ai import normalize_spectrum
from visualizer import plot_analizer
import matplotlib.pyplot as plt

# Загрузка данных
lamp, colors = load_all_spectra()
new_spectrum = read_spectrum("data/data_new.txt")

# Нормализация
new_normalized = normalize_spectrum(new_spectrum, lamp)
red_normalized = normalize_spectrum(colors['Red'], lamp)

# Построение графика
fig = plot_analizer(new_normalized, "Red", red_normalized)
plt.savefig("comparison.png")
print("График сохранен в comparison.png")
```

---

### Пример 9: Пакетная обработка

```python
import os
from data_reader import read_spectrum
from data_etalons import load_all_spectra
from data_classifier import find_closest_match

# Загрузка эталонов
_, colors = load_all_spectra()

# Обработка всех файлов в папке
test_folder = "test_spectra/"
results = {}

for filename in os.listdir(test_folder):
    if filename.endswith(".txt"):
        filepath = os.path.join(test_folder, filename)
        spectrum = read_spectrum(filepath)
        
        if spectrum:
            name, _, scores = find_closest_match(spectrum, colors)
            results[filename] = {
                'closest': name,
                'score': scores[name]
            }

# Вывод результатов
print("Результаты пакетной обработки:")
for file, result in results.items():
    print(f"{file}: {result['closest']} (score: {result['score']:.4f})")
```

**Вывод:**
```
Результаты пакетной обработки:
sample1.txt: Red (score: 0.0234)
sample2.txt: Green (score: 0.0456)
sample3.txt: Orange (score: 0.0678)
```

---

### Пример 10: Создание отчета

```python
from data_reader import read_spectrum
from gemini_ai import analyze_spectrum
from datetime import datetime

# Анализ
result = analyze_spectrum()

# Создание отчета
if 'error' not in result:
    decision = result['decision']
    
    report = f"""
    ╔══════════════════════════════════════════════════════════╗
    ║           ОТЧЕТ О СПЕКТРАЛЬНОМ АНАЛИЗЕ                   ║
    ╚══════════════════════════════════════════════════════════╝
    
    Дата: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}
    
    РЕЗУЛЬТАТЫ:
    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    🎨 Определенный цвет:     {decision['identified_color']}
    🔖 Код цвета:             {decision['identified_hex_code']}
    📊 Ближайший эталон:      {decision['closest_etalon_ru']}
    💡 Уверенность:           {decision['confidence'].upper()}
    
    ОБЪЯСНЕНИЕ:
    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    {decision['explanation']}
    
    РЕКОМЕНДАЦИИ:
    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    {result['advice']}
    
    ╚══════════════════════════════════════════════════════════╝
    """
    
    print(report)
    
    # Сохранение в файл
    with open("report.txt", "w", encoding="utf-8") as f:
        f.write(report)
    print("\n📄 Отчет сохранен в report.txt")
```

---

## Интеграция в свой проект

### Минимальный пример

```python
# my_analyzer.py
from gemini_ai import analyze_spectrum
from data_reader import read_spectrum
import shutil

def analyze_my_spectrum(file_path):
    """Анализирует спектр из произвольного файла"""
    
    # Копируем файл во временное место
    shutil.copy(file_path, "data/data_new.txt")
    
    # Выполняем анализ
    result = analyze_spectrum()
    
    # Возвращаем результат
    return result

# Использование
if __name__ == "__main__":
    result = analyze_my_spectrum("path/to/my/spectrum.txt")
    
    if 'error' in result:
        print(f"Ошибка: {result['error']}")
    else:
        print(f"Цвет: {result['decision']['identified_color']}")
```

---

## Полезные функции-хелперы

```python
# helpers.py

def get_spectrum_summary(spectrum, step=50):
    """Получить краткую сводку спектра"""
    return {
        'points': len(spectrum),
        'wavelength_range': (spectrum[0][0], spectrum[-1][0]),
        'intensity_range': (
            min(i for _, i in spectrum),
            max(i for _, i in spectrum)
        ),
        'sample': spectrum[::step]
    }

def compare_all_etalons(new_spectrum):
    """Сравнить со всеми эталонами и вернуть отсортированный список"""
    from data_etalons import load_all_spectra
    from data_compare import compare
    
    _, colors = load_all_spectra()
    scores = {name: compare(new_spectrum, data) 
              for name, data in colors.items()}
    
    return sorted(scores.items(), key=lambda x: x[1])

def is_valid_spectrum(spectrum, min_points=100):
    """Проверить валидность спектра"""
    if not spectrum or len(spectrum) < min_points:
        return False, "Недостаточно точек данных"
    
    wavelengths = [w for w, _ in spectrum]
    if wavelengths != sorted(wavelengths):
        return False, "Длины волн не отсортированы"
    
    return True, "OK"
```

---

**Больше примеров в документации модулей!** 📖
