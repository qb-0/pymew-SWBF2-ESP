from __future__ import annotations

import math

from .camera import Camera
from .entity import Entity
from .process import SdkError, process
from .structs import (
    ClientGameContext,
    ClientPlayer,
    GameContext,
    GameRenderer,
    PlayerManager,
    StaticGameRenderer,
    plausible_position,
)

__all__ = [
    "CONTEXT_RVA",
    "CONTEXT_ANCHOR",
    "CONTEXT_ANCHOR_OFFSET",
    "RENDERER_RVA",
    "RENDERER_ANCHOR",
    "RENDERER_ANCHOR_OFFSET",
    "Game",
]

CONTEXT_RVA = 0x3DD7948
CONTEXT_ANCHOR = "80 5F 00 00 00"
CONTEXT_ANCHOR_OFFSET = 0x16

RENDERER_RVA = 0x3FFBE10
RENDERER_ANCHOR = "6F 12 83 3A 6F 12 83"
RENDERER_ANCHOR_OFFSET = 0x10


class Game:

    def __init__(self, context_address: int, renderer_address: int) -> None:
        self.context_address = context_address
        self.renderer_address = renderer_address

    @staticmethod
    def _plausible_matrix(matrix) -> bool:
        if len(matrix) != 16:
            return False
        values = [float(value) for value in matrix]
        if not all(math.isfinite(value) for value in values):
            return False
        forward = math.sqrt(values[3] * values[3] + values[7] * values[7] + values[11] * values[11])
        return 0.5 < forward < 2.0

    @staticmethod
    def _score_context(address: int) -> int:
        context = process.read(address, ClientGameContext)
        if context is None or not process.is_address(context.game_context_ptr):
            return 0
        game_context = context.game_context
        if game_context is not None and process.is_address(game_context.player_manager_ptr):
            return 2
        return 1

    @staticmethod
    def _score_renderer(address: int) -> int:
        static = process.read(address, StaticGameRenderer)
        if static is None or not process.is_address(static.game_renderer_ptr):
            return 0
        renderer = static.game_renderer
        if renderer is None or not process.is_address(renderer.render_view_ptr):
            return 0
        view = renderer.render_view
        if view is None:
            return 1
        if not plausible_position(view.camera_pos):
            return 1
        if not Game._plausible_matrix(view.view_proj):
            return 1
        return 2

    @staticmethod
    def _pick_candidate(candidates: list[int], scorer, label: str, minimum: int) -> int:
        best = 0
        best_score = 0
        for address in candidates:
            score = scorer(address)
            if score > best_score:
                best = address
                best_score = score
            if best_score >= 2:
                break

        if best_score < minimum:
            raise SdkError(f"no valid pointer chain for {label} - wrong game build?")
        return best

    @staticmethod
    def _static_address(rva: int) -> int:
        base = process.module_range()[0]
        return base + rva if base else 0

    @classmethod
    def _anchored(cls, anchor: str, offset: int) -> list[int]:
        return [address - offset for address in process.scan(anchor)]

    @classmethod
    def _find_context(cls) -> int:
        candidates = [cls._static_address(CONTEXT_RVA)]
        candidates.extend(cls._anchored(CONTEXT_ANCHOR, CONTEXT_ANCHOR_OFFSET))
        return cls._pick_candidate(candidates, cls._score_context, "ClientGameContext", 1)

    @classmethod
    def _find_renderer(cls) -> int:
        candidates = [cls._static_address(RENDERER_RVA)]
        candidates.extend(cls._anchored(RENDERER_ANCHOR, RENDERER_ANCHOR_OFFSET))
        return cls._pick_candidate(candidates, cls._score_renderer, "StaticGameRenderer", 1)

    @classmethod
    def scan(cls) -> "Game":
        if not process.attached:
            raise SdkError("no game process attached")
        return cls(cls._find_context(), cls._find_renderer())

    @property
    def context(self) -> ClientGameContext | None:
        return process.read(self.context_address, ClientGameContext)

    @property
    def game_context(self) -> GameContext | None:
        context = self.context
        return context.game_context if context is not None else None

    @property
    def static_renderer(self) -> StaticGameRenderer | None:
        return process.read(self.renderer_address, StaticGameRenderer)

    @property
    def game_renderer(self) -> GameRenderer | None:
        static = self.static_renderer
        return static.game_renderer if static is not None else None

    @property
    def player_manager(self) -> PlayerManager | None:
        context = self.game_context
        return context.player_manager if context is not None else None

    @property
    def local_player(self) -> ClientPlayer | None:
        manager = self.player_manager
        return manager.local_player if manager is not None else None

    @property
    def ready(self) -> bool:
        manager = self.player_manager
        return manager is not None and process.is_address(manager.local_player_ptr)

    def camera(self, width: float, height: float) -> Camera | None:
        renderer = self.game_renderer
        return renderer.camera(width, height) if renderer is not None else None

    def entities(self, include_team: bool = False) -> tuple[Entity | None, list[Entity]]:
        manager = self.player_manager
        if manager is None:
            return (None, [])

        local_player = manager.local_player
        local_entity = Entity.build(local_player, allow_dead=True) if local_player is not None else None
        local_team = int(local_player.team) if local_player is not None else 0
        reference = local_entity.position if local_entity is not None else None

        entities: list[Entity] = []
        for player in manager.clients:
            if player.address() == manager.local_player_ptr:
                continue
            if not include_team and int(player.team) == local_team:
                continue
            entity = Entity.build(player, reference=reference)
            if entity is not None:
                entities.append(entity)
        return (local_entity, entities)
