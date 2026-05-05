"""Глобальные константы геометрии региона исследования."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BBox:
    west: float
    south: float
    east: float
    north: float

    def as_tuple(self) -> tuple[float, float, float, float]:
        return (self.west, self.south, self.east, self.north)


BBOX = BBox(west=-180.0, south=-60.0, east=180.0, north=85.0)
