
import json
import re

import httpx
from backend.config import (
    get_deepseek_api_key,
    get_deepseek_base_url,
    get_deepseek_model,
    load_envfile
)
from backend.data_compare import normalized_spectrum, compare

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
        {"wavelength": round(x, 1), "value": round(y, 3)} 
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

    
def build_prompt(new_summary: list, etalons_summary: dict, scores: dict) -> str:
    """Собирает текстовый запрос для DeepSeek."""
    return f"""Ты — профессиональный спектрометрист. Проанализируй спектр краски.

Тебе даны НОРМАЛИЗОВАННЫЕ спектры пропускания (деление на спектр источника).

Новый спектр: {new_summary}
Эталоны: {etalons_summary}
Математические метрики (меньше — похожее): {scores}

--- ЭКСПЕРТНАЯ ШПАРГАЛКА ПО СПЕКТРАМ ЦВЕТОВ ---
- **Фиолетовый/Пурпурный:** КЛЮЧЕВОЙ ПРИЗНАК — **ДВА ПИКА** пропускания (в синей ~400-480 нм и красной >620 нм областях) и **глубокий ПРОВАЛ поглощения** между ними (500-600 нм).
    - **Синий:** Один пик в синей области (~450-485 нм), сильное поглощение в желто-красной (>570 нм).
    - **Зелёный:** Один пик в зеленой области (~510-565 нм), поглощение по бокам.
    - **Жёлтый/Оранжевый:** Резкий "обрыв" около 500 нм, поглощая все, что ниже.
    - **Красный:** Пик только в красной области (>620 нм).
    - **Чёрный:** Низкое пропускание по всему спектру.


Определи истинный цвет образца по форме спектра и верни СТРОГО JSON:
{{
  "top": [
    {{"name": "<эталон1>", "score": <число>}},
    {{"name": "<эталон2>", "score": <число>}},
    {{"name": "<эталон3>", "score": <число>}}
  ],
  "decision": {{
    "identified_color": "<цвет по-русски>",
    "identified_hex_code": "<#RRGGBB>",
    "file_name_en": "<имя на английском>",
    "closest_etalon": "<имя ближайшего эталона>",
    "closest_etalon_ru": "<перевод имени эталона>",
    "closest_etalon_hex_code": "<#RRGGBB>",
    "confidence": "high|medium|low|uncertain",
    "explanation": "<объяснение>"
  }},
  "advice": "<короткий совет>"
}}
"""


async def analyze_spectrum(
    new_spectrum: list,
    etalons: dict[str, list],
    lamp_spectrum: list,
    timeout: float = 40.0,
) -> dict:
    """Отправляет спектр в DeepSeek и возвращает разобранный ответ.
    Возвращает словарь с результатом либо `{"error": "..."}`.
    """
    load_env_file()
    api_key = get_deepseek_api_key()
    if not api_key:
        return {"error": "Не найден DEEPSEEK_API_KEY. Скопируйте .env.example в .env и вставьте ключ."}

    if not new_spectrum or not etalons or not lamp_spectrum:
        return {"error": "Недостаточно данных: нужен новый спектр, источник и эталоны."}

    norm_new = normalize_spectrum(new_spectrum, lamp_spectrum)
    norm_etalons = {
        name: normalize_spectrum(data, lamp_spectrum)
        for name, data in etalons.items()
    }
    scores = {
        name: round(compare(norm_new, data), 6)
        for name, data in norm_etalons.items()
    }

    prompt = build_prompt(
        summary(norm_new),
        {name: summary(data) for name, data in norm_etalons.items()},
        scores,
    )

    url = get_deepseek_base_url().rstrip("/") + "/chat/completions"
    payload = {
        "model": get_deepseek_model(),
        "messages": [{"role": "user", "content": prompt}],
        "response_format": {"type": "json_object"},
        "temperature": 0.2,
    }
    headers = {"Authorization": f"Bearer {api_key}"}

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]
    except httpx.TimeoutException:
        return {"error": "DeepSeek не ответил вовремя. Попробуйте ещё раз."}
    except httpx.HTTPStatusError as exc:
        return {"error": f"Ошибка DeepSeek ({exc.response.status_code}): {exc.response.text[:200]}"}
    except Exception as exc:  # noqa: BLE001 — показываем понятное сообщение пользователю
        return {"error": f"Ошибка соединения с DeepSeek: {exc}"}

    try:
        return validate_decision(extract_json(content))
    except Exception as exc:  # noqa: BLE001
        return {"error": f"Не удалось разобрать ответ ИИ: {exc}"}

if __name__ == '__main__':
    # Если запускаем файл напрямую, просто печатаем результат как раньше
    res = analyze_spectrum()
    import json
    print(json.dumps(res, ensure_ascii=False, indent=2))