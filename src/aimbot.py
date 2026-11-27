from __future__ import annotations

import math
import random
import time
from dataclasses import dataclass

import pymew as pm

from sdk import Camera, Entity

from .config import AimbotSettings

__all__ = ["Aimbot"]

SMOOTH_MIN = 0.5
SMOOTH_MAX = 50.0
TAU_AT_MIN = 0.006
TAU_AT_MAX = 0.9

MAX_STEP = 4000.0
TRACK_MAX_STEP = 150.0
TRACK_DEADZONE = 2.0
STALL_LIMIT = 10

_ACCENT = (255, 78, 78, 235)
_IDLE = (220, 225, 235, 110)
_BLACK = (0, 0, 0, 200)


@dataclass(slots=True)
class _Pick:
    entity: Entity
    error: float


class Aimbot:
    def __init__(self, settings: AimbotSettings) -> None:
        self.settings = settings
        self._last_time = 0.0
        self._last_target = 0
        self._last_camera: tuple[float, ...] | None = None
        self._awaiting = False
        self._stalled = 0

    @staticmethod
    def _response_alpha(
        param: float,
        param_min: float,
        param_max: float,
        tau_at_min: float,
        tau_at_max: float,
        dt: float,
    ) -> float:
        span = param_max - param_min
        t = 0.0 if span <= 0 else (param - param_min) / span
        t = max(0.0, min(1.0, t))
        tau = tau_at_min * math.pow(tau_at_max / tau_at_min, t)
        if tau < 0.001:
            tau = 0.001
        return max(0.0, min(1.0, 1.0 - math.exp(-dt / tau)))

    @staticmethod
    def _jitter(step: int) -> int:
        if step == 0:
            return 0
        return step + random.randint(-1, 1)

    @classmethod
    def _bounded(cls, value: float, limit: float) -> int:
        if not math.isfinite(value):
            return 0
        step = int(round(max(-limit, min(limit, value))))
        return max(-int(limit), min(int(limit), cls._jitter(step)))

    @staticmethod
    def _changed(a: tuple[float, ...], b: tuple[float, ...]) -> bool:
        return any(abs(x - y) > 1.0e-5 for x, y in zip(a, b))

    def _disengage(self) -> None:
        self._last_time = 0.0
        self._last_target = 0
        self._last_camera = None
        self._awaiting = False
        self._stalled = 0

    def _dt(self) -> float:
        now = time.perf_counter()
        dt = 1.0 / 144.0
        if self._last_time > 0.0:
            since = now - self._last_time
            if 0.0 < since < 0.25:
                dt = max(0.0005, min(0.05, since))
        self._last_time = now
        return dt

    @staticmethod
    def _fingerprint(camera: Camera) -> tuple[float, ...]:
        pos = camera.position
        fwd = camera.forward
        return (pos.x, pos.y, pos.z, fwd[0], fwd[1], fwd[2])

    def _pick(
        self,
        entities: list[Entity],
        local_team: int,
        camera: Camera,
        width: float,
        height: float,
    ) -> _Pick | None:
        settings = self.settings
        center_x = width * 0.5
        center_y = height * 0.5
        fov = settings.fov * width / 1920.0 if settings.fov > 0.0 else 0.0

        picks: list[_Pick] = []
        for entity in entities:
            if entity.in_vehicle or entity.health <= 0.0:
                continue
            if settings.visible_only and not entity.visible:
                continue
            if not settings.include_team and entity.team == local_team:
                continue
            if settings.max_distance > 0.0 and entity.distance > settings.max_distance:
                continue

            screen = camera.world_to_screen(entity.head_position)
            if screen is None:
                continue
            dx = screen.x - center_x
            dy = screen.y - center_y
            error = math.hypot(dx, dy)
            if fov > 0.0 and error > fov:
                continue
            picks.append(_Pick(entity, error))

        if not picks:
            return None

        best = min(picks, key=lambda pick: pick.error)
        if self._last_target:
            for pick in picks:
                if pick.entity.address == self._last_target:
                    return pick
        return best

    def _smooth_step(self, camera: Camera, aim_point: tuple[float, float, float], dt: float) -> tuple[int, int]:
        settings = self.settings
        gain = settings.gain if settings.gain > 0.0 else 1.0
        yaw, pitch = camera.angle_to(aim_point)
        alpha = self._response_alpha(settings.smooth, SMOOTH_MIN, SMOOTH_MAX, TAU_AT_MIN, TAU_AT_MAX, dt)
        ppr = camera.pixels_per_radian
        dx = self._bounded(yaw * alpha * ppr * gain, MAX_STEP)
        dy = self._bounded(-pitch * alpha * ppr * gain, MAX_STEP)
        return (dx, dy)

    def _track_step(
        self,
        camera: Camera,
        aim_point: tuple[float, float, float],
        width: float,
        height: float,
        dt: float,
    ) -> tuple[int, int]:
        settings = self.settings
        screen = camera.world_to_screen(aim_point)
        if screen is None:
            return (0, 0)

        error_x = screen.x - width * 0.5
        error_y = screen.y - height * 0.5
        if not (math.isfinite(error_x) and math.isfinite(error_y)):
            return (0, 0)
        if abs(error_x) <= TRACK_DEADZONE and abs(error_y) <= TRACK_DEADZONE:
            return (0, 0)

        gain = settings.gain if settings.gain > 0.0 else 1.0
        alpha = self._response_alpha(settings.smooth, SMOOTH_MIN, SMOOTH_MAX, TAU_AT_MIN, TAU_AT_MAX, dt)
        factor = max(0.0, min(0.85, alpha * gain))
        return (
            self._bounded(error_x * factor, TRACK_MAX_STEP),
            self._bounded(error_y * factor, TRACK_MAX_STEP),
        )

    def update(
        self,
        entities: list[Entity],
        local_team: int,
        camera: Camera | None,
        width: float,
        height: float,
        blocked: bool = False,
        in_vehicle: bool = False,
    ) -> Entity | None:
        settings = self.settings
        if not settings.enabled or blocked or camera is None:
            self._disengage()
            return None
        if settings.disable_in_vehicle and in_vehicle:
            self._disengage()
            return None

        try:
            key_down = pm.input.mouse_down(settings.key)
        except Exception:
            return None
        if not key_down:
            self._disengage()
            return None

        fingerprint = self._fingerprint(camera)
        if self._last_camera is not None:
            if self._changed(self._last_camera, fingerprint):
                self._stalled = 0
                self._awaiting = False
            elif self._awaiting:
                self._stalled += 1
                self._awaiting = False
        self._last_camera = fingerprint
        if self._stalled >= STALL_LIMIT:
            return None

        pick = self._pick(entities, local_team, camera, width, height)
        if pick is None:
            self._last_target = 0
            return None

        self._last_target = pick.entity.address
        head = pick.entity.head_position
        aim_point = (head.x, head.y, head.z)
        dt = self._dt()

        if settings.mode == "track":
            dx, dy = self._track_step(camera, aim_point, width, height, dt)
        else:
            dx, dy = self._smooth_step(camera, aim_point, dt)

        if dx == 0 and dy == 0:
            self._awaiting = False
            return pick.entity

        try:
            pm.input.mouse_move(dx, dy, relative=True)
        except Exception:
            return None
        self._awaiting = True
        return pick.entity

    def draw_fov(self, width: float, height: float, has_target: bool) -> None:
        settings = self.settings
        if not settings.draw_fov or settings.fov <= 0.0:
            return
        radius = settings.fov * width / 1920.0
        if radius <= 1.0:
            return
        color = _ACCENT if has_target else _IDLE
        pm.draw.circle(
            width * 0.5,
            height * 0.5,
            radius,
            pm.color.get(color),
            fill=False,
            thick=1.2,
            outline=True,
            outline_color=pm.color.get(_BLACK),
            outline_thick=0.6,
        )
