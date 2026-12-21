"""Анализ спектра через DeepSeek (OpenAI-совместимый API)."""

import json
import re

import httpx

from backend.config import (
    get_deepseek_api_key,
    get_deepseek_base_url,
    get_deepseek_model,
    get_deepseek_timeout,
    load_env_file,
)
from backend.data_compare import (
    COLOR_HEX,
    analyze_local,
    color_of,
    curve_on_grid,
    valid_points,
)

COLOR_CHEATSHEET = """
- Фиалковый / фиолетово-синий: свет проходит только в коротких волнах (400-480 нм),
  выше ~540 нм пропускание около нуля; максимум в 400-445 нм.
- Синий: максимум ~450-485 нм, мало в жёлто-красной области (>570 нм).
- Розовый / пурпурный: в этой установке жидкости рассеивают и фокусируют свет
  (пробирка работает как линза), поэтому пропускание бывает выше 1 и максимум
  может лежать в 480-540 нм. Полагайся на эталон, а не на «теорию».
- Зелёный: максимум ~510-565 нм, спад по бокам.
- Жёлтый/оранжевый: много в жёлто-оранжевой области, обрыв около 500 нм.
- Красный: максимум только в красной области (>620 нм).
- Чёрный/тёмный: низкое пропускание, растущее к красной области.
"""


def summary(points, step=2):
    """Каждая step-я точка кривой (шаг сетки 5 нм -> step=2 даёт 10 нм)."""
    return [
        {"wl": round(x), "t": round(y, 2)}
        for i, (x, y) in enumerate(points)
        if i % step == 0
    ]


def extract_json(text):
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"```json\s*(\{.*?\})\s*```", text, re.S)
        if not match:
            match = re.search(r"\{.*\}", text, re.S)
        if not match:
            raise ValueError("JSON не найден")
        return json.loads(match.group(1) if match.groups() else match.group(0))


def validate_decision(result):
    top = result.get("top", [])
    decision = result.setdefault("decision", {})
    if not top:
        return result
    score1 = float(top[0].get("score", 0.0))
    if score1 < 0.5:
        decision["confidence"] = "low"
    # соперник — лучший эталон ДРУГОГО цвета (Pink и Pink 2 — один цвет)
    rivals = [t for t in top[1:] if color_of(t["name"]) != color_of(top[0]["name"])]
    if rivals:
        score2 = float(rivals[0].get("score", 0.0))
        if score1 > 1e-9 and (score1 - score2) / score1 < 0.05:
            decision["confidence"] = "uncertain"
    return result


def build_prompt(new_summary, etalons_summary, scores, warnings, tint="",
                 levels=None, peak=0.0, local_colour="", method="", mode="T"):
    if warnings:
        warning_text = "Проблемы измерения: " + "; ".join(warnings)
    else:
        warning_text = "Проблем с измерением не обнаружено."
    levels = levels or {}
    bands_text = ", ".join(f"{name} {value:.2f}" for name, value in levels.items()) or "нет данных"
    what = ("пропускание T = образец / лампа своей установки (None-участки отброшены; "
            "T > 1 для пробирки с жидкостью нормально)"
            if mode == "T" else "форма сырого спектра (лампы для этой установки нет)")
    return f"""Ты — спектрометрист. Объясни результат анализа спектра краски.

Данные: {what}.
{warning_text}

Пик: {peak:.0f} нм. Сила полос (1 — самая сильная): {bands_text}.
Оценка оттенка по полосам: {tint}.
ИТОГ РАСЧЁТА ПРОГРАММЫ: цвет «{local_colour}» (метод: {method}).

Новый спектр: {new_summary}
Эталоны: {etalons_summary}
Похожесть на эталоны, 0..1: {scores}

Ориентиры по цветам:
{COLOR_CHEATSHEET}

Правила:
- Итог программы считай основным. Не меняй цвет, если нет явного противоречия
  с данными; если не согласен — скажи об этом в explanation и снизь confidence.
- Если метод «полосы», значит похожего эталона (>= 0.8) нет: так и напиши
  и посоветуй добавить эталон.
- explanation: 2-4 предложения, ссылайся на длины волн и полосы.

Верни строго JSON:
{{
  "decision": {{
    "identified_color": "<цвет>",
    "identified_hex_code": "<#RRGGBB>",
    "file_name_en": "<english>",
    "closest_etalon": "<эталон>",
    "closest_etalon_ru": "<имя по-русски>",
    "closest_etalon_hex_code": "<#RRGGBB>",
    "confidence": "high|medium|low|uncertain",
    "explanation": "<объяснение>"
  }},
  "advice": "<совет>"
}}
"""


CONFIDENCE_ORDER = {"uncertain": 0, "low": 1, "medium": 2, "high": 3}


def enforce_local(result, local):
    """Не даём ИИ спорить с расчётом: цвет и эталон берём из локального анализа."""
    decision = result.setdefault("decision", {})
    matches = local.get("matches") or []
    result["top"] = [{"name": n, "score": round(s, 3)} for n, s in matches]
    if local.get("method") == "эталон" and matches:
        decision["identified_color"] = local["colour"]
        decision["identified_hex_code"] = local["colour_hex"]
    if matches:
        best = matches[0][0]
        decision["closest_etalon"] = best
        decision["closest_etalon_ru"] = best
        decision["closest_etalon_hex_code"] = COLOR_HEX.get(color_of(best), "#9E9E9E")
    ai_level = CONFIDENCE_ORDER.get(decision.get("confidence"), 1)
    local_level = CONFIDENCE_ORDER.get(local.get("confidence"), 1)
    if ai_level > local_level:
        decision["confidence"] = local["confidence"]
    return validate_decision(result)


async def analyze_spectrum(new_spectrum, etalons, lamp, timeout=None, local=None):
    """lamp — ReferenceLibrary. local — готовый результат analyze_local (необязательно)."""
    load_env_file()
    api_key = get_deepseek_api_key()
    if not api_key:
        return {"error": "Не найден ключ DeepSeek."}
    if not new_spectrum or not etalons:
        return {"error": "Недостаточно данных."}
    if timeout is None:
        timeout = get_deepseek_timeout()

    local = local or analyze_local(new_spectrum, etalons, lamp)
    if "error" in local:
        return {"error": local["error"]}

    grid = local["grid"]
    new_points = valid_points(grid, local["curve"])
    etalon_points = {}
    for name, data in etalons.items():
        curve, etalon_mode = curve_on_grid(data, lamp, grid)
        if etalon_mode == local["mode"]:
            etalon_points[name] = valid_points(grid, curve)
    scores = {name: round(score, 3) for name, score in local["scores"].items()}

    prompt = build_prompt(
        summary(new_points),
        {name: summary(points) for name, points in etalon_points.items() if points},
        scores,
        local["warnings"],
        tint=local["tint"],
        levels=local["levels"],
        peak=local["peak"],
        local_colour=local["colour"],
        method=local["method"],
        mode=local["mode"],
    )

    base_url = get_deepseek_base_url().rstrip("/")
    model = get_deepseek_model()
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "response_format": {"type": "json_object"},
        "temperature": 0.2,
        "thinking": {"type": "disabled"},
    }
    headers = {"Authorization": f"Bearer {api_key}"}

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                base_url + "/chat/completions", json=payload, headers=headers)
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]
    except httpx.TimeoutException:
        return {"error": f"DeepSeek не ответил за {timeout:.0f} с."}
    except httpx.HTTPStatusError as exc:
        return {"error": f"Ошибка DeepSeek ({exc.response.status_code})."}
    except Exception as exc:
        return {"error": f"Ошибка соединения: {exc}"}

    try:
        return enforce_local(extract_json(content), local)
    except Exception as exc:
        return {"error": f"Не удалось разобрать ответ: {exc}"}
