from __future__ import annotations

import flet as ft
import flet.canvas as cv

# Фирменная палитра приложения.
PALETTE = [
    ft.Colors.PINK_300,
    ft.Colors.DEEP_PURPLE,
    ft.Colors.CYAN,
    ft.Colors.AMBER,
    ft.Colors.LIGHT_GREEN,
    ft.Colors.ORANGE,
    ft.Colors.BLUE,
]


def _nice_max(value: float):
    """Округляет верхнюю границу оси вверх до «красивого» числа."""
    if value <= 0:
        return 1.0
    magnitude = 10 ** (len(str(int(value))) - 1)
    return (int(value / magnitude) + 1) * magnitude


def line_chart(
    series: list[dict],
    width: int = 640,
    height: int = 300,
    x_label: str = "Длина волны, нм",
    y_label: str = "Интенсивность",
    fill_first: bool = False,
):
    """Рисует линейный график.
        series: список словарей `{"name": str, "points": [(x, y), ...],
            "color": необязательно}`.
        width/height: размеры канваса в пикселях.
        fill_first: залить область под первым графиком градиентом.
    """
    # Отступы: слева и снизу место под подписи осей.
    left, right, top, bottom = 52, 20, 44, 34
    plot_w = width - left - right
    plot_h = height - top - bottom

    # Границы данных.
    all_x: list[float] = []
    all_y: list[float] = []
    for item in series:
        for x, y in item["points"]:
            all_x.append(x)
            all_y.append(y)

    if not all_x or not all_y:
        return cv.Canvas(
            width=width,
            height=height,
            shapes=[
                cv.Text(
                    left + 10,
                    top + plot_h / 2,
                    "Нет данных для графика",
                    style=ft.TextStyle(size=14, color=ft.Colors.ON_SURFACE_VARIANT),
                )
            ],
        )

    x_min, x_max = min(all_x), max(all_x)
    y_min, y_max = 0.0, _nice_max(max(all_y))
    if x_max <= x_min:
        x_max = x_min + 1

    def px(x: float):
        return left + (x - x_min) / (x_max - x_min) * plot_w

    def py(y: float):
        return top + plot_h - (y - y_min) / (y_max - y_min) * plot_h

    grid_color = ft.Colors.with_opacity(0.18, ft.Colors.ON_SURFACE)
    axis_color = ft.Colors.with_opacity(0.55, ft.Colors.ON_SURFACE)
    label_style = ft.TextStyle(size=10, color=ft.Colors.ON_SURFACE_VARIANT)

    shapes: list[cv.Shape] = []

    # Горизонтальная сетка + подписи оси Y.
    for i in range(6):
        frac = i / 5
        y_value = y_min + (y_max - y_min) * frac
        y_px = py(y_value)
        shapes.append(cv.Line(left, y_px, left + plot_w, y_px,
                              paint=ft.Paint(color=grid_color, stroke_width=1)))
        shapes.append(cv.Text(left - 8, y_px, f"{y_value:.2g}",
                              style=label_style, alignment=ft.Alignment.CENTER_RIGHT))

    # Вертикальная сетка + подписи оси X.
    for i in range(6):
        frac = i / 5
        x_value = x_min + (x_max - x_min) * frac
        x_px = px(x_value)
        shapes.append(cv.Line(x_px, top, x_px, top + plot_h,
                              paint=ft.Paint(color=grid_color, stroke_width=1)))
        shapes.append(cv.Text(x_px, top + plot_h + 6, f"{x_value:.0f}",
                              style=label_style, alignment=ft.Alignment.TOP_CENTER))

    # Оси.
    shapes.append(cv.Line(left, top, left, top + plot_h,
                          paint=ft.Paint(color=axis_color, stroke_width=2)))
    shapes.append(cv.Line(left, top + plot_h, left + plot_w, top + plot_h,
                          paint=ft.Paint(color=axis_color, stroke_width=2)))

    # Подписи осей.
    shapes.append(cv.Text(left + plot_w / 2, height - 14, x_label,
                          style=label_style, alignment=ft.Alignment.CENTER))

    # Сами графики.
    first_color = None
    for index, item in enumerate(series):
        points = item["points"]
        if not points:
            continue
        color = item.get("color") or PALETTE[index % len(PALETTE)]
        if first_color is None:
            first_color = color

        if fill_first and index == 0:
            area = [cv.Path.MoveTo(px(points[0][0]), py(y_min))]
            area += [cv.Path.LineTo(px(x), py(y)) for x, y in points]
            area.append(cv.Path.LineTo(px(points[-1][0]), py(y_min)))
            area.append(cv.Path.Close())
            shapes.append(cv.Path(
                elements=area,
                paint=ft.Paint(
                    style=ft.PaintingStyle.FILL,
                    gradient=ft.LinearGradient(
                        begin=ft.Alignment.TOP_CENTER,
                        end=ft.Alignment.BOTTOM_CENTER,
                        colors=[
                            ft.Colors.with_opacity(0.35, color),
                            ft.Colors.with_opacity(0.02, color),
                        ],
                    ),
                ),
            ))

        shapes.append(cv.Points(
            points=[ft.Offset(px(x), py(y)) for x, y in points],
            point_mode=cv.PointMode.POLYGON,
            paint=ft.Paint(color=color, stroke_width=2.5,
                           stroke_cap=ft.StrokeCap.ROUND,
                           style=ft.PaintingStyle.STROKE),
        ))

    # Легенда (только если графиков больше одного).
    if len([s for s in series if s["points"]]) > 1:
        legend_x = left + 8
        legend_y = top - 6
        for index, item in enumerate(series):
            if not item["points"]:
                continue
            color = item.get("color") or PALETTE[index % len(PALETTE)]
            shapes.append(cv.Line(legend_x, legend_y, legend_x + 18, legend_y,
                                  paint=ft.Paint(color=color, stroke_width=3)))
            shapes.append(cv.Text(legend_x + 24, legend_y, item["name"],
                                  style=label_style,
                                  alignment=ft.Alignment.CENTER_LEFT))
            legend_x += 30 + len(item["name"]) * 7

    return cv.Canvas(width=width, height=height, shapes=shapes)


def single_spectrum_chart(points: list, name: str, width: int = 640,
                          height: int = 260, ylabel = 'Пропускание'):
    """График одного спектра с градиентной заливкой."""
    return line_chart(
        [{"name": name, "points": points, "color": ft.Colors.PINK_300}],
        width=width,
        height=height,
        fill_first=True,
        y_label= ylabel
    )


def etalons_chart(etalons: dict[str, list], width: int = 640,
                  height: int = 320):
    """График «все эталоны на одном»."""
    series = [
        {"name": name, "points": points}
        for name, points in etalons.items()
        if points
    ]
    return line_chart(series, width=width, height=height)

def comparison_chart(new_points, etalon_points, etalon_name, width=640, height=300):
    return line_chart([
        {"name": "Новый спектр", "points": new_points, "color": ft.Colors.PINK_300},
        {"name": f"Эталон {etalon_name}", "points": etalon_points, "color": ft.Colors.CYAN},
    ], width=width, height=height, y_label="Пропускание")
