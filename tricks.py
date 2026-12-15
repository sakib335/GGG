# tricks.py
# GIN Check (CMD 1079) + Player Info Tracker (Enemy/Teammate) + Target Fire Helper

import math
import os
import struct
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple


# ==========================================
# 1. RUDP COMMAND CONSTANTS (CMD)
# ==========================================
CMD_FIRE = 101                  # RUDP_FIRE (weapon fire action)
CMD_STOP_FIRE = 105             # RUDP_STOP_FIRE
CMD_TAKE_DAMAGE = 106           # RUDP_TAKE_DAMAGE
CMD_DEAD = 107                  # RUDP_DEAD
CMD_CHANGE_INVENTORY = 108      # RUDP_CHANGE_INVENTORY_ON_HAND
CMD_MATCH_END = 103             # RUDP_MATCH_END
CMD_PREPARE = 447               # Match/session prepare
CMD_POST = 448                  # Match/session post
CMD_SYSTEM_INFO = 1026          # RUDP_C2S_SYSTEM_INFO
CMD_GIN_CHECK_INFO = 1079       # RUDP_C2S_GIN_CHECK_INFO
CMD_CLOCK_SYNC = 2000           # Clock / heartbeat sync
CMD_MOVE = 2001                 # Movement / position update

MSG_KEY_GIN_CHECK = 0x5F        # CMD 1079 er msg_key
DEFAULT_GIN_BIN_PATH = os.path.join("data", "gin_1079_startup.bin")


@dataclass
class PlayerInfo:
    """Match-er ekjon player-er tracked information."""
    player_id: int
    team_id: int = 0
    is_teammate: bool = False
    is_alive: bool = True
    hp: int = 100
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    last_seen: float = field(default_factory=time.time)


class MatchTricks:
    """
    Kothai ki use korte hobe:
    1) self_account_id ar self_team_id set korun.
    2) Handshake complete hole send_gin_check() call korun.
    3) Incoming player state/packet asle update_player() ba parse_player_records() call korun.
    4) Target-e fire korte fire_at_best_target() call korun.
    """

    def __init__(
        self,
        send_rudp_fn: Callable[[int, bytes], object],
        self_account_id: int,
        self_team_id: int = 0,
        gin_bin_path: str = DEFAULT_GIN_BIN_PATH,
        fire_cmd: int = CMD_FIRE,
    ) -> None:
        self.send_rudp = send_rudp_fn
        self.self_account_id = int(self_account_id)
        self.self_team_id = int(self_team_id)
        self.gin_bin_path = gin_bin_path
        self.fire_cmd = int(fire_cmd)

        self.gin_check_sent: bool = False
        self.players: Dict[int, PlayerInfo] = {}

    # ------------------------------------------
    # 2. GIN CHECK (CMD 1079)
    # ------------------------------------------
    def load_gin_payload(self, bin_path: Optional[str] = None) -> Optional[bytes]:
        path = bin_path or self.gin_bin_path
        if not path or not os.path.exists(path):
            return None
        with open(path, "rb") as f:
            data = f.read()
        return data if data else None

    def send_gin_check(
        self,
        bin_path: Optional[str] = None,
        custom_payload: Optional[bytes] = None,
        force: bool = False,
    ) -> bool:
        """
        GIN Check (CMD 1079) ekbar send kore.
        Handshake complete howar por call korben.
        """
        if self.gin_check_sent and not force:
            return False

        payload = custom_payload if custom_payload is not None else self.load_gin_payload(bin_path)
        if not payload:
            return False

        self.send_rudp(CMD_GIN_CHECK_INFO, payload)
        self.gin_check_sent = True
        return True

    # ------------------------------------------
    # 3. PLAYER INFO (ENEMY & TEAMMATES)
    # ------------------------------------------
    def _classify_teammate(self, player_id: int, team_id: int) -> bool:
        if player_id == self.self_account_id:
            return True
        if self.self_team_id != 0 and team_id != 0:
            return team_id == self.self_team_id
        return False

    def update_player(
        self,
        player_id: int,
        team_id: Optional[int] = None,
        x: Optional[float] = None,
        y: Optional[float] = None,
        z: Optional[float] = None,
        hp: Optional[int] = None,
        is_alive: Optional[bool] = None,
    ) -> PlayerInfo:
        pid = int(player_id)
        existing = self.players.get(pid)

        resolved_team = int(team_id) if team_id is not None else (existing.team_id if existing else 0)
        info = existing or PlayerInfo(player_id=pid, team_id=resolved_team)

        info.team_id = resolved_team
        info.is_teammate = self._classify_teammate(pid, resolved_team)

        if x is not None:
            info.x = float(x)
        if y is not None:
            info.y = float(y)
        if z is not None:
            info.z = float(z)
        if hp is not None:
            info.hp = int(hp)
            if info.hp <= 0:
                info.is_alive = False
        if is_alive is not None:
            info.is_alive = bool(is_alive)

        info.last_seen = time.time()
        self.players[pid] = info
        return info

    def parse_player_records(self, records: Iterable[Dict[str, Any]]) -> None:
        """
        Parsed dict/protobuf list theke sob player-er info update kore.
        Protita dict-e 'player_id' (ba 'uid'/'account_id') thakle kaj korbe.
        """
        for rec in records:
            pid = rec.get("player_id", rec.get("account_id", rec.get("uid")))
            if pid is None:
                continue
            self.update_player(
                player_id=int(pid),
                team_id=rec.get("team_id", rec.get("squad_id")),
                x=rec.get("x"),
                y=rec.get("y"),
                z=rec.get("z"),
                hp=rec.get("hp"),
                is_alive=rec.get("is_alive"),
            )

    def get_teammates(self, include_self: bool = False) -> List[PlayerInfo]:
        result: List[PlayerInfo] = []
        for p in self.players.values():
            if not p.is_teammate:
                continue
            if not include_self and p.player_id == self.self_account_id:
                continue
            result.append(p)
        return result

    def get_enemies(self, alive_only: bool = True) -> List[PlayerInfo]:
        enemies: List[PlayerInfo] = []
        for p in self.players.values():
            if p.is_teammate or p.player_id == self.self_account_id:
                continue
            if alive_only and not p.is_alive:
                continue
            enemies.append(p)
        return enemies

    def get_match_roster_summary(self) -> Dict[str, List[Dict[str, Any]]]:
        """Teammate ar enemy player info ekshathe dictionary akare dey."""
        return {
            "teammates": [p.__dict__.copy() for p in self.get_teammates(include_self=False)],
            "enemies": [p.__dict__.copy() for p in self.get_enemies(alive_only=False)],
        }

    # ------------------------------------------
    # 4. TARGET SELECTION & FIRE (CMD)
    # ------------------------------------------
    def _distance_to_target(self, target: PlayerInfo) -> float:
        me = self.players.get(self.self_account_id)
        if not me:
            return math.sqrt(target.x ** 2 + target.y ** 2 + target.z ** 2)
        return math.sqrt(
            (target.x - me.x) ** 2
            + (target.y - me.y) ** 2
            + (target.z - me.z) ** 2
        )

    def select_target(self, strategy: str = "nearest") -> Optional[PlayerInfo]:
        enemies = self.get_enemies(alive_only=True)
        if not enemies:
            return None

        if strategy == "lowest_hp":
            return min(enemies, key=lambda e: (e.hp, self._distance_to_target(e)))

        # Default: kache thaka enemy target
        return min(enemies, key=self._distance_to_target)

    def build_fire_payload(
        self,
        target: PlayerInfo,
        weapon_id: int = 0,
        extra_bytes: bytes = b"",
    ) -> bytes:
        """
        Target coordinates + weapon_id diye basic binary fire payload toiri kore.
        Apnar protocol-e nijosso protobuf/struct thakle custom_payload argument din.
        """
        header = struct.pack(
            "<Ifff",
            int(weapon_id),
            float(target.x),
            float(target.y),
            float(target.z),
        )
        return header + extra_bytes

    def fire_at_target(
        self,
        target: PlayerInfo,
        weapon_id: int = 0,
        custom_payload: Optional[bytes] = None,
        extra_bytes: bytes = b"",
    ) -> bool:
        if target.is_teammate or target.player_id == self.self_account_id:
            return False

        payload = (
            custom_payload
            if custom_payload is not None
            else self.build_fire_payload(target=target, weapon_id=weapon_id, extra_bytes=extra_bytes)
        )
        self.send_rudp(self.fire_cmd, payload)
        return True

    def fire_at_best_target(
        self,
        strategy: str = "nearest",
        weapon_id: int = 0,
        payload_builder: Optional[Callable[[PlayerInfo], bytes]] = None,
    ) -> Optional[PlayerInfo]:
        target = self.select_target(strategy=strategy)
        if not target:
            return None

        custom_bytes = payload_builder(target) if payload_builder else None
        ok = self.fire_at_target(target=target, weapon_id=weapon_id, custom_payload=custom_bytes)
        return target if ok else None