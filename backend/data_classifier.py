from backend.data_compare import rank_matches


def find_closest_match(new_spectrum_data, etalons_data, lamp):
    """Ближайший эталон. Возвращает (имя, спектр эталона, {имя: похожесть}) или None."""
    ranked, _grid, _curve = rank_matches(
        new_spectrum_data, etalons_data, lamp, limit=len(etalons_data))
    if not ranked:
        return None
    name = ranked[0][0]
    return name, etalons_data[name], dict(ranked)
