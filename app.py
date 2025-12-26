import streamlit as st 
import os 
import time 
import threading

from data_etalons import get_etalons_dict, save_as_etalon
from gemini_ai import normalize_spectrum, analyze_spectrum
from visualizer import plot_analizer, plot_all_etalons, plot_single
file_lock = threading.Lock()

st.set_page_config(page_title="Спектроанализатор с AI", page_icon="🪐", layout="wide")
st.subheader("🎨 Спектроанализатор с AI")
tab1, tab2 = st.tabs(["**Анализ нового спектра**", "**База эталонов**"])

def colorcard(label, value, hexcolor = '#f0f2f6'):
    with st.container(border=True):
        st.metric(label=label, value=value)
        st.markdown(f'<div style="background-color: {hexcolor}; margin-bottom: 10px; padding: 8px; border-radius: 5px;">', unsafe_allow_html=True)
       
if 'sesion_started' not in st.session_state:
    data_new_path_start = os.path.join("data", "data_new.txt")
    
    try:
        if os.path.exists(data_new_path_start):
            os.remove(data_new_path_start) 
    except Exception: 
        pass
    st.session_state.sesion_started = True
    st.session_state.result = None
    st.session_state.in_progress = False
    st.session_state.uploaded_file = None
    st.session_state.action_taken = False
    st.session_state.etalon_saved = False
    
    

with tab1:
    st.markdown('Загрузите файл .txt с новым спектром для анализа.')
    uploaded_file = st.file_uploader("Выберите файл", type=["txt"], key = 'main_uploader')
    data_new_path = os.path.join("data", "data_new.txt")
    if uploaded_file is not None:
        if st.session_state.uploaded_file != uploaded_file:
            try:
                with file_lock:
                    with open(data_new_path, "wb") as f:
                        f.write(uploaded_file.getvalue())
                st.session_state.uploaded_file = uploaded_file
                st.session_state.result = None
                st.session_state.in_progress = False
                st.session_state.action_taken = False
                st.session_state.etalon_saved = False
                st.success("Файл успешно загружен!")
                time.sleep(1)
                st.rerun()
            except Exception as e:
                st.error(f"Ошибка при загрузке файла: {e}")
    if os.path.exists(data_new_path):
        if st.session_state.uploaded_file:
            st.info('Файл загружен. Нажмите кнопку для анализа.')
        if st.button ('❤️ Проанализировать спектр' , type = 'primary', use_container_width= True, disabled = st.session_state.in_progress):
            st.session_state.in_progress = True
            st.session_state.result = None
            st.rerun()
    else:
        st.warning('Файл не загружен. Пожалуйста, загрузите файл для анализа.')
    if st.session_state.in_progress:
        progress_bar = st.progress(0, text="Подготовка...")
        statuse_text = "Подготовка..." 
        for i in range(1, 101):
            time.sleep(0.04)
            if i < 20:
                statuse_text = '📁 Загрузка файла...'
            elif i < 60:
                statuse_text = '🧠 Отправка и нормализация данных...'
            else:
                statuse_text = '🤖 Обработка данных...'
            progress_bar.progress(i, text=statuse_text)
        st.session_state.result = analyze_spectrum()
        print(st.session_state.result)
        st.session_state.in_progress = False
        st.rerun()
    if st.session_state.result:
        res = st.session_state.result
        if 'error' in res:
            st.error(f"❌ Произошла ошибка {res['error']}")
        else:
            decision = res.get('decision', {})
            st.subheader('📊 Результат анализа')
            call1, call2, call3 = st.columns(3)
            with call1:
                colorcard('🧠 Нейросеть определила:', decision.get('identified_color', 'Неизвестно'), decision.get('identified_hex_code', '#ffffff'))
            with call2:
                colorcard('🎨 Ближайший эталон', decision.get('closest_etalon_ru', 'Неизвестно'), decision.get('closest_etalon_hex_code', '#cccccc'))
            with call3:
                conf_raw = decision.get('confidence', 'low')
                with st.container(border=True):
                    st.metric('💡 Уверенность в эталоне', conf_raw.capitalize(), delta='Рекомендуется пополнить базу' if conf_raw  in ['low', 'uncertain'] else 'Хорошее совпадение', delta_color='inverse')
            with st.expander('📝 Показать экспертное заключение ИИ', expanded=True):
                st.markdown(f'**Объяснение:** {decision.get("explanation", "Нет данных")}')
                st.markdown(f'**Совет:** {res.get("advice", "Нет данных")}')
            st.subheader('📈 Сравнение спектров')
            etalons_data = get_etalons_dict()
            lamp_spectrum = etalons_data.pop("Источник", None)
            new_spectrum = __import__('data_reader').read_spectrum(data_new_path)
            new_normalized_spectrum = normalize_spectrum(new_spectrum, lamp_spectrum)
            normalize_etalons = {name: normalize_spectrum(spec, lamp_spectrum) for name, spec in etalons_data.items()}
            st.markdown('#### Сравнение с другими эталонами:')
            option_list = list(normalize_etalons.keys())
            closest_etalon = decision.get('closest_etalon')
            default_index = option_list.index(closest_etalon) if closest_etalon in option_list else 0
            selected_etalon = st.selectbox('Выберите эталон для сравнения:', option_list, index=default_index)
            if selected_etalon:
                fig = plot_analizer(new_normalized_spectrum, selected_etalon, normalize_etalons[selected_etalon])
                st.pyplot(fig)
            
            # Блок сохранения в базу эталонов
            st.markdown('---')
            st.subheader('💾 Сохранить в базу эталонов')
            
            # Показываем форму только если эталон еще не сохранен
            if not st.session_state.etalon_saved:
                with st.expander('Добавить этот спектр в базу эталонов'):
                    st.info('Если этот спектр представляет новый цвет, вы можете сохранить его как эталон для будущих анализов.')
                    
                    # Предлагаем имя из AI-анализа
                    suggested_name = decision.get('file_name_en', '').lower()
                    etalon_name_input = st.text_input(
                        'Введите имя эталона (латиницей, например: purple, violet, dark_blue):',
                        value=suggested_name,
                        key='etalon_name_input'
                    )
                    
                    col_save1, col_save2 = st.columns([1, 3])
                    with col_save1:
                        if st.button('💾 Сохранить эталон', type='primary', use_container_width=True):
                            if etalon_name_input.strip():
                                success, message, filename = save_as_etalon(data_new_path, etalon_name_input.strip())
                                if success:
                                    st.session_state.etalon_saved = True
                                    st.success(f'✅ {message}')
                                    st.balloons()
                                    time.sleep(5)
                                    st.rerun()
                                else:
                                    st.error(f'❌ {message}')
                            else:
                                st.warning('⚠️ Пожалуйста, введите имя эталона')
                    with col_save2:
                        st.caption(f'Файл будет сохранен как: data_{etalon_name_input.strip().lower()}.txt')
            else:
                st.success('✅ Эталон уже сохранен для этого спектра')
                

        
            
            

with tab2:
   st.subheader("📖 База эталонов")
   st.write("Вот все эталонные спектры, которые мы используем для анализа:")
   etalons_data = get_etalons_dict()
   lamp_spectrum = etalons_data.pop("Источник", None) 
   if etalons_data and lamp_spectrum:
      normalized = {name: normalize_spectrum(spec, lamp_spectrum) for name, spec in etalons_data.items()}
      etalon_to_plot = st.selectbox("Выберите эталон для просмотра:", list(normalized.keys()))

      if etalon_to_plot:
          fig = plot_single(normalized[etalon_to_plot], etalon_to_plot)
          st.pyplot(fig)
      with st.expander("Показать все эталоны на одном графике"):
          figall = plot_all_etalons(normalized)
          st.pyplot(figall)
          
      
   else:
      st.warning("Не удалось загрузить эталонные спектры. Проверьте файлы в папке data/.")



st.markdown("---")
st.write("Проект Яхниной С.А. 2025")
