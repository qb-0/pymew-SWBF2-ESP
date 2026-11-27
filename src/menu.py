from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from imgui_bundle import ImVec2, ImVec4, imgui
from imgui_bundle import icons_fontawesome_6 as icons

from .config import AimbotSettings, Config, EspSettings

__all__ = ["Menu", "MenuState"]


@dataclass(slots=True)
class MenuState:
    fps: int = 0
    entities: int = 0
    in_vehicle: bool = False
    vehicle_name: str = ""
    ready: bool = False


class Menu:
    _ICON_ESP = icons.ICON_FA_EYE
    _ICON_AIM = icons.ICON_FA_CROSSHAIRS

    _UI_FONT_SIZE = 14.0
    _ICON_FONT_SIZE = 17.0

    _NAV_WIDTH = 46.0
    _NAV_HEIGHT = 40.0

    _BG = ImVec4(0.075, 0.066, 0.055, 0.97)
    _CHILD = ImVec4(0.106, 0.094, 0.080, 1.0)
    _FRAME = ImVec4(0.153, 0.137, 0.116, 1.0)
    _FRAME_HOVER = ImVec4(0.204, 0.184, 0.156, 1.0)
    _FRAME_ACTIVE = ImVec4(0.243, 0.220, 0.184, 1.0)
    _ACCENT = ImVec4(0.894, 0.816, 0.667, 1.0)
    _ACCENT_SOFT = ImVec4(0.749, 0.667, 0.514, 1.0)
    _ACCENT_DIM = ImVec4(0.894, 0.816, 0.667, 0.16)
    _ACCENT_DIM_H = ImVec4(0.894, 0.816, 0.667, 0.28)
    _TEXT = ImVec4(0.929, 0.898, 0.851, 1.0)
    _MUTED = ImVec4(0.604, 0.561, 0.494, 1.0)
    _WARN = ImVec4(0.851, 0.643, 0.255, 1.0)
    _OK = ImVec4(0.561, 0.749, 0.498, 1.0)
    _BORDER = ImVec4(0.259, 0.231, 0.192, 0.85)

    def __init__(self, config: Config) -> None:
        self.config = config
        self.tab = 0
        self._font = None
        self._icon_font = None
        self._fonts_loaded = False

    def setup(self) -> None:
        if self._fonts_loaded:
            return
        self._fonts_loaded = True

        import imgui_bundle

        assets = Path(imgui_bundle.__file__).parent / "assets" / "fonts"
        fonts = imgui.get_io().fonts
        self._font = fonts.add_font_from_file_ttf(str(assets / "Roboto" / "Roboto-Regular.ttf"), self._UI_FONT_SIZE)
        self._icon_font = fonts.add_font_from_file_ttf(str(assets / "Font_Awesome_6_Free-Solid-900.otf"), self._ICON_FONT_SIZE)

    def _push_style(self) -> tuple[int, int]:
        colors = 0
        variables = 0

        def color(index, value) -> None:
            nonlocal colors
            imgui.push_style_color(index, value)
            colors += 1

        def var(index, value) -> None:
            nonlocal variables
            imgui.push_style_var(index, value)
            variables += 1

        color(imgui.Col_.window_bg, self._BG)
        color(imgui.Col_.child_bg, self._CHILD)
        color(imgui.Col_.popup_bg, self._BG)
        color(imgui.Col_.frame_bg, self._FRAME)
        color(imgui.Col_.frame_bg_hovered, self._FRAME_HOVER)
        color(imgui.Col_.frame_bg_active, self._FRAME_ACTIVE)
        color(imgui.Col_.button, self._FRAME)
        color(imgui.Col_.button_hovered, self._FRAME_HOVER)
        color(imgui.Col_.button_active, self._FRAME_ACTIVE)
        color(imgui.Col_.header, self._FRAME)
        color(imgui.Col_.header_hovered, self._FRAME_HOVER)
        color(imgui.Col_.header_active, self._FRAME_ACTIVE)
        color(imgui.Col_.check_mark, self._ACCENT)
        color(imgui.Col_.slider_grab, self._ACCENT)
        color(imgui.Col_.slider_grab_active, self._ACCENT)
        color(imgui.Col_.scrollbar_bg, self._CHILD)
        color(imgui.Col_.scrollbar_grab, self._FRAME_HOVER)
        color(imgui.Col_.scrollbar_grab_hovered, self._FRAME_ACTIVE)
        color(imgui.Col_.scrollbar_grab_active, self._FRAME_ACTIVE)
        color(imgui.Col_.text_selected_bg, self._ACCENT_DIM_H)
        color(imgui.Col_.text, self._TEXT)
        color(imgui.Col_.text_disabled, self._MUTED)
        color(imgui.Col_.border, self._BORDER)
        color(imgui.Col_.separator, self._BORDER)

        var(imgui.StyleVar_.window_rounding, 12.0)
        var(imgui.StyleVar_.child_rounding, 8.0)
        var(imgui.StyleVar_.frame_rounding, 6.0)
        var(imgui.StyleVar_.grab_rounding, 6.0)
        var(imgui.StyleVar_.popup_rounding, 8.0)
        var(imgui.StyleVar_.scrollbar_rounding, 6.0)
        var(imgui.StyleVar_.window_padding, ImVec2(16.0, 14.0))
        var(imgui.StyleVar_.frame_padding, ImVec2(10.0, 6.0))
        var(imgui.StyleVar_.item_spacing, ImVec2(10.0, 8.0))
        var(imgui.StyleVar_.child_border_size, 1.0)
        var(imgui.StyleVar_.window_border_size, 1.0)
        var(imgui.StyleVar_.frame_border_size, 1.0)
        return (colors, variables)

    @classmethod
    def _section(cls, title: str) -> None:
        imgui.dummy(ImVec2(0.0, 2.0))
        imgui.text_colored(cls._ACCENT_SOFT, title.upper())
        imgui.separator()
        imgui.dummy(ImVec2(0.0, 1.0))

    @staticmethod
    def _check(label: str, value: bool, tip: str = "") -> bool:
        _, value = imgui.checkbox(label, value)
        if tip and imgui.is_item_hovered():
            imgui.set_item_tooltip(tip)
        return value

    @classmethod
    def _check_row(
        cls,
        first: tuple[str, bool, str],
        second: tuple[str, bool, str],
    ) -> tuple[bool, bool]:
        column = max(120.0, (imgui.get_content_region_avail().x - 10.0) * 0.5)
        first_value = cls._check(*first)
        imgui.same_line(column)
        return (first_value, cls._check(*second))

    @staticmethod
    def _color_edit(label: str, rgba: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
        imgui.push_item_width(150.0)
        changed, value = imgui.color_edit4(
            label,
            [rgba[0] / 255.0, rgba[1] / 255.0, rgba[2] / 255.0, rgba[3] / 255.0],
            imgui.ColorEditFlags_.alpha_bar,
        )
        imgui.pop_item_width()
        if not changed:
            return rgba
        return (
            max(0, min(255, int(round(value[0] * 255.0)))),
            max(0, min(255, int(round(value[1] * 255.0)))),
            max(0, min(255, int(round(value[2] * 255.0)))),
            max(0, min(255, int(round(value[3] * 255.0)))),
        )

    def _nav_button(self, icon: str, label: str, index: int) -> None:
        selected = self.tab == index
        pushed = 0
        if selected:
            imgui.push_style_color(imgui.Col_.button, self._ACCENT_DIM)
            imgui.push_style_color(imgui.Col_.button_hovered, self._ACCENT_DIM_H)
            imgui.push_style_color(imgui.Col_.button_active, self._ACCENT_DIM)
            pushed = 3

        left = imgui.get_cursor_pos_x()
        imgui.push_font(self._icon_font, 0.0)
        if imgui.button(f"{icon}##nav{index}", ImVec2(self._NAV_WIDTH, self._NAV_HEIGHT)):
            self.tab = index
        imgui.pop_font()

        if pushed:
            imgui.pop_style_color(pushed)

        width = imgui.calc_text_size(label).x
        imgui.set_cursor_pos_x(left + max(0.0, (self._NAV_WIDTH - width) * 0.5))
        imgui.text_colored(self._ACCENT if selected else self._MUTED, label)
        imgui.dummy(ImVec2(0.0, 4.0))

    def _esp_tab(self, esp: EspSettings) -> None:
        self._section("Visibility")
        esp.enabled, esp.bones = self._check_row(
            ("Enable ESP", esp.enabled, "Master switch (F1)"),
            ("Bones", esp.bones, "Draw skeleton"),
        )
        esp.show_vehicles, esp.snaplines = self._check_row(
            ("Vehicle ESP", esp.show_vehicles, "Draw occupants at the vehicle position (F4)"),
            ("Snaplines", esp.snaplines, "Line from the screen centre to each box (F3)"),
        )
        esp.show_teammates = self._check("Teammates", esp.show_teammates, "Also draw players on your team")

        self._section("Box contents")
        esp.names, esp.health_bar = self._check_row(("Names", esp.names, ""), ("Health bar", esp.health_bar, ""))
        esp.distance, esp.classes = self._check_row(
            ("Distance", esp.distance, ""),
            ("Class", esp.classes, "Show the played class below the distance"),
        )

        self._section("Style")
        styles = ["line", "corner", "filled"]
        style_index = styles.index(esp.box_style) if esp.box_style in styles else 1
        imgui.push_item_width(170.0)
        changed, style_index = imgui.combo("Box style", style_index, styles)
        if changed:
            esp.box_style = styles[style_index]
        _, esp.box_thickness = imgui.slider_float("Thickness", esp.box_thickness, 0.5, 3.0, "%.2f")
        _, esp.text_size = imgui.slider_float("Text size", esp.text_size, 9.0, 18.0, "%.1f")
        imgui.pop_item_width()

        self._section("Colors")
        esp.enemy_color = self._color_edit("Enemy", esp.enemy_color)
        esp.visible_color = self._color_edit("Visible", esp.visible_color)
        esp.team_color = self._color_edit("Teammate", esp.team_color)
        esp.snapline_color = self._color_edit("Snapline", esp.snapline_color)
        esp.bone_color = self._color_edit("Bones", esp.bone_color)
        esp.bone_visible_color = self._color_edit("Bones visible", esp.bone_visible_color)

    def _aim_tab(self, aim: AimbotSettings) -> None:
        self._section("Controller")
        aim.enabled, aim.disable_in_vehicle = self._check_row(
            ("Enable aimbot", aim.enabled, "Hold the aim key to steer (F2)"),
            ("Deactivate in vehicle", aim.disable_in_vehicle, "Stop steering while you drive"),
        )

        modes = ["smooth", "track"]
        mode_index = modes.index(aim.mode) if aim.mode in modes else 0
        keys = ["right", "left", "middle", "x1", "x2"]
        key_index = keys.index(aim.key) if aim.key in keys else 0

        imgui.push_item_width(170.0)
        changed, mode_index = imgui.combo("Mode", mode_index, modes)
        if changed:
            aim.mode = modes[mode_index]
        changed, key_index = imgui.combo("Aim key", key_index, keys)
        if changed:
            aim.key = keys[key_index]
        _, aim.smooth = imgui.slider_float("Smooth", aim.smooth, 0.5, 50.0, "%.2f")
        _, aim.gain = imgui.slider_float("Gain", aim.gain, 0.1, 4.0, "%.2f")
        _, aim.fov = imgui.slider_float("FOV", aim.fov, 0.0, 600.0, "%.0f")
        _, aim.max_distance = imgui.slider_float("Max distance", aim.max_distance, 0.0, 1000.0, "%.0f")
        imgui.pop_item_width()

        self._section("Targeting")
        aim.visible_only, aim.include_team = self._check_row(
            ("Visible only", aim.visible_only, "Skip occluded players"),
            ("Include teammates", aim.include_team, "Only useful in FFA/testing"),
        )
        aim.draw_fov = self._check("Draw FOV", aim.draw_fov)

    def draw(self, state: MenuState) -> None:
        config = self.config
        io = imgui.get_io()
        width = 520.0
        height = min(700.0, max(440.0, io.display_size.y - 100.0))
        imgui.set_next_window_pos(
            ImVec2(
                max(0.0, (io.display_size.x - width) * 0.5),
                max(0.0, (io.display_size.y - height) * 0.5),
            ),
            imgui.Cond_.once,
        )
        imgui.set_next_window_size(ImVec2(width, height), imgui.Cond_.once)

        flags = imgui.WindowFlags_.no_title_bar | imgui.WindowFlags_.no_resize | imgui.WindowFlags_.no_saved_settings | imgui.WindowFlags_.no_collapse

        colors, variables = self._push_style()
        imgui.push_font(self._font, 0.0)
        try:
            if not imgui.begin_simple("##swbf2", flags):
                imgui.end()
                return

            imgui.text_colored(self._ACCENT, "PYMEW SWBF2")
            imgui.same_line(0.0, 8.0)
            status = f"{state.fps} fps   |   {state.entities} targets"
            if state.in_vehicle:
                status = f"{state.vehicle_name or 'vehicle'}   |   " + status
            status_width = imgui.calc_text_size(status).x
            avail = imgui.get_content_region_avail().x
            if avail > status_width:
                imgui.set_cursor_pos_x(imgui.get_cursor_pos().x + avail - status_width)
            imgui.text_colored(self._OK if state.ready else self._WARN, status)
            imgui.separator()

            imgui.begin_child("nav", ImVec2(74.0, 0.0), int(imgui.ChildFlags_.borders))
            self._nav_button(self._ICON_ESP, "ESP", 0)
            self._nav_button(self._ICON_AIM, "Aimbot", 1)
            imgui.end_child()

            imgui.same_line()
            imgui.begin_child("content", ImVec2(0.0, 0.0), int(imgui.ChildFlags_.borders))
            if not state.ready:
                imgui.text_colored(self._WARN, "waiting for a match ...")
                imgui.dummy(ImVec2(0.0, 4.0))
            if self.tab == 0:
                self._esp_tab(config.esp)
            else:
                self._aim_tab(config.aimbot)
            imgui.end_child()

            imgui.end()
        finally:
            if variables:
                imgui.pop_style_var(variables)
            if colors:
                imgui.pop_style_color(colors)
            imgui.pop_font()
