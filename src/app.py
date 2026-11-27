from __future__ import annotations

import time
from datetime import datetime
from pathlib import Path

import pymew as pm

from sdk import Game, SdkError, process

from .aimbot import Aimbot
from .config import Config
from .esp import EspRenderer
from .menu import Menu, MenuState

__all__ = ["App"]


class App:
    def __init__(self, config: Config) -> None:
        self.config = config
        self.game: Game | None = None
        self.esp = EspRenderer(config.esp)
        self.aimbot = Aimbot(config.aimbot)
        self.menu = Menu(config)
        self._last_warning = 0.0
        self._last_warning_text = ""
        self._shot_pending = False

    def _request_screenshot(self) -> None:
        self._shot_pending = True

    def _warn(self, text: str) -> None:
        now = time.monotonic()
        if text != self._last_warning_text or now - self._last_warning > 5.0:
            print(text)
            self._last_warning = now
            self._last_warning_text = text

    def _screenshot(self, overlay: pm.Overlay) -> None:
        path = Path.cwd() / f"swbf2_{datetime.now():%Y%m%d_%H%M%S}.png"
        try:
            overlay.screenshot(str(path))
        except Exception as exc:
            self._warn(f"screenshot failed: {exc}")
            return
        print(f"screenshot: {path}")

    def _scan(self) -> bool:
        try:
            self.game = Game.scan()
        except SdkError as exc:
            self._warn(str(exc))
            return False
        print("sdk: ClientGameContext static " f"{self.game.context_address:#x}, " f"StaticGameRenderer static {self.game.renderer_address:#x}")
        return True

    def run(self) -> None:
        config = self.config
        while not self._scan():
            time.sleep(2.0)

        try:
            overlay = pm.overlay.open(
                target=process.pid(),
                fps=config.menu.fps,
                title="SWBF2",
                exit_key=config.menu.exit_key,
                track=True,
                taskbar=False,
                log_level="error",
                imgui_bundle=True,
                imgui_key=config.menu.menu_key,
            )
        except Exception as exc:
            self._warn(f"cannot open overlay: {exc}")
            return

        with overlay as ov:
            self.menu.setup()
            pm.hotkey.bind("ctrl+f12", self._request_screenshot)

            while ov.loop():
                if not process.alive():
                    break

                width = float(ov.width())
                height = float(ov.height())

                try:
                    local, entities = self.game.entities(include_team=config.esp.show_teammates)
                except Exception as exc:
                    self._warn(f"entity snapshot failed: {exc}")
                    local, entities = None, []

                try:
                    camera = self.game.camera(width, height)
                except Exception:
                    camera = None

                menu_open = ov.imgui_active()
                local_team = local.team if local is not None else -1

                target = self.aimbot.update(
                    entities,
                    local_team,
                    camera,
                    width,
                    height,
                    blocked=menu_open or not ov.active(),
                    in_vehicle=bool(local and local.in_vehicle),
                )

                if camera is not None:
                    self.esp.draw(camera, local_team, entities, width, height)
                    if config.aimbot.enabled:
                        self.aimbot.draw_fov(width, height, target is not None)

                if menu_open:
                    self.menu.draw(
                        MenuState(
                            fps=ov.fps(),
                            entities=len(entities),
                            in_vehicle=bool(local and local.in_vehicle),
                            vehicle_name=local.vehicle_name if local else "",
                            ready=self.game.ready,
                        )
                    )

                if self._shot_pending:
                    self._shot_pending = False
                    self._screenshot(ov)

            pm.hotkey.unbind("ctrl+f12")
