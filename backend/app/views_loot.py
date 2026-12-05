"""JSON for equipment, loot coffers, the trading post and the weekly / monthly report."""

from collections import Counter, defaultdict
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .game import content, items, packs, rules, story
from .game.engine import DAILY_KINDS, is_active_on, week_start
from .models import CheckIn, DayRecord, Event, Goal, Item, Pack, Player, Redemption, Reward

# --------------------------------------------------------------------------- items


def _stat(af: dict) -> dict:
    out = {"key": af["key"], "value": af["value"], **items.affix_text(af)}
    if "rarity" in af:
        out["rarity"] = af["rarity"]
    if "attr" in af:
        out["attr"] = af["attr"]
    return out


def item_view(it: Item) -> dict:
    return {
        "id": it.id,
        "serial": f"{it.id:06d}",
        "slot": it.slot,
        "slot_name": items.SLOT_NAMES[it.slot],
        "base": it.base,
        "base_name": content.WEAPONS[it.base]["name"] if it.base in content.WEAPONS else None,
        "rarity": it.rarity,
        "name": it.name,
        "score": it.score,
        "seed": it.seed,
        "main": _stat(it.main),
        "affixes": [_stat(a) for a in it.affixes],
        "origin": it.origin,
        "equipped": it.equipped,
        "favorite": it.favorite,
        "salvage": items.SALVAGE_COINS[it.rarity],
    }


def inventory(db: Session) -> dict:
    all_items = db.scalars(select(Item).order_by(Item.id.desc())).all()
    equipped = {it.equipped: item_view(it) for it in all_items if it.equipped}
    bonus = items.bonuses([it for it in all_items if it.equipped])
    return {
        "items": [item_view(it) for it in all_items],
        "equipped": {s: equipped.get(s) for s in ["weapon", "armor", "acc1", "acc2"]},
        "bonuses": items.bonus_lines(bonus),
        "counts": dict(Counter(it.rarity for it in all_items)),
    }


# --------------------------------------------------------------------------- packs


def pack_view(p: Pack) -> dict:
    return {**packs.pack_info(p.kind, p.attribute), "id": p.id, "attribute": p.attribute, "source": p.source,
            "day": p.day.isoformat(), "floor": p.floor}


def supply(db: Session, player: Player) -> dict:
    sealed = db.scalars(select(Pack).where(Pack.opened.is_(False)).order_by(Pack.id)).all()
    opened = db.scalar(select(func.count()).select_from(Pack).where(Pack.opened.is_(True)))
    attr_progress = player.attr_progress or {}
    return {
        "packs": [pack_view(p) for p in sealed],
        "opened": opened,
        "progress": {
            "basic": {"value": player.pack_progress, "every": packs.BASIC_EVERY},
            "attr": [
                {"attr": a, "name": items.ATTR_NAMES[a], "value": attr_progress.get(a, 0), "every": packs.ATTR_EVERY,
                 "colors": packs.ATTR_COLORS[a]}
                for a in items.ATTR_NAMES
            ],
            "pity": {"value": player.pity, "every": packs.PITY},
        },
        "sources": [
            {"name": spec["name"].format(attr="属性"), "how": how, "size": spec["size"], "guarantee": spec["guarantee"]}
            for kind, how in [
                ("basic", f"每达成 {packs.BASIC_EVERY} 次委托"),
                ("fullclear", "单日肃清全部日常委托"),
                ("attr", f"同属性委托累计达成 {packs.ATTR_EVERY} 次"),
                ("boss", "击破楼层守关领主"),
                ("gold", "重大攻略功勋褒奖"),
            ]
            for spec in [packs.PACKS[kind]]
        ],
        "rates": dict(zip(items.RARITIES, items.RARITY_RATES)),
    }


# --------------------------------------------------------------------------- shop


def reward_view(r: Reward) -> dict:
    return {"id": r.id, "name": r.name, "price": r.price, "icon": r.icon, "description": r.description}


def shop(db: Session, player: Player) -> dict:
    rewards = db.scalars(select(Reward).where(Reward.archived.is_(False)).order_by(Reward.price, Reward.id)).all()
    history = db.scalars(select(Redemption).order_by(Redemption.id.desc()).limit(30)).all()
    counts = dict(db.execute(select(Redemption.reward_id, func.count()).group_by(Redemption.reward_id)).all())
    return {
        "coins": player.coins,
        "rewards": [{**reward_view(r), "times": counts.get(r.id, 0)} for r in rewards],
        "history": [
            {"id": h.id, "name": h.name, "icon": h.icon, "price": h.price, "day": h.day.isoformat()} for h in history
        ],
        "earn": {
            "per_checkin": rules.COINS_BY_DIFFICULTY,
            "full_clear": rules.FULL_CLEAR_COINS,
            "boss_per_floor": rules.BOSS_COINS_PER_FLOOR,
            "salvage": items.SALVAGE_COINS,
        },
    }


# --------------------------------------------------------------------------- report


def _period(kind: str, offset: int, today: date) -> tuple[date, date]:
    if kind == "week":
        start = week_start(today) - timedelta(weeks=offset)
        return start, start + timedelta(days=6)
    y, m = today.year, today.month - offset
    while m <= 0:
        y, m = y - 1, m + 12
    start = date(y, m, 1)
    nxt = date(y + (m == 12), m % 12 + 1, 1)
    return start, nxt - timedelta(days=1)


def _summary(db: Session, player: Player, goals: list[Goal], start: date, end: date, today: date) -> dict:
    last = min(end, today)
    first = max(start, player.created_day)
    checkins = db.scalars(select(CheckIn).where(CheckIn.day >= start, CheckIn.day <= last)).all() if first <= last else []
    recs = {r.day: r for r in db.scalars(select(DayRecord).where(DayRecord.day >= start, DayRecord.day <= last))}
    by_day: dict[date, set[int]] = defaultdict(set)
    for c in checkins:
        by_day[c.day].add(c.goal_id)
    kinds = {g.id: g.kind for g in goals}

    series, total, done = [], 0, 0
    d = start
    while d <= end:
        if first <= d <= last:
            ids = by_day.get(d, set())
            counted = {g.id for g in goals if g.kind in DAILY_KINDS and is_active_on(g, d)}
            counted |= {i for i in ids if kinds.get(i) in DAILY_KINDS}
            n_done = len(counted & ids)
            total += len(counted)
            done += n_done
            rec = recs.get(d)
            series.append({"day": d.isoformat(), "total": len(counted), "done": n_done,
                           "full_clear": bool(rec and rec.full_clear), "checkins": len(ids)})
        else:
            series.append({"day": d.isoformat(), "total": None, "done": None, "full_clear": False, "checkins": 0})
        d += timedelta(days=1)

    days = max(0, (last - first).days + 1)
    return {
        "days": days,
        "rate": round(done / total, 3) if total else None,
        "daily_done": done,
        "daily_total": total,
        "checkins": len(checkins),
        "full_clear_days": sum(1 for r in recs.values() if r.full_clear),
        "exp": sum(c.exp for c in checkins) + sum(r.bonus_exp for r in recs.values()),
        "coins": sum(c.coins for c in checkins) + sum(r.bonus_coins for r in recs.values()),
        "hp_loss": sum(r.hp_loss for r in recs.values()),
        "series": series,
        "by_goal": Counter(c.goal_id for c in checkins),
        "by_attr": Counter(),
        "_first": first,
        "_last": last,
    }


def report(db: Session, player: Player, kind: str, offset: int, today: date) -> dict:
    start, end = _period(kind, offset, today)
    goals = db.scalars(select(Goal)).all()
    cur = _summary(db, player, goals, start, end, today)
    p_start, p_end = _period(kind, offset + 1, today)
    prev = _summary(db, player, goals, p_start, p_end, today)

    goal_rows = []
    for g in sorted(goals, key=lambda g: (g.kind not in DAILY_KINDS, g.id)):
        n = cur["by_goal"].get(g.id, 0)
        if g.kind == "todo":
            if n:
                goal_rows.append({"id": g.id, "name": g.name, "kind": g.kind, "attribute": g.attribute, "done": n,
                                  "possible": None, "rate": None})
            continue
        active_days = sum(1 for i in range(cur["days"]) if is_active_on(g, cur["_first"] + timedelta(days=i)))
        if active_days == 0 and n == 0:
            continue
        if g.kind == "weekly":
            weeks = max(1, round(active_days / 7))
            possible = (g.weekly_target or 1) * weeks
        else:
            possible = active_days
        goal_rows.append({"id": g.id, "name": g.name, "kind": g.kind, "attribute": g.attribute, "done": n,
                          "possible": possible, "rate": round(min(1, n / possible), 3) if possible else None})
        cur["by_attr"][g.attribute] += n
    for row in goal_rows:
        if row["kind"] == "todo":
            cur["by_attr"][row["attribute"]] += row["done"]

    events = db.scalars(
        select(Event).where(
            Event.day >= start,
            Event.day <= end,
            Event.kind.in_(["levelup", "boss", "skill", "title", "loot", "death", "revive", "achievement", "story", "festival", "easter_egg"]),
        ).order_by(Event.id)
    ).all()
    highlights = [{"kind": e.kind, "text": e.text, "day": e.day.isoformat()} for e in events
                  if not (e.kind == "boss" and "现身" in e.text)][-12:]

    rated = [r for r in goal_rows if r["rate"] is not None and r["possible"]]
    best = max(rated, key=lambda r: (r["rate"], r["done"]), default=None)
    worst = min(rated, key=lambda r: (r["rate"], -r["possible"]), default=None)
    today_rec = db.get(DayRecord, today)
    streak = player.clear_streak + (1 if today_rec and today_rec.full_clear else 0)
    boss_info = content.boss_for(player.floor)
    boss_hp_pct = round(player.boss_hp / rules.boss_max_hp(player.floor) * 100) if player.boss_hp is not None else None
    brief = story.argo_briefing(
        kind,
        cur["rate"],
        best,
        worst,
        cur["full_clear_days"],
        cur["days"],
        streak=streak,
        floor=player.floor,
        boss_name=boss_info["name"],
        boss_hp_pct=boss_hp_pct,
    )

    loot = [it for it in db.scalars(select(Item)) if start.isoformat() <= (it.origin or {}).get("day", "") <= end.isoformat()]
    redemptions = db.scalars(select(Redemption).where(Redemption.day >= start, Redemption.day <= end)).all()

    def public(s: dict) -> dict:
        return {k: v for k, v in s.items() if not k.startswith("_") and k not in ("by_goal", "by_attr")}

    return {
        "kind": kind,
        "offset": offset,
        "start": start.isoformat(),
        "end": end.isoformat(),
        "in_progress": end >= today,
        "has_prev": p_end >= player.created_day,
        "has_data": cur["days"] > 0,
        "summary": public(cur),
        "prev": public(prev) if prev["days"] else None,
        "goals": goal_rows,
        "attributes": dict(cur["by_attr"]),
        "highlights": highlights,
        "notes": brief["notes"],
        "briefing": brief,
        "loot": {"count": len(loot), "best": sorted(
            ({"name": it.name, "rarity": it.rarity, "score": it.score, "base": it.base, "seed": it.seed} for it in loot),
            key=lambda x: (-items.rarity_index(x["rarity"]), -x["score"]))[:3]},
        "redeemed": [{"name": r.name, "icon": r.icon, "price": r.price} for r in redemptions],
    }
