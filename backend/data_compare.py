"""Анализ спектров: пропускание, сравнение с эталонами, оттенок.

Что изменилось по сравнению со старой версией и почему
-------------------------------------------------------
1. У прибора БЫВАЕТ НЕСКОЛЬКО РЕЖИМОВ СЪЁМКИ (разная сетка длин волн:
   361-659 нм / 249 точек и 344-721 нм / 287 точек). Раньше любой спектр делился
   на одну-единственную лампу, и для образцов «нового» режима получался мусор
   (лампа старого режима в синей области почти ноль -> пропускание взлетало).
   Теперь у каждого спектра своя лампа: ищем её по сетке (см. ReferenceLibrary).
2. Участки, где лампа почти не светит (< 8 % от её максимума), помечаются
   None и в сравнении не участвуют — там было одно деление шума на шум.
3. Раньше кривые растягивали min-max до 0..1 и сравнивали косинусом: любой
   горб давал 70-90 % «похожести», а масштаб/яркость терялись совсем.
   Теперь сравниваем пропускание, нормированное на своё среднее (убирает
   разницу экспозиции), плюс небольшой штраф за разницу общего уровня.
4. Пропускание > 1 больше не считается ошибкой: пробирка с жидкостью работает
   как линза, и у этих образцов T = 2 и выше — это норма.
5. Название цвета: если эталон похож >= 80 % — берём цвет эталона, иначе
   оцениваем по полосам (фиалковый / синий / ...) и честно пишем, что
   эталона нет, а не «ближайший = чёрный».
"""

import math
from bisect import bisect_left

# Рабочее окно (нм) и шаг общей сетки.
WINDOW = (400.0, 660.0)
STEP = 5.0
# Где лампа слабее этой доли своего максимума, пропускание не считаем.
MIN_REF_FRACTION = 0.08
# Сколько общих точек нужно, чтобы вообще сравнивать две кривые (12 * 5 нм = 60 нм).
MIN_COMMON_POINTS = 12
# Масштаб расстояния: при D = SCALE похожесть = exp(-1) ≈ 37 %.
SCALE = 0.45
LEVEL_WEIGHT = 0.3

MATCH_OK = 0.80      # «эталон найден»
MATCH_GOOD = 0.90    # «эталон найден уверенно»

# Полосы для оценки оттенка: (название, от, до) в нм.
BANDS = (
    ("фиолетовый", 400, 440),
    ("синий", 440, 490),
    ("зелёный", 490, 570),
    ("жёлтый", 570, 620),
    ("красный", 620, 660),
)

COLOR_RU = {
    "black": "чёрный", "orange": "оранжевый", "pink": "розовый",
    "red": "красный", "green": "зелёный", "yellow": "жёлтый",
    "violet": "фиалковый", "purple": "фиолетовый", "blue": "синий",
    "cyan": "голубой", "brown": "коричневый",
}

COLOR_HEX = {
    "чёрный": "#212121", "оранжевый": "#FF9800", "розовый": "#F06292",
    "красный": "#F44336", "зелёный": "#4CAF50", "жёлтый": "#FFEB3B",
    "фиалковый": "#8E6BD1", "фиолетовый": "#9C27B0", "синий": "#3F51B5",
    "голубой": "#29B6F6", "бирюзовый": "#26C6DA", "пурпурный": "#C2185B",
    "фиолетово-синий": "#5E35B1", "коричневый": "#795548",
    "бесцветный": "#E0E0E0", "тёмный (серый/чёрный)": "#424242",
}


# --------------------------------------------------------------------------
# Источники (лампы) по режимам съёмки
# --------------------------------------------------------------------------

def setup_key(spectrum):
    """Подпись режима съёмки: (начало, конец, число точек)."""
    return (round(spectrum[0][0]), round(spectrum[-1][0]), len(spectrum))


def same_setup(a, b, edge_tol=6.0, count_tol=0.05):
    """Один и тот же режим съёмки? Допуск на небольшой сдвиг калибровки."""
    if not a or not b:
        return False
    return (abs(a[0][0] - b[0][0]) <= edge_tol
            and abs(a[-1][0] - b[-1][0]) <= edge_tol
            and abs(len(a) - len(b)) <= count_tol * max(len(a), len(b)))


class ReferenceLibrary:
    """Набор спектров источника. Для каждого спектра подбирает свою лампу."""

    def __init__(self, lamps=None):
        self.lamps = [lamp for lamp in (lamps or []) if lamp]

    def add(self, lamp):
        if lamp:
            self.lamps.append(lamp)

    def for_spectrum(self, spectrum):
        if not spectrum:
            return None
        for lamp in self.lamps:
            if same_setup(lamp, spectrum):
                return lamp
        return None

    def keys(self):
        return [setup_key(lamp) for lamp in self.lamps]

    def __bool__(self):
        return bool(self.lamps)


def reference_for(spectrum, lamp):
    """lamp может быть ReferenceLibrary (правильно) или одним спектром (старый вызов)."""
    if isinstance(lamp, ReferenceLibrary):
        return lamp.for_spectrum(spectrum)
    return lamp or None


# --------------------------------------------------------------------------
# Базовые операции
# --------------------------------------------------------------------------

def _interpolate(points, x):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    i = bisect_left(xs, x)
    if i <= 0:
        return ys[0]
    if i >= len(xs):
        return ys[-1]
    x0, x1 = xs[i - 1], xs[i]
    y0, y1 = ys[i - 1], ys[i]
    return y0 if x1 == x0 else y0 + (y1 - y0) * (x - x0) / (x1 - x0)


def _moving_average(values, window=5):
    if window <= 1 or len(values) < window:
        return list(values)
    half = window // 2
    result = []
    for i in range(len(values)):
        segment = values[max(0, i - half):min(len(values), i + half + 1)]
        result.append(sum(segment) / len(segment))
    return result


def _smooth_points(points, window=5):
    ys = _moving_average([y for _, y in points], window)
    return [(x, y) for (x, _), y in zip(points, ys)]


def _mean(values):
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else None


def common_wavelengths(spectra, step=STEP):
    """Общая сетка внутри рабочего окна и диапазона всех переданных спектров."""
    spectra = [s for s in spectra if s]
    if not spectra:
        return []
    low = max([WINDOW[0]] + [s[0][0] for s in spectra])
    high = min([WINDOW[1]] + [s[-1][0] for s in spectra])
    if high <= low:
        return []
    count = int((high - low) / step)
    return [low + i * step for i in range(count + 1)]


# --------------------------------------------------------------------------
# Пропускание
# --------------------------------------------------------------------------

def transmittance_on_grid(spectrum, lamp, grid):
    """T = образец / лампа. Где лампа слишком слабая — None."""
    lamp = reference_for(spectrum, lamp)
    if not spectrum or not lamp or not grid:
        return [None for _ in grid]
    sample = _smooth_points(spectrum)
    reference = _smooth_points(lamp)
    floor = MIN_REF_FRACTION * max(y for _, y in reference)
    result = []
    for x in grid:
        ref = _interpolate(reference, x)
        result.append(_interpolate(sample, x) / ref if ref >= floor and ref > 0 else None)
    return result


def raw_on_grid(spectrum, grid):
    """Запасной режим без лампы: форма спектра, нормированная на максимум."""
    if not spectrum or not grid:
        return [None for _ in grid]
    sample = _smooth_points(spectrum)
    values = [_interpolate(sample, x) for x in grid]
    top = max(values) or 1.0
    return [v / top for v in values]


def curve_on_grid(spectrum, lamp, grid):
    """(значения, режим): 'T' — пропускание, 'raw' — без лампы."""
    if reference_for(spectrum, lamp):
        return transmittance_on_grid(spectrum, lamp, grid), "T"
    return raw_on_grid(spectrum, grid), "raw"


def shape_on_grid(spectrum, lamp, grid):
    """Совместимость со старым именем: кривая для графика (None -> пропуски)."""
    return curve_on_grid(spectrum, lamp, grid)[0]


def valid_points(grid, curve):
    """Пары (x, y) без пропусков — для графиков."""
    return [(x, y) for x, y in zip(grid, curve) if y is not None]


# --------------------------------------------------------------------------
# Сравнение двух кривых
# --------------------------------------------------------------------------

def curve_distance(a, b):
    """Расстояние между двумя кривыми на одной сетке. None — сравнивать нечего."""
    idx = [i for i, (u, v) in enumerate(zip(a, b)) if u is not None and v is not None]
    if len(idx) < MIN_COMMON_POINTS:
        return None
    va = [a[i] for i in idx]
    vb = [b[i] for i in idx]
    ma, mb = sum(va) / len(va), sum(vb) / len(vb)
    if ma < 1e-3 or mb < 1e-3:
        return None
    rms = math.sqrt(sum((x / ma - y / mb) ** 2 for x, y in zip(va, vb)) / len(va))
    level = LEVEL_WEIGHT * abs(math.log(ma / mb))
    return math.sqrt(rms * rms + level * level)


def similarity(a, b, window_points=None):
    """Похожесть 0..1 (1 — совпадают). None — нечего сравнивать."""
    distance = curve_distance(a, b)
    if distance is None:
        return None
    score = math.exp(-((distance / SCALE) ** 2))
    common = sum(1 for u, v in zip(a, b) if u is not None and v is not None)
    total = window_points or len(a)
    coverage = common / total if total else 0.0
    if coverage < 0.5:  # общих точек мало — результат менее надёжен
        score *= 0.6 + 0.8 * coverage
    return score


def rank_matches(new_spectrum, etalons, lamp, limit=3):
    """Топ эталонов. Возвращает (список (имя, похожесть), сетка, кривая нового)."""
    valid = {name: data for name, data in etalons.items() if data}
    if not new_spectrum or not valid:
        return [], [], []
    grid = common_wavelengths([new_spectrum])
    if not grid:
        return [], [], []
    new_curve, mode = curve_on_grid(new_spectrum, lamp, grid)
    if all(v is None for v in new_curve):
        return [], grid, new_curve
    ranked = []
    for name, data in valid.items():
        curve, etalon_mode = curve_on_grid(data, lamp, grid)
        if etalon_mode != mode:
            continue
        if mode == "raw" and not same_setup(data, new_spectrum):
            continue
        score = similarity(new_curve, curve, window_points=len(grid))
        if score is not None:
            ranked.append((name, score))
    ranked.sort(key=lambda item: item[1], reverse=True)
    return ranked[:limit], grid, new_curve


def is_lamp_spectrum(spectrum, lamp, grid=None, tolerance=0.1):
    """Загрузили спектр источника вместо образца: пропускание везде около 1."""
    grid = grid or common_wavelengths([spectrum])
    curve = [v for v in transmittance_on_grid(spectrum, lamp, grid) if v is not None]
    if len(curve) < MIN_COMMON_POINTS:
        return False
    mean = sum(curve) / len(curve)
    return (max(curve) - min(curve)) < tolerance and 0.75 <= mean <= 1.25


# --------------------------------------------------------------------------
# Предупреждения об измерении
# --------------------------------------------------------------------------

def measurement_warnings(new_spectrum, lamp, grid=None):
    warnings = []
    if not new_spectrum:
        return ["Нет данных для проверки."]
    if len(new_spectrum) < 50:
        warnings.append("Мало точек — файл может быть повреждён.")
    top = max(y for _, y in new_spectrum)
    if top >= 250:
        warnings.append("Сенсор насыщен (значения у 255). Уменьшите яркость или экспозицию.")
    elif top < 15:
        warnings.append("Очень слабый сигнал — проверьте, что образец освещён.")
    if not reference_for(new_spectrum, lamp):
        x0, x1 = new_spectrum[0][0], new_spectrum[-1][0]
        warnings.append(
            f"Нет спектра источника для режима {x0:.0f}-{x1:.0f} нм: пропускание "
            "посчитать нельзя, сравнение идёт по форме сырого спектра (менее надёжно). "
            "Снимите лампу в этом же режиме и положите как data_lamp_<имя>.txt."
        )
        return warnings
    grid = grid or common_wavelengths([new_spectrum])
    curve = [v for v in transmittance_on_grid(new_spectrum, lamp, grid) if v is not None]
    if len(curve) < MIN_COMMON_POINTS:
        warnings.append("Лампа почти не светит в рабочем диапазоне — пропускание не определить.")
    elif sorted(curve)[len(curve) // 2] > 3:
        warnings.append("Пропускание в разы выше 1: образец, вероятно, снят с другой "
                        "экспозицией, чем лампа.")
    return warnings


# --------------------------------------------------------------------------
# Оттенок по полосам (запасной вариант, когда подходящего эталона нет)
# --------------------------------------------------------------------------

def band_levels(spectrum, lamp, grid=None):
    """Среднее пропускание по полосам, приведённое к 1 (самая сильная = 1).

    Полосы без данных (лампа там не светит) в результат не попадают.
    """
    grid = grid or common_wavelengths([spectrum])
    curve = transmittance_on_grid(spectrum, lamp, grid)
    if not any(v is not None for v in curve):
        curve = raw_on_grid(spectrum, grid)
    levels = {}
    for name, low, high in BANDS:
        mean = _mean([v for x, v in zip(grid, curve) if low <= x < high])
        if mean is not None:
            levels[name] = mean
    top = max(levels.values()) if levels else 0.0
    if top <= 0:
        return {name: 0.0 for name in levels}
    return {name: value / top for name, value in levels.items()}


def peak_wavelength(spectrum, lamp, grid=None):
    """Длина волны максимума пропускания."""
    grid = grid or common_wavelengths([spectrum])
    curve = transmittance_on_grid(spectrum, lamp, grid)
    if not any(v is not None for v in curve):
        curve = raw_on_grid(spectrum, grid)
    pairs = valid_points(grid, curve)
    return max(pairs, key=lambda p: p[1])[0] if pairs else 0.0


def estimate_tint(spectrum, lamp, grid=None):
    """Оттенок по полосам — только числа. Возвращает (название, уровни полос)."""
    grid = grid or common_wavelengths([spectrum])
    levels = band_levels(spectrum, lamp, grid)
    if not levels:
        return "не определён", levels
    peak = peak_wavelength(spectrum, lamp, grid)
    violet = levels.get("фиолетовый")
    blue = levels.get("синий", 0.0)
    green = levels.get("зелёный", 0.0)
    yellow = levels.get("жёлтый", 0.0)
    red = levels.get("красный", 0.0)

    curve = [v for v in transmittance_on_grid(spectrum, lamp, grid) if v is not None]
    mean_t = sum(curve) / len(curve) if curve else 1.0

    if min(levels.values()) > 0.8:
        return ("бесцветный" if mean_t >= 0.6 else "тёмный (серый/чёрный)"), levels

    strongest = max(levels, key=levels.get)

    # Коротковолновые образцы: свет проходит только в фиолетово-синей части.
    if strongest in ("фиолетовый", "синий") and green < 0.6 and red < 0.15:
        if peak <= 445 and (violet is not None and violet >= blue):
            return "фиалковый", levels
        return "синий", levels
    if strongest in ("фиолетовый", "синий"):
        if red >= 0.3:
            return "пурпурный", levels
        return "фиолетово-синий", levels
    if strongest == "зелёный":
        return ("бирюзовый" if blue >= 0.6 else "зелёный"), levels
    # сильнее всего жёлто-красная часть
    if green >= 0.75:
        return "жёлтый", levels
    if green >= 0.3 or yellow >= 0.4:
        return "оранжевый", levels
    if max(blue, violet or 0.0) >= 0.5:
        return "пурпурный", levels
    return "красный", levels


# --------------------------------------------------------------------------
# Имена эталонов
# --------------------------------------------------------------------------

def color_of(etalon_name):
    """'Pink 2' -> 'розовый', 'Violet' -> 'фиалковый'."""
    base = etalon_name.replace("_", " ").split()[0].lower() if etalon_name else ""
    return COLOR_RU.get(base, base or "—")


# --------------------------------------------------------------------------
# Общий результат локального анализа
# --------------------------------------------------------------------------

def analyze_local(spectrum, etalons, lamp, limit=3):
    """Весь анализ без ИИ. Словарь с результатом или {'error': ...}."""
    if not spectrum:
        return {"error": "Спектр пустой."}
    if not etalons:
        return {"error": "В базе нет эталонов."}
    grid = common_wavelengths([spectrum])
    if not grid:
        return {"error": "Спектр не попадает в рабочий диапазон 400-660 нм."}
    if reference_for(spectrum, lamp) and is_lamp_spectrum(spectrum, lamp, grid):
        return {"error": "Это спектр источника, а не краски. Загрузите файл образца."}

    ranked, grid, curve = rank_matches(spectrum, etalons, lamp, limit=len(etalons))
    mode = "T" if reference_for(spectrum, lamp) else "raw"
    valid = [v for v in curve if v is not None]
    if not valid:
        return {"error": "Не удалось посчитать кривую образца."}
    if mode == "T" and max(valid) - min(valid) < 1e-3:
        return {"error": "Спектр ровный — сравнивать нечего."}

    tint, levels = estimate_tint(spectrum, lamp, grid)
    peak = peak_wavelength(spectrum, lamp, grid)
    warnings = measurement_warnings(spectrum, lamp, grid)
    top = ranked[:limit]

    best_name, best_score = top[0] if top else (None, 0.0)
    best_color = color_of(best_name) if best_name else None
    other = [s for n, s in ranked if color_of(n) != best_color]
    margin = best_score - (other[0] if other else 0.0)

    if best_name and best_score >= MATCH_OK:
        colour, method = best_color, "эталон"
        confidence = "high" if best_score >= MATCH_GOOD and margin >= 0.15 else "medium"
    else:
        colour, method, confidence = tint, "полосы", "low"
    if mode == "raw":
        confidence = "low"

    return {
        "matches": top,
        "scores": dict(ranked),
        "grid": grid,
        "curve": curve,
        "mode": mode,
        "tint": tint,
        "levels": levels,
        "peak": peak,
        "warnings": warnings,
        "colour": colour,
        "colour_hex": COLOR_HEX.get(colour, "#9E9E9E"),
        "method": method,
        "confidence": confidence,
        "margin": margin,
        "has_match": bool(best_name and best_score >= MATCH_OK),
    }
