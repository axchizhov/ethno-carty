"""Генерация треугольников-стрелок как Polygon-features вдоль LineString.

Используется в build_pmtiles_vectors.py для морских путей, кочевых миграций
и крупных рек. Подход через text-symbol с line-placement не работает,
потому что demotiles glyphs не содержат блоков U+25xx (▶) и U+21xx (→).

Алгоритм:
1. Идём по сегментам линии, накапливая длину (в градусах).
2. Каждые `interval_deg` градусов вставляем равнобедренный треугольник,
   вершина которого направлена по касательной.
3. Размер треугольника = `size_deg` (в градусах долготы / широты).

Все геометрии в EPSG:4326. На больших широтах размеры искажаются —
для качественной разведки этого достаточно.
"""
from __future__ import annotations

import math


def _segment_arrows(
    coords: list[list[float]],
    interval_deg: float,
    size_deg: float,
) -> list[list[list[float]]]:
    """Возвращает список треугольников: каждый — [[x1,y1],[x2,y2],[x3,y3],[x1,y1]]."""
    if len(coords) < 2:
        return []
    triangles: list[list[list[float]]] = []
    cum = 0.0
    next_at = interval_deg
    for i in range(len(coords) - 1):
        x0, y0 = coords[i][0], coords[i][1]
        x1, y1 = coords[i + 1][0], coords[i + 1][1]
        dx, dy = x1 - x0, y1 - y0
        seg_len = math.hypot(dx, dy)
        if seg_len < 1e-9:
            continue
        ux, uy = dx / seg_len, dy / seg_len
        # Перпендикуляр (направо от движения)
        nx, ny = -uy, ux
        seg_start = cum
        while next_at < seg_start + seg_len:
            t = next_at - seg_start
            cx = x0 + ux * t
            cy = y0 + uy * t
            # Tip — вперёд, основание — назад
            tip_x = cx + ux * (size_deg * 0.6)
            tip_y = cy + uy * (size_deg * 0.6)
            base_left_x = cx - ux * (size_deg * 0.4) + nx * (size_deg * 0.4)
            base_left_y = cy - uy * (size_deg * 0.4) + ny * (size_deg * 0.4)
            base_right_x = cx - ux * (size_deg * 0.4) - nx * (size_deg * 0.4)
            base_right_y = cy - uy * (size_deg * 0.4) - ny * (size_deg * 0.4)
            triangles.append([
                [tip_x, tip_y],
                [base_left_x, base_left_y],
                [base_right_x, base_right_y],
                [tip_x, tip_y],
            ])
            next_at += interval_deg
        cum += seg_len
    return triangles


def linestring_to_arrows(
    geom: dict,
    interval_deg: float = 4.0,
    size_deg: float = 0.7,
    inherit_props: dict | None = None,
) -> list[dict]:
    """Принимает GeoJSON-геометрию (LineString или MultiLineString) и
    возвращает список Feature-объектов с типом Polygon (треугольники).

    inherit_props — словарь свойств, которые будут скопированы в каждое
    новое arrow-feature; в каждое также добавляется feature_kind="arrow".
    """
    out: list[dict] = []
    g = geom or {}
    typ = g.get("type")
    if typ == "LineString":
        line_groups = [g.get("coordinates", [])]
    elif typ == "MultiLineString":
        line_groups = g.get("coordinates", []) or []
    else:
        return out

    base_props = dict(inherit_props or {})
    base_props["feature_kind"] = "arrow"

    for coords in line_groups:
        for tri in _segment_arrows(coords, interval_deg, size_deg):
            out.append({
                "type": "Feature",
                "geometry": {"type": "Polygon", "coordinates": [tri]},
                "properties": dict(base_props),
            })
    return out
