"""艾恩葛朗特 100 层攻略编年史、前线伙伴随机台词与情报商战报。"""

import json
import random
from pathlib import Path

from ..models import Player
from . import assets, content

DATA_DIR = Path(__file__).parent / "data"

_LEVEL_CHAPTERS = json.loads((DATA_DIR / "level_chapters.json").read_text(encoding="utf-8"))["chapters"]
_COMPANIONS = json.loads((DATA_DIR / "companions.json").read_text(encoding="utf-8"))


def avatar_for(key: str) -> str | None:
    return assets.character_sprite(key)


def _build_chapters() -> list[dict]:
    out = [
        {
            "key": "prologue",
            "floor": 1,
            "arc": "起始篇",
            "stage": "prologue",
            "chapter": "序章",
            "title": "消失的登出键",
            "location": "第 1 层 · 起始之城镇中央广场",
            "habit": "",
            "body": (
                "黄昏的钟声回荡在起始之城镇上空，苍穹忽然被交错的赤红警告框彻底覆盖。\n\n"
                "主菜单最底部的「登出」指令已化作一片空白。冰冷的宣告传遍整座钢铁浮游城——"
                "唯有从第 1 层拾级而上，踏破百层之巅的红玉宫，所有被困于此的灵魂方能重返现实。\n\n"
                "广场的人群陷入短暂的喧哗与死寂，而你握紧腰间的初始兵刃，望向北方迷宫塔的方向。"
            ),
        }
    ]
    stage_meta = [
        ("start", "抵达"),
        ("mid", "迷宫过半"),
        ("gate", "王座门前"),
        ("clear", "突破"),
    ]
    for ch in _LEVEL_CHAPTERS:
        f = ch["floor"]
        arc = ch["arc"]
        region = ch["region"]
        dungeon = ch["dungeon"]
        boss = ch["boss"]
        habit = ch.get("habit", "")
        title = ch["chapter_title"]
        for stage, label in stage_meta:
            body = ch.get(stage)
            if not body:
                continue
            if stage == "gate":
                loc = f"{region} · {dungeon}"
                ch_title = boss
            elif stage == "mid":
                loc = f"{region} · {dungeon}"
                ch_title = title
            else:
                loc = region
                ch_title = title
            out.append(
                {
                    "key": f"f{f}_{stage}",
                    "floor": f,
                    "arc": arc,
                    "stage": stage,
                    "chapter": f"{f}F · {label}",
                    "title": ch_title,
                    "location": loc,
                    "habit": habit,
                    "body": body,
                }
            )
    out.append(
        {
            "key": "revive_1",
            "floor": 1,
            "arc": "幕间",
            "stage": "revive",
            "chapter": "幕间",
            "title": "黑铁宫前的再起",
            "location": "第 1 层 · 起始之城镇黑铁宫",
            "habit": "",
            "body": (
                "HP 跌落谷底的寒意犹在指尖残留。在黑铁宫生命碑前重整呼吸后，你没有留在安全区消沉。\n\n"
                "三日无懈的修行让生命值重新盈满。再度踏入转移门蓝光的那一刻，你的眼神比倒下之前更加锐利。"
            ),
        }
    )
    out.append(
        {
            "key": "dual_blades_awakening",
            "floor": 74,
            "arc": "幕间",
            "stage": "dual_blades",
            "chapter": "幕间 · 唯一技能",
            "title": "二刀流觉醒",
            "location": "艾恩葛朗特 · 技能槽深处",
            "habit": "",
            "body": (
                "某一次收剑入鞘的间隙，你无意中滑开个人技能列表的最底部——在所有常规剑技下方，静静躺着一行从未在攻略手册里出现过的名字：\n\n"
                "【Unique Skill · 二刀流（Dual Blades）】\n\n"
                "那是系统只授予反应速度最快之人的隐藏剑技。左手反握第二把剑柄的刹那，青白交错的十六道剑轨仿佛已烙印在视网膜上——"
                "属于「星爆气流斩」的时代，就此拉开帷幕。"
            ),
        }
    )
    out.append(
        {
            "key": "epilogue",
            "floor": 100,
            "arc": "幕间",
            "stage": "epilogue",
            "chapter": "终章",
            "title": "晚霞中的钢铁浮游城",
            "location": "苍穹之上 · 崩解的艾恩葛朗特",
            "habit": "",
            "body": (
                "百层终焉守卫化作光粒消散的那一刻，整座钢铁浮游城发出宛如长叹般的轻鸣。大地自边缘开始化为蓝白色的晶体，缓缓融进橘红的云海。\n\n"
                "没有恐惧，也没有遗憾。你与并肩走过漫长岁月的伙伴们并肩站在浮空的残垣之上，看第一缕真实世界的晨光刺破苍穹。\n\n"
                "「攻略完成。这一路走来的每一天，都不是虚拟的数据——它们已经长成你身体里真正的力量了。」\n\n"
                "若你还想继续磨砺剑锋，随时可以从红玉宫之巅开启「新艾恩葛朗特 EX」，带着所有的装备与记忆，再赴一场全新的百层之约。"
            ),
        }
    )
    return out


CHAPTERS: list[dict] = _build_chapters()
ARCS: list[str] = list(dict.fromkeys(c["arc"] for c in CHAPTERS))


def is_unlocked(ch: dict, player: Player) -> bool:
    st = ch["stage"]
    f = ch["floor"]
    stats = player.stats or {}
    cleared_max = max(stats.get("max_floor_cleared", 0), 100 if stats.get("aincrad_cleared") else 0)
    if st == "prologue":
        return True
    if st == "revive":
        return stats.get("revives", 0) >= 1
    if st == "dual_blades":
        return bool(stats.get("dual_blades"))
    if st == "epilogue":
        return stats.get("aincrad_cleared", 0) >= 1
    if st == "start":
        return player.floor >= f or cleared_max >= f
    if st == "mid":
        return player.floor > f or cleared_max >= f or (player.floor == f and (player.exploration >= 50 or player.boss_hp is not None))
    if st == "gate":
        return player.floor > f or cleared_max >= f or (player.floor == f and player.boss_hp is not None)
    if st == "clear":
        return player.floor > f or cleared_max >= f
    return False


def unlocked_keys(player: Player) -> set[str]:
    return {c["key"] for c in CHAPTERS if is_unlocked(c, player)}


def unread_count(player: Player) -> int:
    read = set((player.stats or {}).get("read_chapters", []))
    return len(unlocked_keys(player) - read)


def mark_read(player: Player, key: str | None = None) -> None:
    stats = dict(player.stats or {})
    read = set(stats.get("read_chapters", []))
    unlocked = unlocked_keys(player)
    if key is None or key == "all":
        read |= unlocked
    elif key in unlocked:
        read.add(key)
    stats["read_chapters"] = sorted(read)
    player.stats = stats


def view(player: Player) -> dict:
    read = set((player.stats or {}).get("read_chapters", []))
    out = []
    unlocked_n = 0
    for c in CHAPTERS:
        ok = is_unlocked(c, player)
        if ok:
            unlocked_n += 1
        fl = content.floor_for(c["floor"]) if ok and c["stage"] in ("start", "mid", "gate", "clear") else None
        out.append(
            {
                "key": c["key"],
                "floor": c["floor"],
                "arc": c["arc"],
                "stage": c["stage"],
                "chapter": c["chapter"],
                "title": c["title"] if ok else "？？？",
                "location": c["location"] if ok else f"第 {c['floor']} 层 · 未踏足领域",
                "habit": c["habit"] if ok else "",
                "habit_line": fl.get("habit_line", "") if fl else "",
                "scene": assets.chapter_scene(c["key"], c["floor"]) if ok else None,
                "boss_sprite": assets.boss_sprite(c["floor"]) if ok and c["stage"] == "gate" else None,
                "cameo": assets.CHAPTER_CAMEOS.get(c["key"]) if ok else None,
                "body": c["body"] if ok else "",
                "unlocked": ok,
                "unread": ok and c["key"] not in read,
            }
        )
    return {
        "arcs": ARCS,
        "current_floor": player.floor,
        "chapters": out,
        "unlocked": unlocked_n,
        "total": len(CHAPTERS),
        "unread": len(unlocked_keys(player) - read),
    }


def companion_line(
    player: Player,
    *,
    daily_done: int,
    daily_total: int,
    full_today: bool,
    packs_unopened: int,
    grace_days_left: int,
    max_hp: int = 100,
    rng=random,
) -> dict:
    """Pick an Aincrad frontline companion line matching current player state."""
    boss = content.boss_for(player.floor)
    hp_ratio = player.hp / max(1, max_hp)
    streak = player.clear_streak + (1 if full_today else 0)
    left = max(0, daily_total - daily_done)

    if player.revive_quest >= 0:
        state = "revive"
    elif hp_ratio <= 0.35:
        state = "low_hp"
    elif player.boss_hp is not None:
        state = "boss"
    elif full_today and streak >= 3:
        state = "full_streak"
    elif full_today:
        state = "full"
    elif packs_unopened >= 3:
        state = "packs"
    elif grace_days_left > 0 and player.floor == 1 and daily_done == 0:
        state = "grace"
    elif left > 0:
        state = "left"
    else:
        state = "idle"

    pool = _COMPANIONS["lines"][state]
    picked = rng.choice(pool)
    quote = picked["quote"].format(
        floor=player.floor,
        boss=boss["name"],
        explore=int(player.exploration),
        left=left,
        streak=streak,
        packs=packs_unopened,
    )
    return {
        "key": picked["key"],
        "name": picked["name"],
        "role": picked["role"],
        "avatar": avatar_for(picked["key"]),
        "quote": quote,
    }


def argo_briefing(
    kind: str,
    rate: float | None,
    best: dict | None,
    worst: dict | None,
    full_clear_days: int,
    days: int,
    *,
    streak: int = 0,
    floor: int | None = None,
    boss_name: str | None = None,
    boss_hp_pct: int | None = None,
    rng=random,
) -> dict:
    period = "本周" if kind == "week" else "本月"
    pct = round(rate * 100) if rate is not None else None
    if pct is None:
        tier = "none"
    elif pct >= 90:
        tier = "high"
    elif pct >= 70:
        tier = "good"
    elif pct >= 45:
        tier = "mid"
    else:
        tier = "low"

    lead = rng.choice(_COMPANIONS["briefing"][tier]).format(period=period, pct=pct or 0)
    tpl = _COMPANIONS["notes"]
    notes = []
    if best and best["rate"] and best["rate"] >= 0.6:
        notes.append(tpl["best"].format(name=best["name"], done=best["done"], possible=best["possible"]))
    if worst and worst is not best and worst["rate"] is not None and worst["rate"] < 0.6:
        notes.append(tpl["worst"].format(name=worst["name"], done=worst["done"], possible=worst["possible"]))
    if full_clear_days and days:
        notes.append(tpl["days"].format(days=days, full=full_clear_days))
    if streak >= 3:
        notes.append(tpl["streak"].format(streak=streak))
    if floor is not None and boss_name and boss_hp_pct is not None:
        notes.append(tpl["boss"].format(floor=floor, boss=boss_name, hp=boss_hp_pct))

    argo = _COMPANIONS["speakers"]["argo"]
    return {
        "speaker": argo["name"],
        "role": argo["role"],
        "avatar": avatar_for("argo"),
        "lead": lead,
        "notes": notes,
    }
