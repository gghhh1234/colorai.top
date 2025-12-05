"""
Основной скрипт для анализа спектра с помощью Gemini API.
"""

import os
import json
import re
from dotenv import load_dotenv
from google import genai

from data_reader import read_spectrum
from data_etalons import get_etalons_dict
from data_compare import compare

def normalize_spectrum(paint_spectrum, lamp_spectrum):
    # Нормализует спектр краски путем деления на спектр источника (фонаря).
    normalized = []
    min_length = min(len(paint_spectrum), len(lamp_spectrum))
    for i in range(min_length):
        wavelength = paint_spectrum[i][0]
        paint_intensity = paint_spectrum[i][1]
        lamp_intensity = lamp_spectrum[i][1]
        if lamp_intensity < 1e-6:
            transmittance = 0
        else:
            transmittance = paint_intensity / lamp_intensity
        normalized.append((wavelength, transmittance))
    return normalized

def summary(data, step=20):
    # Создает сокращенную версию спектра.
    return [
        {"длина волны": round(x, 1), "интенсивность": round(y, 3)} 
        for i, (x, y) in enumerate(data) if i % step == 0
    ]

def extract_json(text):
    # Извлекает JSON-объект из ответа модели.
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"```json\s*(\{.*?\})\s*```", text, re.S)
        if not match:
            match = re.search(r"\{.*\}", text, re.S)
        if match:
            json_str = match.group(1) if len(match.groups()) > 0 else match.group(0)
            return json.loads(json_str)
        raise ValueError("Не удалось найти JSON в ответе модели.")

def validate_decision(result):
    # Проводит дополнительную проверку решения.
    top = result.get("top", [])
    if not top:
        return result
    score1 = float(top[0].get("score", 1.0))
    if score1 > 0.5:
        result["decision"]["confidence"] = "low"
    if len(top) > 1:
        score2 = float(top[1].get("score", 1.0))
        if score1 > 1e-9 and (score2 - score1) / score1 < 0.10:
            result["decision"]["confidence"] = "uncertain"
    return result

def analyze_spectrum():
    # Основная функция, которую будет вызывать наше будущее приложение. Возвращает словарь с результатами анализа или None в случае ошибки.
    # --- 1. Загрузка данных ---
    load_dotenv()
    my_secret = os.environ.get('GEMINI_API_KEY2') or os.environ.get('GEMINI_API_KEY')
    if not my_secret:
        return {"error": "API-ключ не найден. Проверьте файл .env"}

    all_raw_spectra = get_etalons_dict()
    new_raw_spectrum = read_spectrum("data/data_new.txt")
    
    if not new_raw_spectrum or not all_raw_spectra or "Источник" not in all_raw_spectra:
        return {"error": "Ошибка загрузки данных. Проверьте файлы в папке data/"}

    # --- 2. Нормализация ---
    lamp_spectrum = all_raw_spectra["Источник"]
    normalized_etalons = {name: normalize_spectrum(spec, lamp_spectrum) 
                          for name, spec in all_raw_spectra.items() if name != "Источник"}
    new_normalized_spectrum = normalize_spectrum(new_raw_spectrum, lamp_spectrum)

    # --- 3. Метрики ---
    scores = {name: round(compare(new_normalized_spectrum, data), 6) for name, data in normalized_etalons.items()}

    # --- 4. Подготовка для AI ---
    etalons_summ = {name: summary(data) for name, data in normalized_etalons.items()}
    new_spectrum_summ = summary(new_normalized_spectrum)

    # --- 5. Запрос к Gemini (Промпт остался тем же, я его сократил тут для краткости) ---
    prompt = f"""
    Ты — профессиональный спектрометрист. Твоя задача — выполнить полный анализ нового спектра краски.

    КОНТЕКСТ: Тебе предоставлены **нормализованные спектры пропускания** акварельных красок.

    Я предоставлю тебе:
    1) Краткие НОРМАЛИЗОВАННЫЕ эталонные спектры: {etalons_summ}
    2) Краткий НОРМАЛИЗОВАННЫЙ новый спектр: {new_spectrum_summ}
    3) Математические метрики схожести: {scores}

    --- ЭКСПЕРТНАЯ ШПАРГАЛКА ПО СПЕКТРАМ ЦВЕТОВ ---
    - **Фиолетовый/Пурпурный:** КЛЮЧЕВОЙ ПРИЗНАК — **ДВА ПИКА** пропускания (в синей ~400-480 нм и красной >620 нм областях) и **глубокий ПРОВАЛ поглощения** между ними (500-600 нм).
    - **Синий:** Один пик в синей области (~450-485 нм), сильное поглощение в желто-красной (>570 нм).
    - **Зелёный:** Один пик в зеленой области (~510-565 нм), поглощение по бокам.
    - **Жёлтый/Оранжевый:** Резкий "обрыв" около 500 нм, поглощая все, что ниже.
    - **Красный:** Пик только в красной области (>620 нм).
    - **Чёрный:** Низкое пропускание по всему спектру.

    --- ИНСТРУКЦИИ ПО ФОРМИРОВАНИЮ ОТВЕТА ---
    1.  **Определи истинный цвет** нового образца по форме спектра. Запиши результат в `decision.identified_color` (на русском).
    2.  Подбери для этого цвета HEX-код в `decision.identified_hex_code`.
    3.  Придумай для этого цвета машинное имя на английском (например, 'purple') и запиши его в `decision.file_name_en`.
    4.  Найди математически ближайший эталон по `scores` и запиши его **оригинальное имя** в `decision.closest_etalon`.
    5.  **Для этого найденного эталона выполни две задачи:**
        - Переведи его имя на русский язык и запиши в `decision.closest_etalon_ru`.
        - Подбери для него соответствующий HEX-код и запиши в `decision.closest_etalon_hex_code`.
    6.  Если `identified_color` и `closest_etalon_ru` не совпадают, установи `confidence` в `low` и объясни причину расхождения в `explanation`.
    7.  Отвечай СТРОГО в формате JSON.

    Требуемый JSON-формат:
    {{
      "top": [
        {{"name": "<эталон1>", "score": <число>}},
        {{"name": "<эталон2>", "score": <число>}},
        {{"name": "<эталон3>", "score": <число>}}
      ],
      "decision": {{
        "identified_color": "<НАЗВАНИЕ ЦВЕТА НА РУССКОМ>",
        "identified_hex_code": "<#RRGGBB КОД ЦВЕТА>",
        "file_name_en": "<имя_файла_на_английском>",
        "closest_etalon": "<ОРИГИНАЛЬНОЕ ИМЯ ЭТАЛОНА>",
        "closest_etalon_ru": "<ПЕРЕВЕДЕННОЕ ИМЯ ЭТАЛОНА>",
        "closest_etalon_hex_code": "<#RRGGBB КОД ЭТАЛОНА>",
        "confidence": "high|medium|low|uncertain", 
        "explanation": "<Объяснение>"
      }},
      "advice": "<краткое практическое предложение>"
    }}

    Теперь выполни полный и тщательный анализ данных и верни JSON.
    """

    try:
        client = genai.Client(api_key=my_secret)
        print("Движок: Отправляю запрос к Gemini...")
        response = client.models.generate_content(
            model="gemini-2.0-flash-exp", 
            contents=prompt
        )
    except Exception as e:
        return {"error": f"Ошибка соединения с Gemini: {str(e)}"}
    
    # --- 6. Обработка ответа ---
    try:
        result = extract_json(response.text)
        final_result = validate_decision(result)
        return final_result
    except Exception as e:
        return {"error": f"Ошибка обработки ответа: {e}"}

if __name__ == '__main__':
    # Если запускаем файл напрямую, просто печатаем результат как раньше
    res = analyze_spectrum()
    import json
    print(json.dumps(res, ensure_ascii=False, indent=2))