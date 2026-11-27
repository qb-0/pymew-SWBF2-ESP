from __future__ import annotations

from typing import Any

import pymew as pm

__all__ = ["SdkError", "Process", "process"]


class SdkError(RuntimeError):
    pass


class Process:
    GAME_PROCESS = "starwarsbattlefrontii.exe"

    MIN_ADDRESS = 0x0000_0000_0001_0000
    MAX_ADDRESS = 0x0000_7FFF_FFFF_FFFF

    def __init__(self, handle: Any | None = None) -> None:
        self.handle = handle
        self._module_range: tuple[int, int] | None = None

    def open(self, name: str | None = None) -> "Process":
        target = name or self.GAME_PROCESS
        if not pm.mem.exists(target):
            raise SdkError(f"process {target!r} is not running")
        try:
            handle = pm.mem.open(target)
        except Exception as exc:
            raise SdkError(f"cannot open process {target!r}: {exc}") from exc
        return self.use(handle)

    def use(self, handle: Any) -> "Process":
        self.handle = handle
        self._module_range = None
        return self

    def close(self) -> None:
        handle = self.handle
        self.handle = None
        self._module_range = None
        if handle is not None:
            try:
                handle.close()
            except Exception:
                pass

    @property
    def attached(self) -> bool:
        return self.handle is not None

    def __getattr__(self, name: str) -> Any:
        handle = self.__dict__.get("handle")
        if handle is None:
            raise AttributeError(name)
        return getattr(handle, name)

    @classmethod
    def is_address(cls, value: Any) -> bool:
        return isinstance(value, int) and cls.MIN_ADDRESS <= value <= cls.MAX_ADDRESS

    def read(self, address: int, type_desc: Any) -> Any:
        handle = self.handle
        if handle is None:
            return None
        try:
            return handle.read(address, type_desc)
        except Exception:
            return None

    def scan(self, pattern: str, module: str = "", first: bool = False):
        if self.handle is None:
            raise SdkError("no game process attached")
        name = module or self.GAME_PROCESS
        try:
            return self.handle.scan(pattern, name, first)
        except Exception as exc:
            raise SdkError(f"AOB scan failed: {exc}") from exc

    def module_range(self) -> tuple[int, int]:
        if self._module_range is not None:
            return self._module_range
        if self.handle is None:
            return (0, 0)
        try:
            modules = self.handle.modules()
        except Exception:
            return (0, 0)

        chosen = None
        for module in modules:
            if module.name.lower() == self.GAME_PROCESS:
                chosen = module
                break
        if chosen is None and modules:
            chosen = max(modules, key=lambda module: module.size)
        if chosen is None:
            return (0, 0)

        self._module_range = (chosen.base, chosen.end)
        return self._module_range

    def in_module(self, address: int) -> bool:
        base, end = self.module_range()
        return base != 0 and base <= address < end


process = Process()
