"""Запуск: python tests/test_analysis.py   (или pytest)"""
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.data_compare import ReferenceLibrary, analyze_local  # noqa: E402
from backend.data_etalons import load_all_spectra  # noqa: E402

LAMPS, ETALONS = load_all_spectra()


def perturb(spec, rnd):
    """Экспозиция 0.7-1.3, сдвиг калибровки до 3 нм, шум до 2 единиц."""
    k, shift, noise = rnd.uniform(.7, 1.3), rnd.uniform(-3, 3), rnd.choice([.5, 1, 2])
    return [(x + shift, max(0.0, min(255.0, y * k + rnd.gauss(0, noise)))) for x, y in spec]


def test_each_etalon_finds_itself():
    for name, spec in ETALONS.items():
        result = analyze_local(spec, ETALONS, LAMPS)
        assert result["matches"][0][0] == name, name


def test_sample2_is_pink_and_sample4_is_violet_under_noise():
    rnd = random.Random(7)
    for etalon, colour in (("Pink 2", "розовый"), ("Violet", "фиалковый")):
        for _ in range(100):
            result = analyze_local(perturb(ETALONS[etalon], rnd), ETALONS, LAMPS)
            assert result["colour"] == colour, (etalon, result["matches"])


def test_violet_recognised_by_bands_even_without_etalon():
    """Честный тест: фиалкового эталона в базе нет, цвет берётся по полосам."""
    base = {k: v for k, v in ETALONS.items() if k != "Violet"}
    result = analyze_local(ETALONS["Violet"], base, LAMPS)
    assert result["method"] == "полосы" and result["colour"] == "фиалковый"
    assert result["confidence"] == "low" and not result["has_match"]


def test_unknown_sample_is_not_forced_to_black():
    """Старый баг: любой неизвестный образец получал «ближайший = чёрный»."""
    base = {k: v for k, v in ETALONS.items() if k != "Pink 2"}
    result = analyze_local(ETALONS["Pink 2"], base, LAMPS)
    assert not result["has_match"] and result["colour"] != "чёрный"


def test_lamp_itself_is_rejected():
    lamp = LAMPS.lamps[1]
    assert "error" in analyze_local(lamp, ETALONS, LAMPS)


def test_missing_lamp_falls_back_and_warns():
    result = analyze_local(ETALONS["Violet"], ETALONS, ReferenceLibrary())
    assert result["mode"] == "raw" and result["confidence"] == "low"
    assert any("Нет спектра источника" in w for w in result["warnings"])


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("OK ", name)
