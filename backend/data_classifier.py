from backend.data_compare import compare

def find_closest_match(new_spectrum_data, etalons_data):
    # Находит эталон, наиболее близкий к новому спектру.
    if not new_spectrum_data or not etalons_data:
        return None
    results = {
        name : compare(new_spectrum_data,spectrum) for name, spectrum in etalons_data.items() if spectrum 
        
    }
    if not results:
        return None
    # Находим ключ (имя) с минимальным значением в словаре результатов
    closest_name = min(results, key=results.get)
    
    return closest_name, etalon_datap[closest_name], results
