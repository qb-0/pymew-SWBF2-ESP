from __future__ import annotations

import math
from typing import Iterable

import pymew as pm

__all__ = ["Camera"]


class Camera:

    __slots__ = (
        "_m",
        "_pos",
        "_width",
        "_height",
        "_right",
        "_up",
        "_forward",
        "_focal",
    )

    @staticmethod
    def _dot(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
        return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]

    @staticmethod
    def _cross(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
        return (
            a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0],
        )

    @staticmethod
    def _normalize(
        v: tuple[float, float, float],
    ) -> tuple[float, float, float] | None:
        length = math.sqrt(Camera._dot(v, v))
        if not math.isfinite(length) or length < 1e-9:
            return None
        return (v[0] / length, v[1] / length, v[2] / length)

    @staticmethod
    def _xyz(point: Iterable[float] | pm.vec3) -> tuple[float, float, float]:
        try:
            return (float(point.x), float(point.y), float(point.z))
        except AttributeError:
            x, y, z = point
            return (float(x), float(y), float(z))

    def __init__(
        self,
        matrix: Iterable[float],
        position: Iterable[float] | pm.vec3,
        width: float,
        height: float,
    ) -> None:
        values = tuple(float(v) for v in matrix)
        if len(values) != 16 or not all(math.isfinite(v) for v in values):
            raise ValueError("camera matrix must be 16 finite floats")
        if not any(values):
            raise ValueError("camera matrix is empty")
        if not (width > 0 and height > 0):
            raise ValueError("camera needs a positive viewport")

        col0 = (values[0], values[4], values[8])
        col1 = (values[1], values[5], values[9])
        col3 = (values[3], values[7], values[11])

        right = self._normalize(col0)
        up = self._normalize(col1)
        forward = self._normalize(self._cross(col0, col1))
        if right is None or up is None or forward is None:
            raise ValueError("degenerate camera matrix")

        if self._dot(forward, col3) < 0:
            forward = (-forward[0], -forward[1], -forward[2])

        self._m = values
        self._pos = self._xyz(position)
        self._width = float(width)
        self._height = float(height)
        self._right = right
        self._up = up
        self._forward = forward
        self._focal = 0.5 * self._width * math.sqrt(self._dot(col0, col0))

    @property
    def position(self) -> pm.vec3:
        return pm.vec3(*self._pos)

    @property
    def width(self) -> float:
        return self._width

    @property
    def height(self) -> float:
        return self._height

    @property
    def right(self) -> tuple[float, float, float]:
        return self._right

    @property
    def up(self) -> tuple[float, float, float]:
        return self._up

    @property
    def forward(self) -> tuple[float, float, float]:
        return self._forward

    @property
    def pixels_per_radian(self) -> float:
        return self._focal

    def world_to_screen(self, point: Iterable[float] | pm.vec3) -> pm.vec2 | None:
        x, y, z = self._xyz(point)
        m = self._m

        w = m[3] * x + m[7] * y + m[11] * z + m[15]
        if not (w > 0.3):
            return None

        cx = m[0] * x + m[4] * y + m[8] * z + m[12]
        cy = m[1] * x + m[5] * y + m[9] * z + m[13]

        sx = self._width * 0.5 + self._width * 0.5 * cx / w
        sy = self._height * 0.5 - self._height * 0.5 * cy / w
        if not (math.isfinite(sx) and math.isfinite(sy)):
            return None
        return pm.vec2(sx, sy)

    def angle_to(self, point: Iterable[float] | pm.vec3) -> tuple[float, float]:
        px, py, pz = self._xyz(point)
        dx = px - self._pos[0]
        dy = py - self._pos[1]
        dz = pz - self._pos[2]

        direction = self._normalize((dx, dy, dz))
        if direction is None:
            return (0.0, 0.0)

        forward = self._dot(direction, self._forward)
        yaw = math.atan2(self._dot(direction, self._right), forward)
        pitch = math.atan2(self._dot(direction, self._up), forward)
        return (yaw, pitch)
