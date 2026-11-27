from __future__ import annotations

import pymew as pm

from sdk import Camera, Entity, SKELETON_LINKS

from .config import EspSettings

__all__ = ["EspRenderer"]


class EspRenderer:
    _BLACK = pm.color.get((0, 0, 0, 210))
    _BLACK_SOFT = pm.color.get((0, 0, 0, 160))
    _WHITE = pm.color.get((240, 244, 250, 255))
    _HP_HIGH = pm.color.get((96, 220, 130, 255))
    _HP_MID = pm.color.get((244, 205, 96, 255))
    _HP_LOW = pm.color.get((235, 80, 80, 255))

    def __init__(self, settings: EspSettings) -> None:
        self.settings = settings

    def _screen_box(self, camera: Camera, entity: Entity) -> tuple[float, float, float, float] | None:
        low = entity.box_min
        high = entity.box_max
        if entity.in_vehicle and low is not None and high is not None:
            world_height = high.y - low.y
            if world_height <= 0.01:
                return None
            center_x = (low.x + high.x) * 0.5
            center_z = (low.z + high.z) * 0.5
            bottom = camera.world_to_screen((center_x, low.y, center_z))
            top = camera.world_to_screen((center_x, high.y, center_z))
            if bottom is None or top is None:
                return None
            box_height = max(4.0, abs(bottom.y - top.y))
            world_width = max(high.x - low.x, high.z - low.z)
            box_width = max(3.0, min(box_height * world_width / world_height, 8192.0))
            center = (bottom.x + top.x) * 0.5
            return (center - box_width * 0.5, min(bottom.y, top.y), box_width, box_height)

        feet = camera.world_to_screen(entity.position)
        head = camera.world_to_screen(entity.head_position)
        if feet is None or head is None:
            return None
        top = min(feet.y, head.y)
        bottom = max(feet.y, head.y)
        box_height = max(4.0, bottom - top)
        box_width = max(3.0, min(box_height * 0.45, 400.0))
        center = (feet.x + head.x) * 0.5
        return (center - box_width * 0.5, top, box_width, box_height)

    def _health_color(self, fraction: float) -> int:
        if fraction > 0.66:
            return self._HP_HIGH
        if fraction > 0.33:
            return self._HP_MID
        return self._HP_LOW

    def _draw_skeleton(self, camera: Camera, entity: Entity, color: int, alpha: int) -> None:
        bones = entity.bones
        if len(bones) != 15:
            return

        points = [camera.world_to_screen((bone.x, bone.y, bone.z)) for bone in bones]
        outline = pm.color.fade(self._BLACK, alpha / 255.0)
        thick = max(1.0, self.settings.box_thickness)

        for first, second in SKELETON_LINKS:
            start = points[first]
            end = points[second]
            if start is None or end is None:
                continue
            pm.draw.line(start.x, start.y, end.x, end.y, color, thick=thick, outline=True, outline_color=outline, outline_thick=1.0)

        for knee in (10, 11):
            start = points[knee]
            joint = bones[knee]
            if start is None or not 0.1 < joint.y - entity.position.y < 1.0:
                continue
            foot = camera.world_to_screen((joint.x, entity.position.y + 0.05, joint.z))
            if foot is None:
                continue
            pm.draw.line(start.x, start.y, foot.x, foot.y, color, thick=thick, outline=True, outline_color=outline, outline_thick=1.0)

    def draw(
        self,
        camera: Camera,
        local_team: int,
        entities: list[Entity],
        width: float,
        height: float,
    ) -> None:
        settings = self.settings
        if not settings.enabled:
            return

        for entity in entities:
            if entity.in_vehicle and not settings.show_vehicles:
                continue

            screen = self._screen_box(camera, entity)
            if screen is None:
                continue
            x, top, box_width, box_height = screen
            if box_height > height * 4.0:
                continue
            bottom = top + box_height
            if x + box_width < 0 or x > width or bottom < 0 or top > height:
                continue

            same_team = entity.team == local_team
            if same_team:
                base = settings.team_color
            elif entity.visible:
                base = settings.visible_color
            else:
                base = settings.enemy_color

            vehicle = entity.in_vehicle
            alpha = 0 if vehicle else base[3]
            box = pm.draw.entity_box(
                x,
                top,
                box_width,
                box_height,
                pm.color.get((*base[:3], alpha)),
                style=settings.box_style,
                fill=0.0 if vehicle else 0.12,
                thick=settings.box_thickness,
                outline=not vehicle,
                outline_color=pm.color.fade(self._BLACK, alpha / 255.0),
                outline_thick=1.0,
            )

            bar_thick = 4.0 if vehicle else max(2.0, box_width * 0.08)
            bar_gap = 2.0 if vehicle else 4.0
            if settings.health_bar and entity.max_health > 0.0:
                box.add_bar(
                    "top" if vehicle else "left",
                    self._health_color(entity.health_fraction),
                    value=max(0.0, entity.health),
                    max=entity.max_health,
                    thick=bar_thick,
                    gap=bar_gap,
                    length=1.0,
                    align="center" if vehicle else "top",
                )

            name = entity.name or "player"
            if vehicle and entity.vehicle_name:
                name = f"{name} [{entity.vehicle_name}]"

            if vehicle:
                lines: list[str] = []
                if settings.names:
                    lines.append(name)
                if settings.distance:
                    lines.append(f"{entity.distance:.0f}m")
                if lines:
                    box.add_text(
                        "top",
                        lines,
                        self._WHITE,
                        size=settings.text_size,
                        gap=bar_gap + bar_thick + 3.0,
                    )
            else:
                if settings.names:
                    box.add_text(
                        "top",
                        name,
                        self._WHITE,
                        size=settings.text_size,
                        gap=2.0,
                    )

                if settings.distance or (settings.classes and entity.ws_class):
                    lower: list[str] = []
                    if settings.distance:
                        lower.append(f"{entity.distance:.0f}m")
                    if settings.classes and entity.ws_class:
                        lower.append(entity.ws_class)
                    box.add_text(
                        "bottom",
                        lower,
                        self._WHITE,
                        size=max(9.0, settings.text_size - 1.0),
                        gap=2.0,
                    )

            if settings.snaplines:
                box.add_snapline(
                    "bottom",
                    pm.color.get(settings.snapline_color),
                    source="center",
                    style="solid",
                    thick=1.0,
                    outline=True,
                    outline_color=pm.color.fade(self._BLACK_SOFT, settings.snapline_color[3] / 255.0),
                )

            box.draw()

            if settings.bones and not vehicle and entity.bones:
                if same_team:
                    bone = settings.team_color
                elif entity.visible:
                    bone = settings.bone_visible_color
                else:
                    bone = settings.bone_color
                self._draw_skeleton(camera, entity, pm.color.get(bone), bone[3])
