"""Aincrad canon side-quest chains (艾恩葛朗特异闻录).

Progress is stored inside player.stats["side_quests"] so upgrading an existing
SQLite database requires zero schema migrations.
"""

import json
from datetime import date
from pathlib import Path

from sqlalchemy.orm import Session

from ..models import Player
from . import assets, items, packs
from .common import add_event, unlock_title

DATA_DIR = Path(__file__).parent / "data"
SIDEQUESTS: list[dict] = json.loads((DATA_DIR / "sidequests.json").read_text(encoding="utf-8"))["quests"]
BY_KEY: dict[str, dict] = {q["key"]: q for q in SIDEQUESTS}


def _max_floor(player: Player) -> int:
    st = player.stats or {}
    return max(player.floor, st.get("max_floor_cleared", 0) + 1, 100 if st.get("aincrad_cleared") else 1)


def is_unlocked(q: dict, player: Player) -> bool:
    return _max_floor(player) >= q["unlock_floor"]


def _state_map(player: Player) -> dict:
    return dict((player.stats or {}).get("side_quests") or {})


def _save_state_map(player: Player, sq_map: dict) -> None:
    stats = dict(player.stats or {})
    stats["side_quests"] = sq_map
    player.stats = stats


def _entry(sq_map: dict, key: str) -> dict:
    raw = sq_map.get(key)
    if isinstance(raw, dict):
        return {
            "stage": int(raw.get("stage", 0)),
            "progress": int(raw.get("progress", 0)),
            "completed_day": raw.get("completed_day"),
        }
    return {"stage": 0, "progress": 0, "completed_day": None}


def on_checkin(player: Player, *, attribute: str, full_clear_now: bool) -> list[list]:
    """Advance progress on all currently unlocked, active side quests.

    Returns what was added, as [key, stage, gain, from_full_clear] entries, so an undo can take it back.
    """
    sq_map = _state_map(player)
    changed = False
    gains: list[list] = []

    for q in SIDEQUESTS:
        if not is_unlocked(q, player):
            continue
        ent = _entry(sq_map, q["key"])
        if ent["completed_day"]:
            continue
        stage_idx = ent["stage"]
        if stage_idx >= len(q["stages"]):
            continue
        st = q["stages"][stage_idx]
        before = ent["progress"]
        gain = 0
        if st["kind"] == "checkin":
            gain = 1
        elif st["kind"] == "attr":
            gain = 2 if attribute == st.get("attr") else 1
        elif st["kind"] == "full_clear":
            gain = 1 if full_clear_now else 0

        if gain > 0 and before < st["target"]:
            ent["progress"] = min(st["target"], before + gain)
            sq_map[q["key"]] = ent
            changed = True
            gains.append([q["key"], stage_idx, ent["progress"] - before, st["kind"] == "full_clear"])

    if changed:
        _save_state_map(player, sq_map)
    return gains


def revert(player: Player, gains: list[list]) -> None:
    """Take back progress recorded by on_checkin, unless that stage has already been advanced or completed."""
    if not gains:
        return
    sq_map = _state_map(player)
    for key, stage_idx, gain, _fc in gains:
        ent = _entry(sq_map, key)
        if ent["completed_day"] or ent["stage"] != stage_idx:
            continue
        ent["progress"] = max(0, ent["progress"] - gain)
        sq_map[key] = ent
    _save_state_map(player, sq_map)


def advance(db: Session, player: Player, key: str, today: date) -> tuple[dict, list[dict]]:
    """Advance a ready stage (or complete the quest and grant rewards)."""
    q = BY_KEY.get(key)
    if q is None:
        raise ValueError("异闻支线不存在")
    if not is_unlocked(q, player):
        raise ValueError(f"抵达第 {q['unlock_floor']} 层后方可开启此异闻")

    sq_map = _state_map(player)
    ent = _entry(sq_map, key)
    if ent["completed_day"]:
        raise ValueError("该异闻支线已完成")

    stage_idx = ent["stage"]
    st = q["stages"][stage_idx]
    if ent["progress"] < st["target"]:
        raise ValueError(f"当前阶段进度不足（{ent['progress']}/{st['target']}）")

    effects: list[dict] = []
    completed = stage_idx + 1 >= len(q["stages"])
    if completed:
        ent["stage"] = len(q["stages"])
        ent["completed_day"] = today.isoformat()
        rw = q["reward"]
        if rw.get("coins"):
            player.coins += rw["coins"]
            effects.append({"type": "coins", "amount": rw["coins"]})
        if rw.get("pack"):
            p = packs.grant(db, rw["pack"], today, player.floor, f"异闻【{q['title']}】")
            info = packs.pack_info(rw["pack"])
            effects.append({
                "type": "pack",
                "id": p.id,
                "kind": rw["pack"],
                "name": info["name"],
                "colors": info["colors"],
                "icon": info["icon"],
                "size": info["size"],
            })
        if rw.get("canon_item") and rw["canon_item"] in items.CANON_ITEMS:
            it = items.make_canon_item(
                rw["canon_item"],
                day=today.isoformat(),
                floor=player.floor,
                source=f"异闻【{q['title']}】",
                pack_name="异闻传承",
            )
            db.add(it)
            db.flush()
            # Track stats consistently
            stats = dict(player.stats or {})
            stats["items_obtained"] = stats.get("items_obtained", 0) + 1
            if items.rarity_index(it.rarity) >= 3:
                stats["ssr"] = stats.get("ssr", 0) + 1
            if it.rarity == "UR":
                stats["ur"] = stats.get("ur", 0) + 1
            canon_seen = set(stats.get("canon_items") or [])
            canon_seen.add(rw["canon_item"])
            stats["canon_items"] = sorted(canon_seen)
            player.stats = stats
            add_event(db, today, "loot", f"完成异闻【{q['title']}】，获得传说传承【{it.name}】（{it.rarity}）！", {"item_id": it.id})
        if rw.get("title"):
            t = rw["title"]
            unlock_title(db, t["key"], t["name"], t["desc"], today, effects)
        add_event(db, today, "story", f"完成艾恩葛朗特异闻【{q['title']}】！", {"sidequest": key})
        effects.append({"type": "sidequest", "title": q["title"], "stage": st["title"], "completed": True})
    else:
        ent["stage"] = stage_idx + 1
        ent["progress"] = 0
        add_event(db, today, "story", f"推进异闻【{q['title']}】至新篇章：{q['stages'][ent['stage']]['title']}", {"sidequest": key})
        effects.append({"type": "sidequest", "title": q["title"], "stage": st["title"], "completed": False})

    # Re-fetch sq_map in case canon_item updated player.stats above
    latest_map = _state_map(player)
    latest_map[key] = ent
    _save_state_map(player, latest_map)
    return {"stage_unlocked": st, "completed": completed}, effects


def ready_count(player: Player) -> int:
    sq_map = _state_map(player)
    n = 0
    for q in SIDEQUESTS:
        if not is_unlocked(q, player):
            continue
        ent = _entry(sq_map, q["key"])
        if ent["completed_day"]:
            continue
        stage_idx = ent["stage"]
        if stage_idx < len(q["stages"]) and ent["progress"] >= q["stages"][stage_idx]["target"]:
            n += 1
    return n


def completed_count(player: Player) -> int:
    sq_map = _state_map(player)
    return sum(1 for q in SIDEQUESTS if _entry(sq_map, q["key"])["completed_day"])


def view(player: Player) -> dict:
    sq_map = _state_map(player)
    out = []
    for q in SIDEQUESTS:
        unlocked = is_unlocked(q, player)
        ent = _entry(sq_map, q["key"])
        stage_idx = ent["stage"]
        completed = bool(ent["completed_day"])
        cur_stage = None if completed or not unlocked or stage_idx >= len(q["stages"]) else q["stages"][stage_idx]
        can_advance = bool(cur_stage and ent["progress"] >= cur_stage["target"])
        rw = q["reward"]
        canon_spec = items.CANON_ITEMS.get(rw.get("canon_item") or "")
        out.append({
            "key": q["key"],
            "title": q["title"] if unlocked else "？？？",
            "subtitle": q["subtitle"] if unlocked else f"抵达第 {q['unlock_floor']} 层解锁",
            "unlock_floor": q["unlock_floor"],
            "unlocked": unlocked,
            "completed": completed,
            "completed_day": ent["completed_day"],
            "npc": q["npc"],
            "npc_name": q["npc_name"] if unlocked else "未相遇的伙伴",
            "avatar": assets.character_sprite(q["npc"]) if unlocked else None,
            "scene": q["scene"] if unlocked else None,
            "summary": q["summary"] if unlocked else f"继续向上攻略至第 {q['unlock_floor']} 层以开启此段艾恩葛朗特异闻。",
            "stage_index": stage_idx,
            "stage_total": len(q["stages"]),
            "current_stage": {
                "title": cur_stage["title"],
                "goal_text": cur_stage["goal_text"],
                "progress": ent["progress"],
                "target": cur_stage["target"],
                "can_advance": can_advance,
            } if cur_stage else None,
            "can_advance": can_advance,
            "unlocked_stories": [
                {"title": s["title"], "story": s["story"]}
                for i, s in enumerate(q["stages"])
                if i < stage_idx or (completed)
            ] if unlocked else [],
            "reward_preview": {
                "coins": rw.get("coins", 0),
                "pack": packs.pack_info(rw["pack"])["name"] if rw.get("pack") else None,
                "item_name": canon_spec["name"] if canon_spec else None,
                "item_rarity": canon_spec["rarity"] if canon_spec else None,
                "title": rw["title"]["name"] if rw.get("title") else None,
            } if unlocked else None,
        })
    return {
        "quests": out,
        "completed": completed_count(player),
        "total": len(SIDEQUESTS),
        "ready": ready_count(player),
    }
