from __future__ import annotations

from pathlib import Path

import pymew as pm

from sdk import Process, SdkError, process
from src.app import App
from src.config import Config

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config.ini"


def main() -> int:
    config = Config.load(CONFIG_PATH)

    if not pm.mem.exists(Process.GAME_PROCESS):
        print(f"{Process.GAME_PROCESS} is not running")
        return 1

    try:
        process.open()
    except SdkError as exc:
        print(exc)
        return 1

    try:
        App(config).run()
    except KeyboardInterrupt:
        pass
    except SdkError as exc:
        print(exc)
        return 1
    finally:
        config.save(CONFIG_PATH)
        process.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
