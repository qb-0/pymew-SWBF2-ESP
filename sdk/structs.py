from __future__ import annotations

import math
import struct

import pymew as pm

from .camera import Camera
from .process import process

__all__ = [
    "NameClass",
    "KitAsset",
    "HealthComponent",
    "ClientSoldierPrediction",
    "ClientSoldier",
    "SkeletonAsset",
    "AnimationSkeleton",
    "BoneTransform",
    "BoneCollisionComponent",
    "VehicleName",
    "VehicleNameClass",
    "VehicleLocation",
    "VelocityController",
    "AttachedControllable",
    "ClientPlayer",
    "ClientArray",
    "PlayerManager",
    "GameContext",
    "ClientGameContext",
    "RenderView",
    "GameRenderer",
    "StaticGameRenderer",
]


def plausible_position(pos: pm.vec3 | None, limit: float = 1.0e7) -> bool:
    if pos is None:
        return False
    x, y, z = float(pos.x), float(pos.y), float(pos.z)
    if not all(math.isfinite(v) and abs(v) < limit for v in (x, y, z)):
        return False
    return x != 0.0 or y != 0.0 or z != 0.0


class NameClass(pm.mem.Struct):
    name = pm.mem.string(20).at(0x00)


class HealthComponent(pm.mem.Struct):
    health = pm.mem.f32.at(0x20)
    max_health = pm.mem.f32.at(0x24)

    @classmethod
    def pair(cls, component: "HealthComponent | None") -> tuple[float, float]:
        if component is None:
            return (0.0, 0.0)
        health = float(component.health)
        max_health = float(component.max_health)
        if not (math.isfinite(health) and 0.0 <= health < 1.0e7):
            return (0.0, 0.0)
        if not (math.isfinite(max_health) and 0.0 <= max_health < 1.0e7):
            return (0.0, 0.0)
        return (health, max_health)


class ClientSoldierPrediction(pm.mem.Struct):
    position = pm.mem.vec3.at(0x20)
    velocity = pm.mem.vec3.at(0x30)


class KitPath(pm.mem.Struct):
    text = pm.mem.string(128).at(0x00)


class KitAsset(pm.mem.Struct):
    path_ptr = pm.mem.ptr.at(0x18)

    CLASS_NAMES = {
        "WookieWarrior": "Wookiee",
        "DeathTrooper": "Death Trooper",
        "JumpTrooper": "Jump Trooper",
        "RebelJumpTrooper": "Rebel Jump Trooper",
        "EwokRebel": "Ewok",
        "ISBAgent": "ISB Agent",
        "GroundVehicle": "Vehicle",
    }

    SKIPPED_SEGMENTS = {"AI", "AP", "MP", "OT", "UK", "CT", "Specials", "Heroes", "Hero"}

    @property
    def path(self) -> str:
        text = process.read(self.path_ptr, KitPath)
        return str(text.text).strip() if text is not None else ""

    @property
    def ws_class(self) -> str:
        parts = self.path.split("/")
        if "Kits" not in parts:
            return ""
        parts = parts[parts.index("Kits") + 1 :]
        while parts and parts[0] in self.SKIPPED_SEGMENTS:
            parts = parts[1:]
        if not parts:
            return ""
        return self.CLASS_NAMES.get(parts[0], parts[0])


class SkeletonAsset(pm.mem.Struct):
    character_ptr = pm.mem.ptr.at(0x18)
    bone_names_ptr = pm.mem.ptr.at(0x20)


class AnimationSkeleton(pm.mem.Struct):
    asset_ptr = pm.mem.ptr.at(0x08)
    bone_count = pm.mem.i32.at(0x10)

    @property
    def asset(self) -> SkeletonAsset | None:
        return process.read(self.asset_ptr, SkeletonAsset)

    @property
    def character(self) -> str:
        asset = self.asset
        if asset is None:
            return ""
        name = process.read(asset.character_ptr, pm.mem.string(96))
        return str(name) if name is not None else ""

    def bone_name(self, index: int) -> str:
        if not 0 <= index < int(self.bone_count):
            return ""
        asset = self.asset
        if asset is None:
            return ""
        pointer = process.read(asset.bone_names_ptr + index * 8, pm.mem.ptr)
        name = process.read(pointer, pm.mem.string(64))
        return str(name) if name is not None else ""


class BoneTransform(pm.mem.Struct):
    basis = pm.mem.array(pm.mem.f32, 12).at(0x00)
    position = pm.mem.vec3.at(0x30)


class BoneCollisionComponent(pm.mem.Struct):
    POSE_OFFSET = 0x48
    skeleton_ptr = pm.mem.ptr.at(POSE_OFFSET)
    bone_array_ptr = pm.mem.ptr.at(0xA0)

    BONE_COUNT = 15
    BONE_STRIDE = 0x50

    @property
    def skeleton(self) -> AnimationSkeleton | None:
        return process.read(self.skeleton_ptr, AnimationSkeleton)

    def bone(self, index: int) -> BoneTransform | None:
        if not 0 <= index < self.BONE_COUNT:
            return None
        base = self.bone_array_ptr
        if not process.is_address(base):
            return None
        return process.read(base + index * self.BONE_STRIDE, BoneTransform)

    @property
    def bones(self) -> list[BoneTransform]:
        base = self.bone_array_ptr
        if not process.is_address(base):
            return []
        bones = process.read(base, pm.mem.array(BoneTransform, self.BONE_COUNT))
        return list(bones) if bones is not None else []

    @property
    def points(self) -> tuple[pm.vec3, ...]:
        base = self.bone_array_ptr
        if not process.is_address(base):
            return ()
        size = self.BONE_COUNT * self.BONE_STRIDE
        data = process.read(base, pm.mem.bytes(size))
        if data is None or len(data) != size:
            return ()
        points = []
        for index in range(self.BONE_COUNT):
            x, y, z = struct.unpack_from("<3f", data, index * self.BONE_STRIDE + 0x30)
            points.append(pm.vec3(x, y, z))
        return tuple(points)


class ClientSoldier(pm.mem.Struct):
    health_component_ptr = pm.mem.ptr.at(0x2C8)
    height_offset = pm.mem.f32.at(0x4D4)
    bone_pose_ptr = pm.mem.ptr.at(0x600)
    prediction_ptr = pm.mem.ptr.at(0x758)
    occluded = pm.mem.u8.at(0xA58)
    kit_asset_ptr = pm.mem.ptr.at(0xB70)

    @property
    def health_component(self) -> HealthComponent | None:
        return process.read(self.health_component_ptr, HealthComponent)

    @property
    def kit_asset(self) -> KitAsset | None:
        return process.read(self.kit_asset_ptr, KitAsset)

    @property
    def ws_class(self) -> str:
        asset = self.kit_asset
        return asset.ws_class if asset is not None else ""

    @property
    def prediction(self) -> ClientSoldierPrediction | None:
        return process.read(self.prediction_ptr, ClientSoldierPrediction)

    @property
    def bone_collision(self) -> BoneCollisionComponent | None:
        pose = self.bone_pose_ptr
        if not process.is_address(pose):
            return None
        return process.read(pose - BoneCollisionComponent.POSE_OFFSET, BoneCollisionComponent)

    @property
    def head_bone(self) -> pm.vec3 | None:
        component = self.bone_collision
        if component is None:
            return None
        points = component.points
        return points[0] if points else None

    @property
    def health(self) -> tuple[float, float]:
        return HealthComponent.pair(self.health_component)

    @property
    def position(self) -> pm.vec3 | None:
        prediction = self.prediction
        return prediction.position if prediction is not None else None

    @property
    def head_position(self) -> pm.vec3 | None:
        prediction = self.prediction
        if prediction is None:
            return None
        return self.head_at(prediction.position, self.head_bone)

    def head_at(self, position: pm.vec3, head: pm.vec3 | None) -> pm.vec3:
        if head is not None:
            dx = head.x - position.x
            dz = head.z - position.z
            rise = head.y - position.y
            if dx * dx + dz * dz < 2.25 and 0.3 < rise < 2.2:
                return head
        height = float(self.height_offset)
        if not math.isfinite(height) or not (-5.0 < height < 20.0):
            height = 1.7
        return pm.vec3(position.x, position.y + height - 0.15, position.z)

    @property
    def velocity(self) -> pm.vec3 | None:
        prediction = self.prediction
        return prediction.velocity if prediction is not None else None

    @property
    def visible(self) -> bool:
        return self.occluded == 0


class VehicleName(pm.mem.Struct):
    name = pm.mem.string(50).at(0x00)


class VehicleNameClass(pm.mem.Struct):
    vehicle_name_ptr = pm.mem.ptr.at(0x238)


class VehicleLocation(pm.mem.Struct):
    valid_check = pm.mem.u64.at(0x00)
    location = pm.mem.vec3.at(0x70)


class VelocityController(pm.mem.Struct):
    velocity = pm.mem.vec3.at(0xF0)


class AttachedControllable(pm.mem.Struct):
    VALID_TOKEN = 0x142DBE518

    vehicle_name_class_ptr = pm.mem.ptr.at(0x38)
    health_component_ptr = pm.mem.ptr.at(0x2C8)
    velocity_controller_ptr = pm.mem.ptr.at(0x378)
    bounds_min = pm.mem.vec3.at(0x440)
    bounds_max = pm.mem.vec3.at(0x450)

    __location_offsets__ = (0x570, 0x590, 0x660, 0x670, 0x680, 0x6A0, 0x6B8, 0x6D8, 0x730, 0x750, 0x8E0, 0x970, 0x990)

    @staticmethod
    def _plausible_bounds(pos: pm.vec3 | None) -> bool:
        if pos is None:
            return False
        x, y, z = pos.x, pos.y, pos.z
        if not all(math.isfinite(v) for v in (x, y, z)):
            return False
        return abs(x) < 100.0 and abs(y) < 100.0 and abs(z) < 100.0

    def iter_locations(self):
        for offset in self.__location_offsets__:
            pointer = process.read(self.address() + offset, pm.mem.ptr)
            location = process.read(pointer, VehicleLocation)
            if location is not None:
                yield location

    @property
    def position(self) -> pm.vec3 | None:
        fallback: pm.vec3 | None = None
        valid: pm.vec3 | None = None
        for location in self.iter_locations():
            token = int(location.valid_check)
            if token == 0:
                continue
            pos = location.location
            if not plausible_position(pos):
                continue
            if token == self.VALID_TOKEN:
                valid = pos
            elif fallback is None:
                fallback = pos
        return valid if valid is not None else fallback

    @property
    def bounds(self) -> tuple[pm.vec3, pm.vec3] | None:
        low = self.bounds_min
        high = self.bounds_max
        if low is None or high is None:
            return None
        if not (self._plausible_bounds(low) and self._plausible_bounds(high)):
            return None
        width = high.x - low.x
        height = high.y - low.y
        depth = high.z - low.z
        if not (0.3 <= width <= 30.0 and 0.5 <= height <= 30.0 and 0.3 <= depth <= 30.0):
            return None
        return (low, high)

    @property
    def name(self) -> str:
        name_class = process.read(self.vehicle_name_class_ptr, VehicleNameClass)
        if name_class is None:
            return ""
        vehicle_name = process.read(name_class.vehicle_name_ptr, VehicleName)
        if vehicle_name is None:
            return ""
        raw = vehicle_name.name.strip()
        if not raw:
            return ""
        parts = raw.split("/")
        if len(parts) > 3 and parts[3]:
            return parts[3]
        return raw

    @property
    def health(self) -> tuple[float, float]:
        return HealthComponent.pair(process.read(self.health_component_ptr, HealthComponent))

    @property
    def velocity(self) -> pm.vec3 | None:
        controller = process.read(self.velocity_controller_ptr, VelocityController)
        return controller.velocity if controller is not None else None


class ClientPlayer(pm.mem.Struct):
    name_class_ptr = pm.mem.ptr.at(0x18)
    team = pm.mem.i32.at(0x58)
    attached_controllable_ptr = pm.mem.ptr.at(0x200)
    controlled_controllable_ptr = pm.mem.ptr.at(0x210)

    @property
    def name(self) -> str:
        name_class = process.read(self.name_class_ptr, NameClass)
        return name_class.name if name_class is not None else ""

    @property
    def soldier(self) -> ClientSoldier | None:
        return process.read(self.controlled_controllable_ptr, ClientSoldier)

    @property
    def vehicle(self) -> AttachedControllable | None:
        return process.read(self.attached_controllable_ptr, AttachedControllable)


class ClientArray(pm.mem.Struct):
    clients = pm.mem.array(pm.mem.ptr, 64).at(0x00)


class PlayerManager(pm.mem.Struct):
    local_player_ptr = pm.mem.ptr.at(0x568)
    client_array_ptr = pm.mem.ptr.at(0x768)

    @property
    def local_player(self) -> ClientPlayer | None:
        return process.read(self.local_player_ptr, ClientPlayer)

    @property
    def client_array(self) -> ClientArray | None:
        return process.read(self.client_array_ptr, ClientArray)

    @property
    def clients(self) -> list[ClientPlayer]:
        array = self.client_array
        if array is None:
            return []
        clients: list[ClientPlayer] = []
        for address in array.clients:
            player = process.read(address, ClientPlayer)
            if player is not None:
                clients.append(player)
        return clients


class GameContext(pm.mem.Struct):
    player_manager_ptr = pm.mem.ptr.at(0x58)

    @property
    def player_manager(self) -> PlayerManager | None:
        return process.read(self.player_manager_ptr, PlayerManager)


class ClientGameContext(pm.mem.Struct):
    game_context_ptr = pm.mem.ptr.at(0x00)

    @property
    def game_context(self) -> GameContext | None:
        return process.read(self.game_context_ptr, GameContext)


class RenderView(pm.mem.Struct):
    camera_pos = pm.mem.vec3.at(0x320)
    view_proj = pm.mem.array(pm.mem.f32, 16).at(0x430)


class GameRenderer(pm.mem.Struct):
    render_view_ptr = pm.mem.ptr.at(0x538)

    @property
    def render_view(self) -> RenderView | None:
        return process.read(self.render_view_ptr, RenderView)

    def camera(self, width: float, height: float) -> Camera | None:
        view = self.render_view
        if view is None:
            return None
        try:
            return Camera(view.view_proj, view.camera_pos, width, height)
        except ValueError:
            return None


class StaticGameRenderer(pm.mem.Struct):
    game_renderer_ptr = pm.mem.ptr.at(0x00)

    @property
    def game_renderer(self) -> GameRenderer | None:
        return process.read(self.game_renderer_ptr, GameRenderer)
