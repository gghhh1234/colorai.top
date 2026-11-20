import flet as ft
from backend.data_reader import parse_spectrum_bytes
from backend.data_etalons import get_etalons_dict
from frontend.charts import single_spectrum_chart, etalons_chart
from backend.auth import hashpin, verify
import asyncio


async def main(page: ft.Page):
    def toggletheme(e: ft.ControlEvent):
        page.theme_mode = (
            ft.ThemeMode.DARK
            if page.theme_mode == ft.ThemeMode.LIGHT
            else ft.ThemeMode.LIGHT
        )
        page.update()

    async def lock(e=None):
        state['raw'] = None
        state['name'] = ''
        store = await prefs.get('app_pin')
        await showauth(setup=store is None)

    def toast(text):
        page.show_dialog(ft.SnackBar(content=ft.Text(text)))

    def card(content, color=None, border_radius=16):
        return ft.Container(
            content=content,
            padding=16,
            border_radius=border_radius,
            bgcolor=color or ft.Colors.SURFACE_CONTAINER_HIGHEST,
            shadow=ft.BoxShadow(
                blur_radius=16,
                color=ft.Colors.with_opacity(0.16, ft.Colors.BLACK),
            ),
            animate=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
        )

    appbar = ft.AppBar(
        title=ft.Text('Спектроанализатор', weight=ft.FontWeight.BOLD),
        center_title=False,
        bgcolor=ft.Colors.SURFACE,
        actions=[
            ft.IconButton(icon=ft.Icons.LOCK, tooltip='заблокировать', on_click=lock),
            ft.IconButton(icon=ft.Icons.DARK_MODE, on_click=toggletheme),
        ],
    )

    state = {'raw': None, 'name': '', 'attempts': 0}

    info = ft.Text('')
    file_picker = ft.FilePicker()
    prefs = ft.SharedPreferences()

    async def choose_file(e):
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
        selected_file.value = f'{f.name} ({f.size} bytes)'
        info.value = f'точек: {len(spectrum)}'
        page.update()

    page.services.append(file_picker)
    page.services.append(prefs)

    shareservice = ft.Share()
    page.services.append(shareservice)
    page.enable_screenshots = True

    def result_text():
        result = state.get('ai_result') or {}
        decision = result.get('decision', {})
        matches = state.get('matches') or []
        lines = [f"Спектроанализатор: образец «{state.get('name', '')}»"]
        if decision:
            lines.append(f'Цвет: {decision.get("identified_color", "-")}')
            lines.append(f'Ближайший эталон: {decision.get("closest_etalon_ru", "-")}')
        if matches:
            lines.append('Топ совпадений: ' +', '.join(
                f'{name} ({score:.0%})' for name, score in matches
            ))
        return '\n'.join(lines)
        
             

    async def capture_result(share):
        png = await page.take_screenshot(pixel_ratio=2)
        text = result_text()
        if share:
            try:
                await shareservice.share_files([ft.ShareFile.from_bytes(png, mime_type='image/png', name='spectrum.png')], text = text)
            except:
                await shareservice.share_text(text)
        else:
            await file_picker.save_file(file_name='spectrum.png', src_bytes=png, allowed_extensions=['png'])

    pinfield = ft.TextField(
        label='PIN-код',
        password=True,
        can_reveal_password=True,
        width=260,
        autofocus=True,
    )
    pinrepeat = ft.TextField(
        label='повторите пинкод',
        password=True,
        can_reveal_password=True,
        width=260,
        visible=False,
    )
    lockmessage = ft.Text('', color=ft.Colors.ERROR, size=13)
    authtitle = ft.Text('Введите PIN-код', size=20, weight=ft.FontWeight.BOLD)
    authhint = ft.Text('приложение заблокировано', size=13)
    authbutton = ft.FilledButton(ft.Text('Войти'), width=260)

    auth_card = ft.Container(
        content=ft.Column(
            controls=[
                ft.Icon(ft.Icons.LOCK_OUTLINE, size=44, color=ft.Colors.PRIMARY),
                authtitle,
                authhint,
                pinfield,
                pinrepeat,
                lockmessage,
                authbutton,
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=12,
            tight=True,
        ),
        padding=28,
        border_radius=24,
        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
        shadow=ft.BoxShadow(
            blur_radius=24,
            color=ft.Colors.with_opacity(0.2, ft.Colors.BLACK),
        ),
    )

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

    async def openapp():
        page.controls.clear()
        page.appbar = appbar
        page.add(content)
        page.update()

    async def showauth(setup):
        pinfield.value = ''
        pinrepeat.value = ''
        pinrepeat.visible = setup
        pinfield.disabled = False
        authbutton.disabled = False
        lockmessage.value = ''
        authtitle.value = 'Придумайте PIN-код' if setup else 'Введите PIN-код'
        authhint.value = (
            'Минимум 4 символа' if setup else 'приложение заблокировано'
        )
        authbutton.content = ft.Text('Сохранить' if setup else 'Войти')
        page.controls.clear()
        page.appbar = None
        page.add(auth_card)
        page.update()

    authbutton.on_click = submit_pin

    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 20
    page.fonts = {
        'MontserratAlternates-Regular': 'fonts/MontserratAlternates-Regular.ttf'
    }
    page.theme = ft.Theme(
        color_scheme_seed=ft.Colors.DEEP_PURPLE,
        use_material3=True,
        font_family='MontserratAlternates-Regular',
    )
    page.dark_theme = ft.Theme(
        color_scheme_seed=ft.Colors.PINK_300,
        use_material3=True,
        font_family='MontserratAlternates-Regular',
    )

    all_etalons = get_etalons_dict()
    state['lamp'] = all_etalons.get('Источник')
    state['etalons'] = {
        name: data for name, data in all_etalons.items() if name != 'Источник'
    }

    etalon_info = ft.Text('Выберете эталон')

    def on_etalons_select(e):
        name = e.control.value
        spectrum = state['etalons'].get(name)
        if not spectrum:
            return
        wave_lengths = [x for x, _ in spectrum]
        etalon_info.value = (
            f'{name}: {len(spectrum)} точек, '
            f'{max(wave_lengths) - min(wave_lengths)} нм'
        )
        page.update()

    etalon_Dropdown = ft.Dropdown(
        label='Эталон',
        value=next(iter(state['etalons']), None),
        options=[ft.DropdownOption(key=n, text=n) for n in state['etalons']],
        on_select=on_etalons_select,
    )

    selected_file = ft.Text('Файл не выбран')

    tab1 = ft.Column(
        [
            card(
                ft.Text(
                    'Загрузите файл .txt с новым спектром для анализа',
                    size=16,
                )
            ),
            ft.FilledButton(
                'Выбрать файл',
                icon=ft.Icons.UPLOAD_FILE,
                on_click=choose_file,
            ),
            selected_file,
            info,
            ft.FilledButton('Проанализировать', icon=ft.Icons.AUTO_AWESOME),
        ],
        spacing=16,
    )

    tab2 = ft.Column(
        [
            card(ft.Text('База эталонов', size=16)),
            etalon_Dropdown,
            etalon_info,
            ft.Text('Все эталоны на одном графике', size=16),
        ],
        spacing=16,
    )

    page.window.height = 400
    page.window.width = 700

    content = ft.Tabs(
        length=2,
        expand=True,
        content=ft.Column(
            expand=True,
            controls=[
                ft.TabBar(
                    tabs=[
                        ft.Tab(label="Анализ", icon=ft.Icons.SCIENCE),
                        ft.Tab(label="База эталонов", icon=ft.Icons.PALETTE),
                    ],
                ),
                ft.TabBarView(
                    controls=[tab1, tab2],
                    expand=True,
                ),
            ],
        ),
    )

    store = await prefs.get('app_pin')
    await showauth(setup=store is None)


if __name__ == '__main__':
    ft.run(main, assets_dir='assets')