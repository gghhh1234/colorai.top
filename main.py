import flet as ft
import asyncio

from backend.data_reader import parse_spectrum_bytes, prepare_spectrum
from backend.data_etalons import get_etalons_dict
from frontend.charts import (single_spectrum_chart, etalons_chart,
                             line_chart, comparison_chart)
from backend.auth import hashpin, verify
from backend.ai_analyzer import analyze_spectrum
from backend.config import load_env_file
from backend.data_compare import (COLOR_HEX, analyze_local, common_wavelengths,
                                  curve_on_grid, valid_points)

TINT_COLORS = COLOR_HEX


async def main(page: ft.Page):
    load_env_file()
    

    state = {
        'raw': None,
        'name': '',
        'attempts': 0,
        'spectrum': None,
        'matches': [],
        'ai_result': None,
        'last': None,
        'selected_etalon': None,
        'lamp': None,
        'etalons': {},
        'unlocked': False,
    }

    prefs = ft.SharedPreferences()
    file_picker = ft.FilePicker()
    shareservice = ft.Share()
    page.services.append(file_picker)
    page.services.append(prefs)
    page.services.append(shareservice)
    page.enable_screenshots = True

    def toast(text):
        page.show_dialog(ft.SnackBar(content=ft.Text(text)))

    def card(content, color=None, border_radius=16):
        return ft.Container(
            content=content,
            padding=16,
            border_radius=border_radius,
            bgcolor=color or ft.Colors.SURFACE_CONTAINER_HIGHEST,
            animate=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
        )

    def swatch(hex_code):
        return ft.Container(
            width=22, height=22, border_radius=6,
            bgcolor=hex_code or ft.Colors.GREY_300,
            border=ft.Border.all(1, ft.Colors.with_opacity(0.3, ft.Colors.ON_SURFACE)),
        )

    def chart_width():
        width = page.width or 390
        return int(max(240, min(width - 72, 760)))

    def content_width():
        return int(min(max((page.width or 700) - 32, 280), 900))

    def transmittance_points(spectrum):
        # Лампа подбирается под режим съёмки самого спектра.
        if not spectrum:
            return []
        grid = common_wavelengths([spectrum])
        curve, _mode = curve_on_grid(spectrum, state['lamp'], grid)
        return valid_points(grid, curve)

    def result_text():
        result = state.get('ai_result') or {}
        if 'error' in result:
            return f"Спектроанализатор: образец «{state.get('name', '')}»\nОшибка ИИ: {result['error']}"
        decision = result.get('decision', {}) or {}
        matches = state.get('matches') or []
        lines = [f"Спектроанализатор: образец «{state.get('name', '')}»"]
        last = state.get('last') or {}
        if decision or last:
            lines.append(f'Цвет: {decision.get("identified_color") or last.get("colour", "-")}')
            lines.append(f'Ближайший эталон: {decision.get("closest_etalon_ru", "-")}')
        if matches:
            lines.append('Топ совпадений: ' + ', '.join(
                f'{name} ({score:.0%})' for name, score in matches
            ))
        return '\n'.join(lines)

    async def capture_result(do_share: bool):
        png = await page.take_screenshot(pixel_ratio=2)
        text = result_text()
        if do_share:
            try:
                await shareservice.share_files(
                    [ft.ShareFile.from_bytes(png, mime_type='image/png', name='spectrum.png')],
                    text=text,
                )
            except Exception:
                await shareservice.share_text(text)
        else:
            await file_picker.save_file(
                file_name='spectrum.png', src_bytes=png, allowed_extensions=['png']
            )

    async def toggletheme(e: ft.ControlEvent):
        await prefs.set('theme', 'dark' if page.theme_mode == ft.ThemeMode.LIGHT else 'light')
        page.theme_mode = (
            ft.ThemeMode.DARK
            if page.theme_mode == ft.ThemeMode.LIGHT
            else ft.ThemeMode.LIGHT
        )
        
        page.update()

    # state['lamp'] - ReferenceLibrary: по лампе на каждый режим съёмки.
    state['lamp'], state['etalons'] = get_etalons_dict()

    info = ft.Text('')
    selected_file = ft.Text('Файл не выбран')
    loading = ft.ProgressRing(visible=False)
    results_area = ft.Column(spacing=12)
    ai_area = ft.Column(spacing=12)

    etalon_info = ft.Text('Выберите эталон')
    etalon_chart = ft.Container(alignment=ft.Alignment.CENTER)
    all_chart_holder = ft.Container(alignment=ft.Alignment.CENTER)

    def show_etalon(name):
        spectrum = state['etalons'].get(name)
        if not spectrum:
            return
        state['selected_etalon'] = name
        wavelengths = [x for x, _ in spectrum]
        etalon_info.value = (
            f'{name}: {len(spectrum)} точек, '
            f'{min(wavelengths):.0f} - {max(wavelengths):.0f} нм'
        )
        etalon_chart.content = single_spectrum_chart(
            transmittance_points(spectrum), name, width=chart_width()
        )

    def show_all_etalons():
        series = [{
            'name': name,
            'points': transmittance_points(spectrum),
        } for name, spectrum in state['etalons'].items() if spectrum]
        all_chart_holder.content = line_chart(
            series, width=chart_width(), height=300, y_label='Пропускание'
        )

    def render_analysis():
        last = state.get('last')
        results_area.controls.clear()
        share_row.visible = bool(last and last['matches'])
        if not last or not last['matches']:
            results_area.controls.append(ft.Text(
                'Результаты появятся после анализа', italic=True,
                color=ft.Colors.ON_SURFACE_VARIANT))
            return

        matches = last['matches']
        grid = last['grid']
        best_name, best_score = matches[0]

        if last['method'] == 'эталон':
            how = f'похож на эталон «{best_name}» ({best_score:.0%})'
        else:
            how = 'оценка по форме спектра: похожего эталона нет'
        levels = last.get('levels') or {}
        hints = ' · '.join(f'{name} {value:.2f}' for name, value in levels.items())
        results_area.controls.append(card(ft.Row([
            ft.Container(
                width=48, height=48, border_radius=12,
                bgcolor=last['colour_hex'],
                border=ft.Border.all(
                    1, ft.Colors.with_opacity(0.3, ft.Colors.ON_SURFACE)),
            ),
            ft.Column([
                ft.Text('Цвет образца', size=14,
                        color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Text(last['colour'], size=20, weight=ft.FontWeight.BOLD),
                ft.Text(how, size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Text(f'сила полос (1 = самая сильная): {hints}', size=12,
                        color=ft.Colors.ON_SURFACE_VARIANT),
            ], spacing=2, expand=True),
        ], spacing=14, vertical_alignment=ft.CrossAxisAlignment.CENTER)))

        if not last['has_match']:
            results_area.controls.append(card(ft.Row([
                ft.Icon(ft.Icons.HELP_OUTLINE, color=ft.Colors.AMBER),
                ft.Text(f'Похожего эталона в базе нет. Лучший — «{best_name}», '
                        f'всего {best_score:.0%}. Цвет определён только по полосам '
                        f'({last["tint"]}); добавьте эталон с этим оттенком.',
                        size=14, expand=True),
            ], spacing=12, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                color=ft.Colors.with_opacity(0.12, ft.Colors.AMBER)))

        #results_area.controls.append(card(ft.Text('Ближайшие эталоны', size=16)))
        total = len(matches)
        row = ft.ResponsiveRow(spacing=12, run_spacing=12)
        row.controls.append(card(ft.Text('Ближайшие эталоны', size=16)))
        for place, (name, score) in enumerate(matches, start=1):
            item = card(ft.Row([
                ft.Text(f'{place}.', weight=ft.FontWeight.BOLD),
                ft.Text(name, expand=True),
                ft.Text(f'{score:.0%}', color=ft.Colors.ON_SURFACE_VARIANT),
            ]))
            wide = total == 1 or (total % 2 == 1 and place == total)
            item.col = {ft.ResponsiveRowBreakpoint.XS: 12 if wide else 6,
                        ft.ResponsiveRowBreakpoint.MD: 4}
            row.controls.append(item)
        results_area.controls.append(row)

        best_curve, _ = curve_on_grid(state['etalons'][best_name], state['lamp'], grid)
        results_area.controls.append(card(ft.Column([
            ft.Text(f'Сравнение с эталоном «{best_name}»', size=16),
            ft.Row([comparison_chart(
                valid_points(grid, last['curve']),
                valid_points(grid, best_curve),
                best_name,
                width=chart_width(),
            )], alignment=ft.MainAxisAlignment.CENTER),
        ], spacing=8)))

        for warning in last.get('warnings', []):
            results_area.controls.append(card(ft.Row([
                ft.Icon(ft.Icons.WARNING_AMBER, color=ft.Colors.AMBER, size=18),
                ft.Text(warning, size=13, expand=True),
            ])))

    def render_ai(result):
        ai_area.controls.clear()
        if not result or 'error' in result:
            msg = (result or {}).get('error', 'ИИ не дал ответа')
            ai_area.controls.append(card(ft.Row([
                ft.Icon(ft.Icons.ERROR_OUTLINE, color=ft.Colors.ERROR),
                ft.Text(f'ИИ недоступен: {msg}', size=13, expand=True),
            ])))
            return

        decision = result.get('decision', {}) or {}
        ai_area.controls.append(card(ft.Column([
            ft.Text('Заключение ИИ', size=16),
            ft.Row([
                swatch(decision.get('identified_hex_code', '#999999')),
                ft.Text(decision.get('identified_color', '—'),
                        weight=ft.FontWeight.BOLD),
            ]),
            ft.Row([
                swatch(decision.get('closest_etalon_hex_code', '#999999')),
                ft.Text('Ближайший эталон: '
                        + decision.get('closest_etalon_ru', '—')),
            ]),
            ft.Text('Уверенность: ' + str(decision.get('confidence', '—'))),
            ft.Text(decision.get('explanation', '')),
            ft.Text(result.get('advice', ''), italic=True),
        ], spacing=8)))

    def on_etalons_select(e):
        show_etalon(e.control.value)
        page.update()

    etalon_Dropdown = ft.Dropdown(
        label='Эталон',
        value=next(iter(state['etalons']), None),
        options=[ft.DropdownOption(key=n, text=n) for n in state['etalons']],
        on_select=on_etalons_select,
        border=ft.OutlineInputBorder(border_radius=12),
    )

    # ------------------------------------------------------------------
    # Сброс всех «держателей графиков» и результатов анализа.
    # Вызывается при каждом новом выборе файла, чтобы на экране
    # не оставались результаты предыдущего анализа.
    # ------------------------------------------------------------------
    def reset_analysis():
        state['matches'] = []
        state['ai_result'] = None
        state['last'] = None
        ai_area.controls.clear()
        loading.visible = False
        analyze_button.disabled = False
        render_analysis()  # очищает results_area, скрывает share_row

    async def choose_file(e):
        # Сбрасываем результаты анализа ДО открытия диалога выбора файла,
        # чтобы не оставалось данных от прошлого образца.
        reset_analysis()
        page.update()

        files = await file_picker.pick_files(
            allowed_extensions=["txt"],
            with_data=True,
        )
        if not files:
            return
        f = files[0]
        raw = f.bytes
        if raw is None and f.path:
            with open(f.path, 'rb') as fh:
                raw = fh.read()
        if not raw:
            toast('Не удалось прочитать файл')
            return

        spectrum = parse_spectrum_bytes(raw)
        if not spectrum:
            toast('Выбранный файл не является спектром')
            return

        state['raw'], state['name'] = raw, f.name
        state['spectrum'] = spectrum
        selected_file.value = f'{f.name} ({f.size} bytes)'
        info.value = f'точек: {len(spectrum)}'
        page.update()

    async def analyze(e):
        spectrum = state.get('spectrum')
        if not spectrum:
            toast('Сначала выберите файл со спектром')
            return

        local = analyze_local(spectrum, state['etalons'], state['lamp'])
        if 'error' in local:
            toast(local['error'])
            return

        state['matches'] = local['matches']
        state['last'] = local
        state['ai_result'] = None
        ai_area.controls.clear()
        render_analysis()
        page.update()

        loading.visible = True
        analyze_button.disabled = True
        page.update()
        try:
            result = await analyze_spectrum(
                spectrum, state['etalons'], state['lamp'], local=local)
        except Exception as ex:
            result = {'error': str(ex)}
        finally:
            loading.visible = False
            analyze_button.disabled = False

        state['ai_result'] = result
        if 'error' in result:
            toast(f"ИИ недоступен: {result['error']}")
        render_ai(result)
        page.update()

    async def share_result(e):
        await capture_result(do_share=True)

    async def save_result(e):
        await capture_result(do_share=False)

    analyze_button = ft.FilledButton('Проанализировать', icon=ft.Icons.AUTO_AWESOME)
    share_button = ft.FilledTonalButton('Поделиться', icon=ft.Icons.SHARE)
    save_button = ft.OutlinedButton('Сохранить', icon=ft.Icons.DOWNLOAD)
    analyze_button.on_click = analyze
    share_button.on_click = share_result
    save_button.on_click = save_result

    choose_button = ft.FilledButton(
        'Выбрать файл', icon=ft.Icons.UPLOAD_FILE, on_click=choose_file
    )

    action_row = ft.ResponsiveRow(
        [choose_button, analyze_button], spacing=12, run_spacing=12
    )

    share_row = ft.ResponsiveRow(
        [share_button, save_button], visible=False, spacing=12, run_spacing=12
    )

    tab1 = ft.Column(
        [
            card(ft.Text('Загрузите файл .txt с новым спектром для анализа', size=16)),
            action_row,
            selected_file,
            info,
            loading,
            results_area,
            ai_area,
            share_row,
        ],
        spacing=16, expand=True,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        scroll=ft.ScrollMode.HIDDEN,
    )

    tab2 = ft.Column(
        [
            card(ft.Text('База эталонов', size=16)),
            etalon_Dropdown,
            etalon_info,
            etalon_chart,
            ft.Text(
                'Пропускание = свет через образец / свет через лампу (для каждого '
                'режима съёмки — своя лампа). Значения выше 1 для пробирки с '
                'жидкостью нормальны: она работает как линза. Участки, где лампа '
                'почти не светит, на графике не показываются.',
                size=12, color=ft.Colors.ON_SURFACE_VARIANT),
            card(ft.Column([
                ft.Text('Все эталоны на одном графике', size=16),
                all_chart_holder,
            ], spacing=8)),
        ],
        spacing=16, expand=True,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        scroll=ft.ScrollMode.HIDDEN,

    )

    app_view = ft.Tabs(
        length=2, expand=True,
        content=ft.Column(
            expand=True,
            controls=[
                ft.TabBar(tabs=[
                    ft.Tab(label="Анализ", icon=ft.Icons.SCIENCE, height=50),
                    ft.Tab(label="База эталонов", icon=ft.Icons.PALETTE,height=50),
                ]),
                ft.TabBarView(controls=[tab1, tab2], expand=True),
            ],
        ),
    )

    app_holder = ft.Container(content=app_view, expand=True)

    pinfield = ft.TextField(
        label='PIN-код', password=True, can_reveal_password=True,
        width=260, autofocus=True,
    )
    pinrepeat = ft.TextField(
        label='повторите пинкод', password=True,
        can_reveal_password=True, width=260, visible=False,
    )
    lockmessage = ft.Text('', color=ft.Colors.ERROR, size=13)
    authtitle = ft.Text('Введите PIN-код', size=20, weight=ft.FontWeight.BOLD)
    authhint = ft.Text('приложение заблокировано', size=13)
    authbutton = ft.FilledButton(ft.Text('Войти'), width=260)

    auth_card = ft.Container(
        content=ft.Column(
            controls=[
                ft.Icon(ft.Icons.LOCK_OUTLINE, size=44, color=ft.Colors.PRIMARY),
                authtitle, authhint, pinfield, pinrepeat, lockmessage, authbutton,
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=12, tight=True,
        ),
        padding=28, border_radius=24,
        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
        shadow=ft.BoxShadow(
            blur_radius=24,
            color=ft.Colors.with_opacity(0.2, ft.Colors.BLACK),
        ),
    )

    async def openapp():
        state['unlocked'] = True
        page.controls.clear()
        page.appbar = appbar
        app_holder.width = content_width()
        page.padding = 16
        page.add(app_holder)
        page.update()

    async def showauth(setup):
        pinfield.value = ''
        pinrepeat.value = ''
        pinrepeat.visible = setup
        pinfield.disabled = False
        authbutton.disabled = False
        lockmessage.value = ''
        authtitle.value = 'Придумайте PIN-код' if setup else 'Введите PIN-код'
        authhint.value = 'Минимум 4 символа' if setup else 'приложение заблокировано'
        authbutton.content = ft.Text('Сохранить' if setup else 'Войти')
        page.controls.clear()
        page.appbar = None
        page.add(auth_card)
        page.update()

    async def wrongattempt():
        state['attempts'] += 1
        left = 3 - state['attempts']
        if left > 0:
            lockmessage.value = f'Неверный пин, осталось попыток: {left}'
            page.update()
            return
        lockmessage.value = 'Слишком много попыток. Подождите 30 секунд'
        pinfield.disabled = True
        authbutton.disabled = True
        page.update()
        await asyncio.sleep(30)
        state['attempts'] = 0
        pinfield.disabled = False
        authbutton.disabled = False
        lockmessage.value = ''
        page.update()

    async def submit_pin(e):
        store = await prefs.get('app_pin')
        pin = (pinfield.value or '').strip()
        if len(pin) < 4:
            lockmessage.value = 'PIN должен быть не короче 4 символов'
            page.update()
            return
        if store is None:
            if pin != (pinrepeat.value or '').strip():
                lockmessage.value = 'PIN-коды не совпадают'
                page.update()
                return
            await prefs.set('app_pin', hashpin(pin))
            toast('PIN-код сохранен')
        else:
            if not verify(pin, store):
                await wrongattempt()
                return
        state['attempts'] = 0
        await openapp()

    authbutton.on_click = submit_pin

    async def lock(e=None):
        state['raw'] = None
        state['name'] = ''
        state['spectrum'] = None
        state['last'] = None
        state['ai_result'] = None
        state['unlocked'] = False
        store = await prefs.get('app_pin')
        await showauth(setup=store is None)

    appbar = ft.AppBar(
        toolbar_height=36,
        title=ft.Container(content=ft.Text('Спектроанализатор', weight=ft.FontWeight.BOLD, size=16),height=36,alignment=ft.Alignment.CENTER_LEFT),
        center_title=False,
        bgcolor=ft.Colors.SURFACE,
        actions=[
            ft.IconButton(icon=ft.Icons.LOCK, tooltip='заблокировать', on_click=lock),
            ft.IconButton(icon=ft.Icons.DARK_MODE, on_click=toggletheme),
        ],
    )

    def on_resize(e):
        if state.get('unlocked'):
            app_holder.width = content_width()
        if state.get('selected_etalon'):
            show_etalon(state['selected_etalon'])
        show_all_etalons()
        render_analysis()
        page.update()

    page.on_resize = on_resize

    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.theme_mode = ft.ThemeMode.DARK if await prefs.get('theme') == 'dark' else ft.ThemeMode.LIGHT
    page.padding = 20
    page.fonts = {
        'MontserratAlternates-Regular': 'fonts/MontserratAlternates-Regular.ttf'
    }
    page.theme = ft.Theme(
        color_scheme_seed=ft.Colors.DEEP_PURPLE,
        use_material3=True,
        font_family='MontserratAlternates-Regular',
        scrollbar_theme=ft.ScrollbarTheme(thickness=0.0,thumb_visibility=False)
    )
    page.dark_theme = ft.Theme(
        color_scheme_seed=ft.Colors.PINK_300,
        use_material3=True,
        font_family='MontserratAlternates-Regular',
        scrollbar_theme=ft.ScrollbarTheme(thickness=0.0,thumb_visibility=False)
    )
    page.window.height = 400
    page.window.width = 700

    first_name = next(iter(state['etalons']), None)
    if first_name:
        show_etalon(first_name)
    show_all_etalons()

    store = await prefs.get('app_pin')
    await showauth(setup=store is None)


if __name__ == '__main__':
    ft.run(main, assets_dir='assets')