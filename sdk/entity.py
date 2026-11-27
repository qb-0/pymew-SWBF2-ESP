from __future__ import annotations

import math
from dataclasses import dataclass

import pymew as pm

from .structs import AttachedControllable, ClientPlayer, ClientSoldier, plausible_position

__all__ = ["Entity", "VEHICLE_BOX_HEIGHT", "SKELETON_LINKS"]

VEHICLE_BOX_HEIGHT = 2.2

SKELETON_LINKS = (
    (12, 7),
    (7, 6),
    (6, 1),
    (1, 0),
    (6, 2),
    (2, 4),
    (6, 3),
    (3, 5),
    (12, 8),
    (8, 10),
    (12, 9),
    (9, 11),
)


@dataclass(slots=True)
class Entity:
    address: int
    name: str
    team: int
    health: float
    max_health: float
    position: pm.vec3
    head_position: pm.vec3
    velocity: pm.vec3
    visible: bool
    in_vehicle: bool
    vehicle_name: str
    distance: float
    box_min: pm.vec3 | None = None
    box_max: pm.vec3 | None = None
    ws_class: str = ""
    bones: tuple[pm.vec3, ...] = ()

    @property
    def health_fraction(self) -> float:
        if self.max_health <= 0.0:
            return 0.0
        return max(0.0, min(1.0, self.health / self.max_health))

    @classmethod
    def build(
        cls,
        player: ClientPlayer,
        reference: pm.vec3 | None = None,
        allow_dead: bool = False,
    ) -> "Entity | None":
        vehicle = player.vehicle
        if vehicle is not None:
            return cls._from_vehicle(player, vehicle, reference)

        soldier = player.soldier
        if soldier is None:
            return None

        health, max_health = soldier.health
        if health <= 0.0 and not allow_dead:
            return None

        prediction = soldier.prediction
        if prediction is None:
            return None
        position = prediction.position
        if not plausible_position(position):
            return None

        component = soldier.bone_collision
        points = component.points if component is not None else ()

        head = soldier.head_at(position, points[0] if points else None)

        return cls(
            address=player.address(),
            name=player.name,
            team=int(player.team),
            health=float(health),
            max_health=float(max_health),
            position=position,
            head_position=head,
            velocity=prediction.velocity,
            visible=soldier.visible,
            in_vehicle=False,
            vehicle_name="",
            distance=cls._distance(reference, position) if reference is not None else 0.0,
            ws_class=soldier.ws_class,
            bones=cls._soldier_bones(points, position),
        )

    @classmethod
    def _from_vehicle(
        cls,
        player: ClientPlayer,
        vehicle: AttachedControllable,
        reference: pm.vec3 | None,
    ) -> "Entity | None":
        position = vehicle.position
        if not plausible_position(position):
            return None

        soldier = player.soldier
        health, max_health = vehicle.health
        if health <= 0.0 and soldier is not None:
            health, max_health = soldier.health

        velocity = vehicle.velocity
        if velocity is None and soldier is not None:
            velocity = soldier.velocity
        if velocity is None:
            velocity = pm.vec3(0.0, 0.0, 0.0)

        visible = soldier.visible if soldier is not None else True

        bounds = vehicle.bounds
        box_min = None
        box_max = None
        if bounds is not None:
            low, high = bounds
            height = high.y - low.y
            half = max(high.x - low.x, high.z - low.z) * 0.5
            box_min = pm.vec3(position.x - half, position.y - height, position.z - half)
            box_max = pm.vec3(position.x + half, position.y, position.z + half)
            head = pm.vec3(position.x, position.y - height * 0.5, position.z)
        else:
            head = pm.vec3(position.x, position.y + VEHICLE_BOX_HEIGHT, position.z)

        return cls(
            address=player.address(),
            name=player.name,
            team=int(player.team),
            health=float(health),
            max_health=float(max_health),
            position=position,
            head_position=head,
            velocity=velocity,
            visible=visible,
            in_vehicle=True,
            vehicle_name=vehicle.name,
            distance=cls._distance(reference, position) if reference is not None else 0.0,
            box_min=box_min,
            box_max=box_max,
            ws_class=soldier.ws_class if soldier is not None else "",
        )

    @staticmethod
    def _distance(a: pm.vec3, b: pm.vec3) -> float:
        dx = a.x - b.x
        dy = a.y - b.y
        dz = a.z - b.z
        return math.sqrt(dx * dx + dy * dy + dz * dz)

    @staticmethod
    def _soldier_bones(points: tuple[pm.vec3, ...], position: pm.vec3) -> tuple[pm.vec3, ...]:
        if len(points) != 15:
            return ()
        for point in points:
            if not all(math.isfinite(value) for value in (point.x, point.y, point.z)):
                return ()
            rise = point.y - position.y
            dx = point.x - position.x
            dz = point.z - position.z
            if not (-0.2 <= rise <= 2.4) or dx * dx + dz * dz > 4.0:
                return ()

        if not 0.4 < points[0].y - position.y < 2.3:
            return ()
        thigh = Entity._distance(points[8], points[10])
        if abs(thigh - Entity._distance(points[9], points[11])) > thigh * 0.15:
            return ()
        limit = thigh * 1.8
        for first, second in SKELETON_LINKS:
            if Entity._distance(points[first], points[second]) > limit:
                return ()
        return points
