from __future__ import annotations

import configparser
from dataclasses import dataclass
from pathlib import Path

__all__ = ["Color", "EspSettings", "AimbotSettings", "MenuSettings", "Config"]

Color = tuple[int, int, int, int]


@dataclass(slots=True)
class EspSettings:
    enabled: bool = True
    show_teammates: bool = False
    show_vehicles: bool = True
    snaplines: bool = True
    bones: bool = True
    health_bar: bool = True
    names: bool = True
    distance: bool = True
    classes: bool = True
    box_style: str = "corner"
    box_thickness: float = 1.1
    text_size: float = 12.0
    enemy_color: Color = (235, 72, 72, 255)
    visible_color: Color = (90, 220, 130, 255)
    team_color: Color = (90, 160, 235, 255)
    snapline_color: Color = (230, 235, 245, 255)
    bone_color: Color = (235, 72, 72, 255)
    bone_visible_color: Color = (90, 220, 130, 255)


@dataclass(slots=True)
class AimbotSettings:
    enabled: bool = False
    disable_in_vehicle: bool = False
    mode: str = "smooth"
    key: str = "right"
    smooth: float = 3.0
    gain: float = 1.0
    fov: float = 160.0
    max_distance: float = 500.0
    visible_only: bool = True
    include_team: bool = False
    draw_fov: bool = True


@dataclass(slots=True)
class MenuSettings:
    fps: int = 144
    menu_key: str = "insert"
    exit_key: str = "end"


class Config:
    def __init__(self) -> None:
        self.esp = EspSettings()
        self.aimbot = AimbotSettings()
        self.menu = MenuSettings()

    @staticmethod
    def _bool(value: str | None, default: bool) -> bool:
        if value is None:
            return default
        return value.strip().lower() in ("1", "true", "yes", "on")

    @staticmethod
    def _int(value: str | None, default: int) -> int:
        try:
            return int(value) if value is not None else default
        except ValueError:
            return default

    @staticmethod
    def _float(value: str | None, default: float) -> float:
        try:
            return float(value) if value is not None else default
        except ValueError:
            return default

    @staticmethod
    def _color(value: str | None, default: Color) -> Color:
        if not value:
            return default
        try:
            parts = [int(part.strip()) for part in value.split(",")]
        except ValueError:
            return default
        if len(parts) not in (3, 4):
            return default
        if len(parts) == 3:
            parts.append(255)
        return (
            max(0, min(255, parts[0])),
            max(0, min(255, parts[1])),
            max(0, min(255, parts[2])),
            max(0, min(255, parts[3])),
        )

    @staticmethod
    def _color_text(color: Color) -> str:
        return f"{color[0]},{color[1]},{color[2]},{color[3]}"

    def apply(self, parser: configparser.ConfigParser) -> None:
        if parser.has_section("esp"):
            section = parser["esp"]
            esp = self.esp
            esp.enabled = self._bool(section.get("enabled"), esp.enabled)
            esp.show_teammates = self._bool(section.get("show_teammates"), esp.show_teammates)
            esp.show_vehicles = self._bool(section.get("show_vehicles"), esp.show_vehicles)
            esp.snaplines = self._bool(section.get("snaplines"), esp.snaplines)
            esp.bones = self._bool(section.get("bones"), esp.bones)
            esp.health_bar = self._bool(section.get("health_bar"), esp.health_bar)
            esp.names = self._bool(section.get("names"), esp.names)
            esp.distance = self._bool(section.get("distance"), esp.distance)
            esp.classes = self._bool(section.get("classes"), esp.classes)
            esp.box_style = section.get("box_style", esp.box_style)
            esp.box_thickness = self._float(section.get("box_thickness"), esp.box_thickness)
            esp.text_size = self._float(section.get("text_size"), esp.text_size)
            esp.enemy_color = self._color(section.get("enemy_color"), esp.enemy_color)
            esp.visible_color = self._color(section.get("visible_color"), esp.visible_color)
            esp.team_color = self._color(section.get("team_color"), esp.team_color)
            esp.snapline_color = self._color(section.get("snapline_color"), esp.snapline_color)
            esp.bone_color = self._color(section.get("bone_color"), esp.bone_color)
            esp.bone_visible_color = self._color(section.get("bone_visible_color"), esp.bone_visible_color)

        if parser.has_section("aimbot"):
            section = parser["aimbot"]
            aim = self.aimbot
            aim.enabled = self._bool(section.get("enabled"), aim.enabled)
            aim.disable_in_vehicle = self._bool(section.get("disable_in_vehicle"), aim.disable_in_vehicle)
            aim.mode = section.get("mode", aim.mode)
            aim.key = section.get("key", aim.key)
            aim.smooth = self._float(section.get("smooth"), aim.smooth)
            aim.gain = self._float(section.get("gain"), aim.gain)
            aim.fov = self._float(section.get("fov"), aim.fov)
            aim.max_distance = self._float(section.get("max_distance"), aim.max_distance)
            aim.visible_only = self._bool(section.get("visible_only"), aim.visible_only)
            aim.include_team = self._bool(section.get("include_team"), aim.include_team)
            aim.draw_fov = self._bool(section.get("draw_fov"), aim.draw_fov)

        if parser.has_section("menu"):
            section = parser["menu"]
            menu = self.menu
            menu.fps = self._int(section.get("fps"), menu.fps)
            menu.menu_key = section.get("menu_key", menu.menu_key)
            menu.exit_key = section.get("exit_key", menu.exit_key)

    @classmethod
    def load(cls, path: str | Path) -> "Config":
        config = cls()
        parser = configparser.ConfigParser()
        try:
            parser.read(path, encoding="utf-8")
        except (OSError, configparser.Error):
            return config
        config.apply(parser)
        return config

    def save(self, path: str | Path) -> None:
        parser = configparser.ConfigParser()

        esp = self.esp
        parser["esp"] = {
            "enabled": str(esp.enabled),
            "show_teammates": str(esp.show_teammates),
            "show_vehicles": str(esp.show_vehicles),
            "snaplines": str(esp.snaplines),
            "bones": str(esp.bones),
            "health_bar": str(esp.health_bar),
            "names": str(esp.names),
            "distance": str(esp.distance),
            "classes": str(esp.classes),
            "box_style": esp.box_style,
            "box_thickness": str(esp.box_thickness),
            "text_size": str(esp.text_size),
            "enemy_color": self._color_text(esp.enemy_color),
            "visible_color": self._color_text(esp.visible_color),
            "team_color": self._color_text(esp.team_color),
            "snapline_color": self._color_text(esp.snapline_color),
            "bone_color": self._color_text(esp.bone_color),
            "bone_visible_color": self._color_text(esp.bone_visible_color),
        }

        aim = self.aimbot
        parser["aimbot"] = {
            "enabled": str(aim.enabled),
            "disable_in_vehicle": str(aim.disable_in_vehicle),
            "mode": aim.mode,
            "key": aim.key,
            "smooth": str(aim.smooth),
            "gain": str(aim.gain),
            "fov": str(aim.fov),
            "max_distance": str(aim.max_distance),
            "visible_only": str(aim.visible_only),
            "include_team": str(aim.include_team),
            "draw_fov": str(aim.draw_fov),
        }

        menu = self.menu
        parser["menu"] = {
            "fps": str(menu.fps),
            "menu_key": menu.menu_key,
            "exit_key": menu.exit_key,
        }

        try:
            with open(path, "w", encoding="utf-8") as handle:
                parser.write(handle)
        except OSError:
            pass
