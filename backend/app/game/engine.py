"""Game engine: quest completion, undo and daily settlement.

Every function takes the game day explicitly (`today`), so the rules can be tested
without touching the clock. The caller commits the session.
"""

import random
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import CheckIn, DayRecord, Goal, Item, Pack, Player
from . import achievements, assets, content, easter_eggs, festivals, items, packs, rules, sidequests, story
from .common import add_event, bump, stat_max, unlock_title

ATTR_FIELDS = {"STR": "attr_str", "AGI": "attr_agi", "INT": "attr_int", "VIT": "attr_vit", "SPR": "attr_spr"}
DAILY_KINDS = ("daily", "avoid")


class GameError(Exception):
    pass


# --------------------------------------------------------------------------- time


def game_day(player: Player | None, now: datetime | None = None) -> date:
    """The current game day: local date in the player's timezone, shifted by the day-start hour."""
    tz = player.timezone if player else "Asia/Singapore"
    hour = player.day_start_hour if player else 4
    now = now or datetime.now(timezone.utc)
    local = now.astimezone(ZoneInfo(tz))
    return (local - timedelta(hours=hour)).date()


def week_start(d: date) -> date:
    return d - timedelta(days=d.weekday())


def is_active_on(goal: Goal, d: date, strict: bool = False) -> bool:
    """Whether a goal counts on day d. strict=True requires it to exist before d (used for penalties)."""
    if goal.archived_day is not None and goal.archived_day <= d:
        return False
    return goal.created_day < d if strict else goal.created_day <= d


# --------------------------------------------------------------------------- helpers


def gain_exp(db: Session, player: Player, amount: int, day: date, effects: list | None = None) -> None:
    old_level = rules.level_info(player.total_exp)[0]
    player.total_exp += amount
    new_level = rules.level_info(player.total_exp)[0]
    for lv in range(old_level + 1, new_level + 1):
        add_event(db, day, "levelup", f"等级突破！晋升至 Lv.{lv}", {"level": lv})
        if effects is not None:
            effects.append({"type": "levelup", "level": lv})


def checkin_for(db: Session, goal_id: int, day: date) -> CheckIn | None:
    return db.scalar(select(CheckIn).where(CheckIn.goal_id == goal_id, CheckIn.day == day))


def week_count(db: Session, goal_id: int, d: date) -> int:
    ws = week_start(d)
    return db.scalar(
        select(func.count()).select_from(CheckIn).where(CheckIn.goal_id == goal_id, CheckIn.day >= ws, CheckIn.day <= d)
    )


def day_record(db: Session, day: date) -> DayRecord:
    rec = db.get(DayRecord, day)
    if rec is None:
        rec = DayRecord(day=day, full_clear=False, bonus_exp=0, bonus_hp=0, bonus_coins=0, active=0, missed=0,
                        hp_loss=0, settled=False)
        db.add(rec)
    return rec


def max_hp(bonus: dict) -> int:
    return rules.MAX_HP + int(bonus.get("max_hp", 0))


def active_weapon(db: Session, player: Player) -> str:
    """Weapon type used for sword-skill names: the equipped weapon, else the starting choice."""
    base = db.scalar(select(Item.base).where(Item.equipped == "weapon"))
    return base or player.weapon


def clamp_hp(db: Session, player: Player) -> None:
    player.hp = min(player.hp, max_hp(items.current_bonuses(db)))


def _grant_pack(db: Session, player: Player, kind: str, day: date, source: str, effects: list | None,
                attribute: str | None = None) -> Pack:
    pack = packs.grant(db, kind, day, player.floor, source, attribute)
    info = packs.pack_info(kind, attribute)
    add_event(db, day, "pack", f"获得战利品【{info['name']}】（{source}）", {"pack_id": pack.id, "kind": kind})
    if effects is not None:
        effects.append({"type": "pack", "id": pack.id, "kind": kind, "name": info["name"], "colors": info["colors"],
                        "icon": info["icon"], "size": info["size"]})
    return pack


def _undo_log(player: Player, today: date) -> dict:
    """Today's record of progress that lives in player.stats (side quests, festivals, counters).

    Undo only works on today's check-ins, so the log is reset whenever the day changes.
    """
    log = (player.stats or {}).get("undo_log") or {}
    if log.get("day") != today.isoformat():
        return {"day": today.isoformat(), "ci": {}, "fc": []}
    return {"day": log["day"], "ci": dict(log.get("ci") or {}), "fc": list(log.get("fc") or [])}


def _save_undo_log(player: Player, log: dict) -> None:
    stats = dict(player.stats or {})
    stats["undo_log"] = log
    player.stats = stats


def _revoke_pack(db: Session, pack_id: int | None) -> bool:
    """Remove a granted pack if it has not been opened yet. Returns True if removed."""
    pack = db.get(Pack, pack_id) if pack_id else None
    if pack is None or pack.opened:
        return False
    db.delete(pack)
    return True


# --------------------------------------------------------------------------- player


def create_player(db: Session, name: str, weapon: str, today: date) -> Player:
    if db.get(Player, 1) is not None:
        raise GameError("角色已存在")
    if weapon not in content.WEAPONS:
        raise GameError("未知的武器类型")
    name = name.strip()
    if not name:
        raise GameError("请输入角色名")
    player = Player(
        id=1,
        name=name[:40],
        weapon=weapon,
        total_exp=0,
        hp=rules.MAX_HP,
        coins=0,
        floor=1,
        exploration=0.0,
        attr_str=0,
        attr_agi=0,
        attr_int=0,
        attr_vit=0,
        attr_spr=0,
        deaths=0,
        revive_quest=-1,
        clear_streak=0,
        best_clear_streak=0,
        pack_progress=0,
        attr_progress={},
        pity=0,
        stats={},
        difficulty=rules.DEFAULT_DIFFICULTY,
        day_start_hour=4,
        timezone="Asia/Singapore",
        created_day=today,
        last_settled_day=today - timedelta(days=1),
    )
    db.add(player)
    boss = content.boss_for(1)
    add_event(
        db, today, "system",
        f"剑士 {player.name} 踏入艾恩葛朗特第 1 层【{boss['region']}】。踏破迷宫区，讨伐守关领主【{boss['name']}】！",
    )
    _grant_pack(db, player, "basic", today, "初入艾恩葛朗特", None)
    easter_eggs.check_name_egg(db, player, today)
    return player


def start_new_cycle(db: Session, player: Player, today: date) -> list[dict]:
    """Begin New Aincrad EX (二周目+) after clearing 100F, preserving gear, level, titles & chronicle."""
    stats = dict(player.stats or {})
    if not stats.get("awaiting_new_cycle"):
        raise GameError("尚未攻略第 100 层红玉宫，无法开启新周目")
    cycle = int(stats.get("cycle", 1)) + 1
    stats["cycle"] = cycle
    stats["awaiting_new_cycle"] = False
    player.stats = stats
    player.floor = 1
    player.exploration = 0.0
    player.boss_hp = None
    effects: list[dict] = []
    add_event(
        db, today, "system",
        f"开启「新艾恩葛朗特 EX」第 {cycle} 周目！带着全部武装、剑技与回忆，再度踏入起始之城镇！",
        {"cycle": cycle},
    )
    effects.append({"type": "new_cycle", "cycle": cycle})
    achievements.evaluate(db, player, today, effects)
    return effects


# --------------------------------------------------------------------------- check-in


def check_in(db: Session, player: Player, goal: Goal, today: date, note: str = "", rng=random,
             now: datetime | None = None) -> list[dict]:
    if goal.archived_day is not None:
        raise GameError("该委托已归档")
    if goal.kind == "todo" and goal.done:
        raise GameError("该支线委托已达成")
    if checkin_for(db, goal.id, today) is not None:
        raise GameError("今日已达成该委托")

    before_chapters = story.unlocked_keys(player)
    bonus = items.current_bonuses(db)
    fbuff = festivals.active_buffs(today)
    weapon = active_weapon(db, player)
    effects: list[dict] = []
    counters: dict[str, int] = {}  # stats counters bumped by this check-in, taken back on undo

    base_exp = rules.EXP_BY_DIFFICULTY[goal.difficulty]
    exp_pct = bonus["exp_pct"] + bonus["attr_exp"].get(goal.attribute, 0) + fbuff["exp_pct"]
    exp = round(base_exp * (1 + exp_pct / 100))
    coins = round(rules.COINS_BY_DIFFICULTY[goal.difficulty] * (1 + (bonus["coin_pct"] + fbuff["coin_pct"]) / 100))
    attr = rules.ATTR_BY_DIFFICULTY[goal.difficulty]
    prof = 0
    if goal.kind != "todo":
        prof = min(rules.PROF_BY_DIFFICULTY[goal.difficulty], rules.PROF_MAX - goal.proficiency)

    old_tier = rules.skill_tier(goal.proficiency)
    goal.proficiency += prof
    new_tier = rules.skill_tier(goal.proficiency)
    goal.last_done_day = today if goal.last_done_day is None else max(goal.last_done_day, today)
    if goal.kind == "todo":
        goal.done = True
    field = ATTR_FIELDS[goal.attribute]
    setattr(player, field, getattr(player, field) + attr)
    player.coins += coins

    ci = CheckIn(goal_id=goal.id, day=today, note=note.strip()[:500], exp=exp, prof=prof, attr=attr, coins=coins,
                 packs=[], floor_at=player.floor)
    effects.append({"type": "exp", "amount": exp, "bonus": exp - base_exp})
    effects.append({"type": "coins", "amount": coins})
    heal_cap = rules.CHECKIN_HP + fbuff["heal_bonus"]
    ci.hp = max(0, min(heal_cap, max_hp(bonus) - player.hp))
    if ci.hp:
        player.hp += ci.hp
        effects.append({"type": "hp", "amount": ci.hp})
    if prof:
        effects.append({"type": "prof", "goal": goal.name, "amount": prof, "total": goal.proficiency})

    # Combat: explore the labyrinth, or hit the boss once its room is open.
    move = content.move_for(weapon, new_tier if goal.kind != "todo" else 0)
    awaiting_ex = bool((player.stats or {}).get("awaiting_new_cycle"))
    if awaiting_ex:
        add_event(
            db, today, "checkin",
            f"在红玉宫之巅巡礼修行，达成【{goal.name}】（可随时开启新艾恩葛朗特 EX 二周目）",
            {"goal_id": goal.id, "exp": exp},
        )
    elif player.boss_hp is None:
        before = player.exploration
        gain = rules.exploration_gain(base_exp) * (1 + (bonus["explore_pct"] + fbuff["explore_pct"]) / 100)
        player.exploration = min(100.0, round(before + gain, 2))
        ci.exploration = round(player.exploration - before, 2)
        effects.append({"type": "explore", "amount": ci.exploration, "total": player.exploration, "floor": player.floor})
        add_event(
            db, today, "checkin",
            f"达成【{goal.name}】，第 {player.floor} 层迷宫探索度 +{ci.exploration:g}%（{player.exploration:g}%）",
            {"goal_id": goal.id, "exp": exp},
        )
        if player.exploration >= 100:
            player.boss_hp = rules.boss_max_hp(player.floor)
            boss = content.boss_for(player.floor)
            intro = boss["boss_intro"] or boss["desc"]
            effects.append({
                "type": "boss_appear",
                "name": boss["name"],
                "desc": intro,
                "floor": player.floor,
                "sprite": assets.boss_sprite(player.floor),
            })
            add_event(db, today, "boss", f"第 {player.floor} 层迷宫区踏破！王座厅巨门开启——【{boss['name']}】现身！{intro}")
    else:
        boss = content.boss_for(player.floor)
        crit_rate = rules.BASE_CRIT + rules.CRIT_PER_TIER * new_tier + (bonus["crit"] + fbuff["crit"]) / 100
        crit = rng.random() < crit_rate
        starburst = False
        if crit and (player.stats or {}).get("dual_blades") and rng.random() < 0.35:
            starburst = True
            move = "星爆气流斩"
        mult = (1 + rules.DAMAGE_PER_TIER * new_tier) * (1 + (bonus["boss_dmg"] + fbuff["boss_dmg"]) / 100)
        mult *= rng.uniform(0.9, 1.1) * (2 if crit else 1) * (1.5 if starburst else 1)
        dmg = max(1, round(base_exp * rules.DAMAGE_SCALE * mult))
        stat_max(player, "max_damage", dmg)
        dmg = min(dmg, player.boss_hp)
        player.boss_hp -= dmg
        ci.boss_damage, ci.crit = dmg, crit
        if crit:
            bump(player, "crits")
        if starburst:
            bump(player, "starburst_count")
            counters["starburst_count"] = 1
            easter_eggs.unlock(db, player, "starburst_stream", today, effects)
        effects.append({
            "type": "damage",
            "amount": dmg,
            "crit": crit,
            "starburst": starburst,
            "move": move,
            "target": boss["name"],
        })
        if starburst:
            add_event(
                db, today, "attack",
                f"达成【{goal.name}】，双剑解放！对【{boss['name']}】发动十六连击【星爆气流斩】，造成 {dmg} 点毁灭伤害！",
                {"goal_id": goal.id, "damage": dmg, "crit": True, "starburst": True},
            )
        else:
            add_event(
                db, today, "attack",
                f"达成【{goal.name}】，对【{boss['name']}】发动剑技【{move}】，{'会心一击！' if crit else ''}造成 {dmg} 点伤害",
                {"goal_id": goal.id, "damage": dmg, "crit": crit},
            )
        if player.boss_hp <= 0:
            _defeat_boss(db, player, today, effects)

    db.add(ci)
    gain_exp(db, player, exp, today, effects)

    for t in range(old_tier + 1, new_tier + 1):
        move_t = content.move_for(weapon, t)
        effects.append({"type": "skill", "goal": goal.name, "rank": rules.SKILL_RANKS[t], "move": move_t})
        add_event(db, today, "skill", f"【{goal.name}】熟练度突破 {rules.SKILL_TIERS[t - 1]}，领悟剑技【{move_t}】！")
        if t == len(rules.SKILL_TIERS):
            unlock_title(db, f"master_{goal.id}", f"{goal.name}·极意", f"【{goal.name}】熟练度达到 {rules.PROF_MAX}", today, effects)

    # Loot coffers earned by completing quests.
    granted = []
    player.pack_progress += 1
    if player.pack_progress >= packs.BASIC_EVERY:
        player.pack_progress = 0
        p = _grant_pack(db, player, "basic", today, f"累计达成 {packs.BASIC_EVERY} 次委托", effects)
        granted.append({"id": p.id, "kind": "basic"})
    progress = dict(player.attr_progress or {})
    progress[goal.attribute] = progress.get(goal.attribute, 0) + 1
    if progress[goal.attribute] >= packs.ATTR_EVERY:
        progress[goal.attribute] = 0
        name = items.ATTR_NAMES[goal.attribute]
        p = _grant_pack(db, player, "attr", today, f"{name}委托累计 {packs.ATTR_EVERY} 次", effects, goal.attribute)
        granted.append({"id": p.id, "kind": "attr"})
    player.attr_progress = progress
    ci.packs = granted

    if now is not None:
        local = now.astimezone(ZoneInfo(player.timezone))
        if player.day_start_hour <= local.hour < rules.EARLY_HOUR:
            bump(player, "early")
            counters["early"] = 1

    full_cleared_now = False
    if goal.kind in DAILY_KINDS:
        db.flush()
        full_cleared_now = _check_full_clear(db, player, today, effects, bonus)

    db.flush()
    sq_gains = sidequests.on_checkin(player, attribute=goal.attribute, full_clear_now=full_cleared_now)
    fest_gains = festivals.on_checkin(player, today)
    counters.update(easter_eggs.check_on_checkin(db, player, goal, today, effects, now=now))

    # Remember what this check-in added, so undo can take it back. Side-quest progress earned by the
    # day's full clear is kept apart: it goes away when the full clear does, whichever quest is undone.
    log = _undo_log(player, today)
    log["ci"][str(goal.id)] = {"sq": [g for g in sq_gains if not g[3]], "fest": fest_gains, "counters": counters}
    log["fc"].extend(g for g in sq_gains if g[3])
    _save_undo_log(player, log)

    new_chapters = story.unlocked_keys(player) - before_chapters
    for ch in story.CHAPTERS:
        if ch["key"] in new_chapters:
            add_event(db, today, "story", f"解锁编年史【{ch['chapter']} · {ch['title']}】", {"key": ch["key"]})
            effects.append({"type": "story", "key": ch["key"], "chapter": ch["chapter"], "title": ch["title"], "location": ch["location"]})

    achievements.evaluate(db, player, today, effects)
    return effects


def _defeat_boss(db: Session, player: Player, today: date, effects: list) -> None:
    floor = player.floor
    boss = content.boss_for(floor)
    bonus = 100 * floor
    coins = rules.BOSS_COINS_PER_FLOOR * floor
    defeat = boss["boss_defeat"]
    stat_max(player, "max_floor_cleared", floor)
    player.coins += coins
    unlock_title(db, f"floor_{floor}", boss["title"], f"击破第 {floor} 层领主【{boss['name']}】", today, effects)

    if floor >= 100:
        player.floor = 100
        player.exploration = 100.0
        player.boss_hp = None
        stats = dict(player.stats or {})
        prev_clears = int(stats.get("aincrad_cleared", 0))
        stats["aincrad_cleared"] = prev_clears + 1
        stats["awaiting_new_cycle"] = True
        stats.setdefault("cleared_100_day", today.isoformat())
        player.stats = stats
        effects.append({
            "type": "aincrad_cleared",
            "name": boss["name"],
            "floor": 100,
            "exp": bonus,
            "coins": coins,
            "defeat": defeat,
            "clears": prev_clears + 1,
        })
        add_event(
            db, today, "boss",
            f"CONGRATULATIONS！第 100 层红玉宫【{boss['name']}】讨伐完成！{defeat} 获得 {bonus} EXP、{coins} 柯尔！",
            {"aincrad_cleared": True},
        )
        unlock_title(db, "aincrad_liberator", "艾恩葛朗特解放者", "踏破第 100 层红玉宫，解放钢铁浮游城", today, effects)
        _grant_pack(db, player, "gold", today, "攻略第 100 层红玉宫", effects)
        _grant_pack(db, player, "gold", today, "艾恩葛朗特解放纪念", effects)
        if prev_clears == 0:
            relic = items.make_canon_item(
                "liberator_shield",
                day=today.isoformat(),
                floor=100,
                source="攻略第 100 层红玉宫",
                pack_name="红玉宫终焉馈赠",
            )
            db.add(relic)
            db.flush()
            bump(player, "items_obtained", 1)
            bump(player, "ssr", 1)
            bump(player, "ur", 1)
            add_event(db, today, "loot", f"红玉宫终焉赐福：获得神话圣武【{relic.name}】（UR）！", {"item_id": relic.id})
        gain_exp(db, player, bonus, today, effects)
        return

    player.floor += 1
    player.exploration = 0.0
    player.boss_hp = None
    effects.append({
        "type": "boss_defeated",
        "name": boss["name"],
        "floor": floor,
        "exp": bonus,
        "coins": coins,
        "defeat": defeat,
        "sprite": assets.boss_sprite(floor),
    })
    add_event(
        db, today, "boss",
        f"讨伐【{boss['name']}】成功！{defeat} 获得 {bonus} EXP、{coins} 柯尔，第 {floor + 1} 层转移门已激活！",
    )
    _grant_pack(db, player, "boss", today, f"讨伐第 {floor} 层领主", effects)
    gain_exp(db, player, bonus, today, effects)


def _check_full_clear(db: Session, player: Player, today: date, effects: list, bonus: dict) -> bool:
    rec = day_record(db, today)
    if rec.full_clear:
        return False
    dailies = db.scalars(select(Goal).where(Goal.kind.in_(DAILY_KINDS))).all()
    required = [g for g in dailies if is_active_on(g, today)]
    if not required:
        return False
    done = set(db.scalars(select(CheckIn.goal_id).where(CheckIn.day == today)))
    if any(g.id not in done for g in required):
        return False
    rec.full_clear = True
    rec.bonus_exp = rules.FULL_CLEAR_EXP
    rec.bonus_hp = max(0, min(rules.FULL_CLEAR_HP + int(bonus["fullclear_hp"]), max_hp(bonus) - player.hp))
    rec.bonus_coins = round(rules.FULL_CLEAR_COINS * (1 + bonus["coin_pct"] / 100))
    player.hp += rec.bonus_hp
    player.coins += rec.bonus_coins
    effects.append({"type": "fullclear", "exp": rec.bonus_exp, "hp": rec.bonus_hp, "coins": rec.bonus_coins})
    add_event(db, today, "fullclear",
              f"今日日常委托全数肃清！全清褒奖 EXP +{rec.bonus_exp}，HP +{rec.bonus_hp}，柯尔 +{rec.bonus_coins}")
    rec.pack_id = _grant_pack(db, player, "fullclear", today, "当日全清", effects).id
    gain_exp(db, player, rec.bonus_exp, today, effects)
    return True


def undo_check_in(db: Session, player: Player, goal: Goal, today: date) -> None:
    ci = checkin_for(db, goal.id, today)
    if ci is None:
        raise GameError("今日尚未达成该委托，无法撤回")

    log = _undo_log(player, today)
    added = log["ci"].pop(str(goal.id), None) or {}
    if goal.kind in DAILY_KINDS:
        rec = db.get(DayRecord, today)
        if rec is not None and rec.full_clear:
            player.total_exp = max(0, player.total_exp - rec.bonus_exp)
            player.hp = max(1, player.hp - rec.bonus_hp)
            player.coins = max(0, player.coins - rec.bonus_coins)
            _revoke_pack(db, rec.pack_id)
            rec.full_clear, rec.bonus_exp, rec.bonus_hp, rec.bonus_coins, rec.pack_id = False, 0, 0, 0, None
            sidequests.revert(player, log["fc"])
            log["fc"] = []
    sidequests.revert(player, added.get("sq") or [])
    festivals.revert(player, added.get("fest") or [])
    for key, n in (added.get("counters") or {}).items():
        bump(player, key, -min(n, (player.stats or {}).get(key, 0)))
    _save_undo_log(player, log)

    player.total_exp = max(0, player.total_exp - ci.exp)
    player.coins = max(0, player.coins - ci.coins)
    player.hp = max(1, player.hp - (ci.hp or 0))
    goal.proficiency = max(0, goal.proficiency - ci.prof)
    field = ATTR_FIELDS[goal.attribute]
    setattr(player, field, max(0, getattr(player, field) - ci.attr))
    if ci.crit:
        bump(player, "crits", -1)

    # Pack progress: give back the step, or take back the pack it completed (if still sealed).
    granted = {p["kind"]: p["id"] for p in (ci.packs or [])}
    if "basic" in granted:
        if _revoke_pack(db, granted["basic"]):
            player.pack_progress = packs.BASIC_EVERY - 1
    else:
        player.pack_progress = max(0, player.pack_progress - 1)
    progress = dict(player.attr_progress or {})
    if "attr" in granted:
        if _revoke_pack(db, granted["attr"]):
            progress[goal.attribute] = packs.ATTR_EVERY - 1
    else:
        progress[goal.attribute] = max(0, progress.get(goal.attribute, 0) - 1)
    player.attr_progress = progress

    # Floor progress is only rolled back while still on the same floor.
    if player.floor == ci.floor_at:
        if ci.exploration > 0:
            if player.boss_hp is not None and player.boss_hp == rules.boss_max_hp(player.floor):
                player.boss_hp = None  # the boss appeared because of this check-in and is untouched
            if player.boss_hp is None:
                player.exploration = max(0.0, round(player.exploration - ci.exploration, 2))
        if ci.boss_damage > 0 and player.boss_hp is not None:
            player.boss_hp = min(rules.boss_max_hp(player.floor), player.boss_hp + ci.boss_damage)

    if goal.kind == "todo":
        goal.done = False
    db.delete(ci)
    db.flush()
    goal.last_done_day = db.scalar(select(func.max(CheckIn.day)).where(CheckIn.goal_id == goal.id))
    add_event(db, today, "system", f"撤回了【{goal.name}】的当日记录")


# --------------------------------------------------------------------------- settlement


def settle(db: Session, player: Player, today: date) -> None:
    """Settle every finished day that has not been settled yet (days before `today`)."""
    d = player.last_settled_day + timedelta(days=1)
    if d >= today:
        return
    bonus = items.current_bonuses(db)
    died = False
    while d < today:
        died = _settle_day(db, player, d, died, bonus)
        player.last_settled_day = d
        d += timedelta(days=1)
    achievements.evaluate(db, player, today)


def _settle_day(db: Session, player: Player, d: date, died: bool, bonus: dict) -> bool:
    rec = day_record(db, d)
    if rec.settled:
        return died
    preset = rules.DIFFICULTY_PRESETS.get(player.difficulty, rules.DIFFICULTY_PRESETS["standard"])
    miss_hp = max(1, preset["miss_hp"] - int(bonus["miss_reduce"]))
    goals = db.scalars(select(Goal).where(Goal.kind != "todo")).all()
    done_ids = set(db.scalars(select(CheckIn.goal_id).where(CheckIn.day == d)))

    counted = [g for g in goals if g.kind in DAILY_KINDS and is_active_on(g, d)]
    penalized = [g for g in counted if is_active_on(g, d, strict=True)]
    missed = [g for g in penalized if g.id not in done_ids]
    loss = len(missed) * miss_hp

    weekly_short: list[tuple[Goal, int]] = []
    if d.weekday() == 6:  # Sunday closes the week
        ws = week_start(d)
        for g in goals:
            if g.kind != "weekly" or g.created_day >= ws or (g.archived_day is not None and g.archived_day <= d):
                continue
            short = max(0, (g.weekly_target or 1) - week_count(db, g.id, d))
            if short:
                weekly_short.append((g, short))
                loss += short * miss_hp
    loss = min(loss, preset["daily_cap"])

    # Frontline adaptation period: misses are reported but cost no HP.
    spared = 0
    if loss > 0 and d < player.created_day + timedelta(days=rules.GRACE_DAYS):
        spared, loss = loss, 0

    guarded = False
    if loss > 0 and bonus["guard"] and player.guard_week != week_start(d):
        player.guard_week = week_start(d)
        guarded, loss = True, 0

    # Full-clear streak and revive quest.
    if rec.full_clear:
        player.clear_streak += 1
        player.best_clear_streak = max(player.best_clear_streak, player.clear_streak)
    elif counted:
        player.clear_streak = 0

    if d.weekday() == 6:
        week = [db.get(DayRecord, d - timedelta(days=i)) for i in range(7)]
        if all(r is not None and r.full_clear for r in week):
            bump(player, "perfect_weeks")

    if player.revive_quest >= 0:
        if rec.full_clear:
            player.revive_quest += 1
            if player.revive_quest >= rules.REVIVE_QUEST_DAYS:
                player.revive_quest = -1
                player.hp = max_hp(bonus)
                bump(player, "revives")
                add_event(
                    db, d, "revive",
                    f"复归试炼达成！连续 {rules.REVIVE_QUEST_DAYS} 天全清，HP 完全恢复，获得 {rules.REVIVE_BONUS_EXP} EXP",
                    notice=True,
                )
                gain_exp(db, player, rules.REVIVE_BONUS_EXP, d)
        elif counted:
            player.revive_quest = 0

    rec.active = len(counted)
    rec.missed = len(missed)
    rec.hp_loss = 0
    falls = False
    if loss > 0:
        before = player.hp
        player.hp -= loss
        rec.hp_loss = loss
        if player.hp <= 0:
            if died:
                player.hp = 1  # at most one fall per settlement run
                rec.hp_loss = before - 1
            else:
                died = falls = True

    if counted or weekly_short:
        parts = []
        if rec.full_clear:
            parts.append(f"日常委托全数肃清！连续全清 {player.clear_streak} 天")
        elif missed:
            names = "、".join(g.name for g in missed[:3]) + ("等" if len(missed) > 3 else "")
            parts.append(f"未达成 {len(missed)} 项日常委托（{names}）")
        else:
            parts.append(f"达成 {sum(g.id in done_ids for g in counted)}/{len(counted)} 项日常委托")
        if weekly_short:
            parts.append("周常委托未达标：" + "、".join(f"{g.name}差{s}次" for g, s in weekly_short))
        if spared:
            parts.append(f"前线适应期免除损伤（原 -{spared} HP）")
        if guarded:
            parts.append("转移结晶发动，抵消本次 HP 损伤")
        if rec.hp_loss:
            parts.append(f"HP -{rec.hp_loss}")
        add_event(
            db, d, "settle", f"{d.month}月{d.day}日战况结算：" + "，".join(parts),
            {"full_clear": rec.full_clear, "missed": len(missed), "hp_loss": rec.hp_loss, "streak": player.clear_streak,
             "guarded": guarded, "spared": spared},
            notice=True,
        )
    if falls:
        _fall(db, player, d, bonus)

    # Long breaks slowly erode skills.
    for g in goals:
        limit = rules.DECAY_AFTER_DAYS.get(g.kind)
        if limit is None or not is_active_on(g, d, strict=True):
            continue
        idle = (d - (g.last_done_day or g.created_day)).days
        if idle >= limit and g.proficiency > 0:
            if idle == limit:
                add_event(db, d, "decay", f"【{g.name}】已荒疏 {limit} 日，剑技熟练度开始滑落")
            g.proficiency = max(0, g.proficiency - rules.DECAY_PER_DAY)

    rec.settled = True
    return died


def _fall(db: Session, player: Player, d: date, bonus: dict) -> None:
    penalty = 0 if bonus["feather"] else rules.death_exp_penalty(player.total_exp, player.difficulty)
    player.total_exp -= penalty
    player.hp = rules.REVIVE_HP
    player.deaths += 1
    player.revive_quest = 0
    player.clear_streak = 0
    lost = "还魂圣晶护住了你的历战经验。" if bonus["feather"] else f"损失 {penalty} EXP。"
    add_event(
        db, d, "death",
        f"HP 归零，重伤撤退至起始之城镇……{lost}"
        f"复归试炼：连续 {rules.REVIVE_QUEST_DAYS} 天肃清全部日常委托。",
        {"exp_lost": penalty},
        notice=True,
    )


# --------------------------------------------------------------------------- items


def open_pack(db: Session, player: Player, pack: Pack, today: date, rng=random) -> tuple[list[Item], list[dict]]:
    try:
        made = packs.open_pack(db, player, pack, rng, active_weapon(db, player))
    except ValueError as e:
        raise GameError(str(e)) from e
    bump(player, "items_obtained", len(made))
    bump(player, "ssr", sum(1 for it in made if items.rarity_index(it.rarity) >= 3))
    bump(player, "ur", sum(1 for it in made if it.rarity == "UR"))
    best = max(made, key=lambda it: (items.rarity_index(it.rarity), it.score))
    if items.rarity_index(best.rarity) >= 3:
        add_event(db, today, "loot", f"解封【{packs.pack_info(pack.kind, pack.attribute)['name']}】，获得 {best.rarity} 名器【{best.name}】！",
                  {"item_id": best.id, "rarity": best.rarity})
    effects: list[dict] = []
    achievements.evaluate(db, player, today, effects)
    return made, effects


def equip(db: Session, player: Player, item: Item, slot: str | None, today: date) -> list[dict]:
    allowed = items.EQUIP_SLOTS[item.slot]
    if slot is None:
        if item.equipped:
            return []
        taken = set(db.scalars(select(Item.equipped).where(Item.equipped.in_(allowed))))
        slot = next((s for s in allowed if s not in taken), allowed[0])
    if slot not in allowed:
        raise GameError("该装备无法佩于此栏位")
    current = db.scalar(select(Item).where(Item.equipped == slot))
    if current is not None and current.id != item.id:
        current.equipped = None
    item.equipped = slot
    db.flush()
    clamp_hp(db, player)
    effects: list[dict] = []
    achievements.evaluate(db, player, today, effects)
    return effects


def unequip(db: Session, player: Player, item: Item) -> None:
    item.equipped = None
    db.flush()
    clamp_hp(db, player)


def salvage(db: Session, player: Player, item_list: list[Item], today: date) -> tuple[int, list[dict]]:
    total = 0
    for it in item_list:
        if it.equipped or it.favorite:
            raise GameError("已装备或锁定的装备无法拆解")
        total += items.SALVAGE_COINS[it.rarity]
        db.delete(it)
    player.coins += total
    bump(player, "salvaged", len(item_list))
    if item_list:
        add_event(db, today, "salvage", f"拆解 {len(item_list)} 件装备，回收 {total} 柯尔")
    effects: list[dict] = []
    achievements.evaluate(db, player, today, effects)
    return total, effects
