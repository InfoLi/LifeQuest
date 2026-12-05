"""Turn models into the JSON the frontend uses."""

import calendar as pycal
from collections import defaultdict
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .game import achievements, assets, content, easter_eggs, festivals, items, packs, rules, sidequests, story
from .game.engine import DAILY_KINDS, active_weapon, backfill_candidates, checkin_for, is_active_on, max_hp, week_count
from .models import CheckIn, DayRecord, Event, Goal, Item, Player, Title, iso_utc

KIND_ORDER = {"daily": 0, "avoid": 1, "weekly": 2, "todo": 3}


def player_view(db: Session, player: Player, today: date) -> dict:
    level, into, needed = rules.level_info(player.total_exp)
    rec = db.get(DayRecord, today)
    full_today = bool(rec and rec.full_clear)
    title = db.get(Title, player.title_key) if player.title_key else None
    boss = content.boss_for(player.floor)
    preset = rules.DIFFICULTY_PRESETS.get(player.difficulty, rules.DIFFICULTY_PRESETS["standard"])
    bonus = items.current_bonuses(db)
    weapon = active_weapon(db, player)
    wielded = db.scalar(select(Item).where(Item.equipped == "weapon"))

    dailies = [
        g for g in db.scalars(select(Goal).where(Goal.archived_day.is_(None), Goal.kind.in_(DAILY_KINDS))).all()
        if is_active_on(g, today)
    ]
    done_today_ids = set(db.scalars(select(CheckIn.goal_id).where(CheckIn.day == today)))
    daily_done = sum(1 for g in dailies if g.id in done_today_ids)
    packs_unopened = packs.unopened_count(db)
    grace_left = max(0, (player.created_day + timedelta(days=rules.GRACE_DAYS) - today).days)
    chron_unlocked = len(story.unlocked_keys(player))
    chron_unread = story.unread_count(player)
    sq_ready = sidequests.ready_count(player)
    active_fests = festivals.active_views(player, today)
    active_fest = active_fests[0] if active_fests else None
    stats = player.stats or {}

    return {
        "name": player.name,
        "weapon": weapon,
        "weapon_name": content.WEAPONS[weapon]["name"],
        "weapon_role": content.WEAPONS[weapon]["role"],
        "start_weapon": player.weapon,
        "avatar": {"base": wielded.base, "rarity": wielded.rarity, "seed": wielded.seed, "name": wielded.name} if wielded else
        {"base": player.weapon, "rarity": "N", "seed": 1, "name": ""},
        "coins": player.coins,
        "badges": {
            "packs": packs_unopened,
            "achievements": achievements.claimable_count(db),
            "story": chron_unread,
            "sidequests": sq_ready,
            "festival": sum(1 for f in active_fests if f["can_claim"]),
        },
        "trophies": {"achieved": achievements.achieved_count(db), "total": len(achievements.ACHIEVEMENTS)},
        "chronicle": {"unlocked": chron_unlocked, "total": len(story.CHAPTERS), "unread": chron_unread},
        "sidequests": {"completed": sidequests.completed_count(player), "total": len(sidequests.SIDEQUESTS), "ready": sq_ready},
        "easter_eggs": {"found": len(easter_eggs.discovered(player)), "total": len(easter_eggs.EASTER_EGGS)},
        "festival": active_fest,
        "festivals": active_fests,
        "next_festival": None if active_fest else festivals.next_upcoming(player, today),
        "cycle": int(stats.get("cycle", 1)),
        "aincrad_cleared": int(stats.get("aincrad_cleared", 0)),
        "awaiting_new_cycle": bool(stats.get("awaiting_new_cycle")),
        "dual_blades": bool(stats.get("dual_blades")),
        "starburst_count": int(stats.get("starburst_count", 0)),
        "companion": story.companion_line(
            player,
            daily_done=daily_done,
            daily_total=len(dailies),
            full_today=full_today,
            packs_unopened=packs_unopened,
            grace_days_left=grace_left,
            max_hp=max_hp(bonus),
        ),
        "pack_progress": {"value": player.pack_progress, "every": packs.BASIC_EVERY},
        "title": title.name if title else None,
        "title_key": player.title_key,
        "level": level,
        "exp_into": into,
        "exp_needed": needed,
        "total_exp": player.total_exp,
        "hp": player.hp,
        "max_hp": max_hp(bonus),
        "grace_days_left": grace_left,
        "floor": player.floor,
        "region": boss["region"],
        "arc": boss["arc"],
        "tagline": boss["tagline"],
        "scene": assets.floor_scene(player.floor, player.exploration, player.boss_hp is not None),
        "monster": assets.floor_monster(player.floor, player.exploration),
        "exploration": player.exploration,
        "boss": {
            "name": boss["name"],
            "desc": boss["desc"],
            "intro": boss["boss_intro"],
            "habit": boss["habit"],
            "sprite": assets.boss_sprite(player.floor),
            "active": player.boss_hp is not None,
            "hp": player.boss_hp,
            "max_hp": rules.boss_max_hp(player.floor),
        },
        "attributes": {
            "STR": player.attr_str,
            "AGI": player.attr_agi,
            "INT": player.attr_int,
            "VIT": player.attr_vit,
            "SPR": player.attr_spr,
        },
        "deaths": player.deaths,
        "revive_quest": None
        if player.revive_quest < 0
        else {
            "progress": min(player.revive_quest + (1 if full_today else 0), rules.REVIVE_QUEST_DAYS),
            "need": rules.REVIVE_QUEST_DAYS,
        },
        "clear_streak": player.clear_streak + (1 if full_today else 0),
        "best_clear_streak": max(player.best_clear_streak, player.clear_streak + (1 if full_today else 0)),
        "full_clear_today": full_today,
        "settings": {
            "difficulty": player.difficulty,
            "difficulty_label": preset["label"],
            "day_start_hour": player.day_start_hour,
            "timezone": player.timezone,
        },
    }


def goal_view(db: Session, goal: Goal, today: date) -> dict:
    ci = checkin_for(db, goal.id, today)
    tier = rules.skill_tier(goal.proficiency)
    view = {
        "id": goal.id,
        "name": goal.name,
        "kind": goal.kind,
        "kind_name": content.KINDS[goal.kind],
        "difficulty": goal.difficulty,
        "attribute": goal.attribute,
        "description": goal.description,
        "weekly_target": goal.weekly_target,
        "due_day": goal.due_day.isoformat() if goal.due_day else None,
        "proficiency": goal.proficiency,
        "tier": tier,
        "rank": rules.SKILL_RANKS[tier],
        "next_tier_at": rules.next_tier_at(goal.proficiency),
        "done_today": ci is not None,
        "note_today": ci.note if ci else "",
        "done": goal.done,
        "archived": goal.archived_day is not None,
        "created_day": goal.created_day.isoformat(),
        "exp": rules.EXP_BY_DIFFICULTY[goal.difficulty],
    }
    if goal.kind == "weekly":
        view["week_count"] = week_count(db, goal.id, today)
    return view


def sorted_goals(goals: list[Goal]) -> list[Goal]:
    return sorted(goals, key=lambda g: (KIND_ORDER[g.kind], g.sort, g.id))


def today_goals(db: Session, today: date) -> list[dict]:
    goals = db.scalars(select(Goal).where(Goal.archived_day.is_(None))).all()
    done_today = set(db.scalars(select(CheckIn.goal_id).where(CheckIn.day == today)))
    shown = [g for g in goals if g.kind != "todo" or not g.done or g.id in done_today]
    return [goal_view(db, g, today) for g in sorted_goals(shown)]


def backfill_view(db: Session, player: Player, today: date) -> dict:
    """Yesterday's quests that can still be backfilled (补签). `missed` counts the dailies among them."""
    day = today - timedelta(days=1)
    goals = sorted_goals(backfill_candidates(db, player, today))
    return {
        "day": day.isoformat(),
        "missed": sum(1 for g in goals if g.kind in DAILY_KINDS),
        "goals": [
            {"id": g.id, "name": g.name, "kind": g.kind, "attribute": g.attribute, "difficulty": g.difficulty,
             "exp": rules.EXP_BY_DIFFICULTY[g.difficulty], "weekly_target": g.weekly_target,
             "week_count": week_count(db, g.id, day) if g.kind == "weekly" else None}
            for g in goals
        ],
    }


def event_view(ev: Event) -> dict:
    return {
        "id": ev.id,
        "day": ev.day.isoformat(),
        "time": iso_utc(ev.created_at),
        "kind": ev.kind,
        "text": ev.text,
        "data": ev.data,
    }


def recent_events(db: Session, limit: int = 30) -> list[dict]:
    rows = db.scalars(select(Event).order_by(Event.id.desc()).limit(limit)).all()
    return [event_view(e) for e in rows]


def pending_notices(db: Session) -> list[dict]:
    rows = db.scalars(select(Event).where(Event.notice.is_(True), Event.seen.is_(False)).order_by(Event.id)).all()
    return [event_view(e) for e in rows]


def calendar_month(db: Session, player: Player, year: int, month: int, today: date) -> dict:
    first = date(year, month, 1)
    last = date(year, month, pycal.monthrange(year, month)[1])
    goals = db.scalars(select(Goal)).all()
    kinds = {g.id: g.kind for g in goals}
    dailies = [g for g in goals if g.kind in DAILY_KINDS]

    by_day: dict[date, set[int]] = defaultdict(set)
    backfilled: dict[date, int] = defaultdict(int)
    rows = db.execute(select(CheckIn.goal_id, CheckIn.day, CheckIn.backfill).where(CheckIn.day >= first, CheckIn.day <= last))
    for goal_id, d, made_up in rows:
        by_day[d].add(goal_id)
        backfilled[d] += bool(made_up)
    recs = {r.day: r for r in db.scalars(select(DayRecord).where(DayRecord.day >= first, DayRecord.day <= last))}

    days = []
    d = first
    while d <= last:
        entry = {"day": d.isoformat(), "state": "none"}
        if player.created_day <= d <= today:
            done_ids = by_day.get(d, set())
            counted = {g.id for g in dailies if is_active_on(g, d)} | {i for i in done_ids if kinds.get(i) in DAILY_KINDS}
            rec = recs.get(d)
            entry.update(
                state="today" if d == today else "past",
                total=len(counted),
                done=len(counted & done_ids),
                extra=len([i for i in done_ids if kinds.get(i) not in DAILY_KINDS]),
                full_clear=bool(rec and rec.full_clear),
                hp_loss=rec.hp_loss if rec else 0,
                backfilled=backfilled.get(d, 0),
            )
        days.append(entry)
        d += timedelta(days=1)
    return {"year": year, "month": month, "first_weekday": first.weekday(), "days": days, "today": today.isoformat()}


def day_detail(db: Session, player: Player, d: date, today: date) -> dict:
    goals = {g.id: g for g in db.scalars(select(Goal)).all()}
    checkins = db.scalars(select(CheckIn).where(CheckIn.day == d).order_by(CheckIn.created_at)).all()
    done_ids = {c.goal_id for c in checkins}
    done = [
        {
            "goal_id": c.goal_id,
            "name": goals[c.goal_id].name,
            "kind": goals[c.goal_id].kind,
            "attribute": goals[c.goal_id].attribute,
            "note": c.note,
            "exp": c.exp,
            "time": iso_utc(c.created_at),
            "backfill": c.backfill,
        }
        for c in checkins
        if c.goal_id in goals
    ]
    missed = [
        {"goal_id": g.id, "name": g.name, "kind": g.kind, "attribute": g.attribute}
        for g in sorted_goals(list(goals.values()))
        if g.kind in DAILY_KINDS and is_active_on(g, d) and g.id not in done_ids
    ]
    rec = db.get(DayRecord, d)
    return {
        "day": d.isoformat(),
        "is_today": d == today,
        "can_backfill": d == today - timedelta(days=1) and d >= player.created_day,
        "before_start": d < player.created_day,
        "done": done,
        "missed": missed,
        "full_clear": bool(rec and rec.full_clear),
        "hp_loss": rec.hp_loss if rec else 0,
    }


def character_view(db: Session, player: Player, today: date) -> dict:
    goals = sorted_goals(db.scalars(select(Goal).where(Goal.kind != "todo")).all())
    weapon = active_weapon(db, player)
    skills = []
    for g in goals:
        tier = rules.skill_tier(g.proficiency)
        skills.append(
            {
                "id": g.id,
                "name": g.name,
                "attribute": g.attribute,
                "proficiency": g.proficiency,
                "tier": tier,
                "rank": rules.SKILL_RANKS[tier],
                "next_tier_at": rules.next_tier_at(g.proficiency),
                "moves": [content.move_for(weapon, t) for t in range(1, tier + 1)],
                "archived": g.archived_day is not None,
            }
        )
    titles = [
        {"key": t.key, "name": t.name, "desc": t.desc, "day": t.unlocked_day.isoformat()}
        for t in db.scalars(select(Title).order_by(Title.unlocked_day, Title.key)).all()
    ]
    total_checkins = db.scalar(select(func.count()).select_from(CheckIn))
    active_days = db.scalar(select(func.count(func.distinct(CheckIn.day))))
    full_days = db.scalar(select(func.count()).select_from(DayRecord).where(DayRecord.full_clear.is_(True)))
    return {
        "player": player_view(db, player, today),
        "skills": skills,
        "titles": titles,
        "stats": {
            "total_checkins": total_checkins,
            "active_days": active_days,
            "full_clear_days": full_days,
            "days_since_start": (today - player.created_day).days + 1,
            "best_clear_streak": max(player.best_clear_streak, player.clear_streak),
            "deaths": player.deaths,
            "max_damage": (player.stats or {}).get("max_damage", 0),
            "crits": (player.stats or {}).get("crits", 0),
        },
    }


def meta() -> dict:
    return {
        "weapons": [{"key": k, "name": v["name"], "role": v["role"], "moves": v["moves"]} for k, v in content.WEAPONS.items()],
        "attributes": [{"key": k, **v} for k, v in content.ATTRIBUTES.items()],
        "kinds": [{"key": k, "name": v} for k, v in content.KINDS.items()],
        "quest_templates": content.QUEST_TEMPLATES,
        "difficulties": [{"key": k, **v} for k, v in rules.DIFFICULTY_PRESETS.items()],
        "checkin_hp": rules.CHECKIN_HP,
        "grace_days": rules.GRACE_DAYS,
        "exp_by_difficulty": rules.EXP_BY_DIFFICULTY,
        "skill_tiers": rules.SKILL_TIERS,
        "coins_by_difficulty": rules.COINS_BY_DIFFICULTY,
        "rarities": items.RARITIES,
        "rarity_rates": dict(zip(items.RARITIES, items.RARITY_RATES)),
        "slots": items.SLOT_NAMES,
        "packs": {k: packs.pack_info(k) for k in packs.PACKS if k != "attr"},
        "pack_rules": {"basic_every": packs.BASIC_EVERY, "attr_every": packs.ATTR_EVERY, "pity": packs.PITY},
    }
