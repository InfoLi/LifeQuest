"""HTTP API. Endpoints are async on purpose: they run one at a time on the event loop,
so settlement and check-ins never race each other (single user, SQLite)."""

from dataclasses import dataclass
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import auth, views, views_loot
from .game import achievements, content, easter_eggs, engine, festivals, rules, sidequests, story
from .models import AchievementState, CheckIn, DayRecord, Event, Goal, Item, Pack, Player, Redemption, Reward, Title, iso_utc

router = APIRouter(prefix="/api")


# --------------------------------------------------------------------------- dependencies


async def get_db(request: Request):
    db = request.app.state.Session()
    try:
        yield db
    finally:
        db.close()


async def get_now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class Ctx:
    db: Session
    player: Player
    today: date
    now: datetime


async def game_ctx(
    db: Session = Depends(get_db), now: datetime = Depends(get_now), _auth: None = Depends(auth.require_auth)
) -> Ctx:
    player = db.get(Player, 1)
    if player is None:
        raise HTTPException(status_code=409, detail="请先创建角色")
    today = engine.game_day(player, now)
    engine.settle(db, player, today)
    db.commit()
    return Ctx(db, player, today, now)


def game_error(exc: engine.GameError) -> HTTPException:
    return HTTPException(status_code=400, detail=str(exc))


# --------------------------------------------------------------------------- auth


class LoginIn(BaseModel):
    password: str


@router.post("/login")
async def login(body: LoginIn, request: Request, response: Response):
    cfg = request.app.state.settings
    limiter: auth.LoginLimiter = request.app.state.login_limiter
    if limiter.blocked():
        raise HTTPException(status_code=429, detail="验证过于频繁，请 10 分钟后再试")
    if not auth.check_password(body.password, cfg.password):
        limiter.fail()
        raise HTTPException(status_code=401, detail="通行口令错误")
    token = auth.make_token(cfg.secret, cfg.password, cfg.session_days)
    response.set_cookie(
        auth.COOKIE,
        token,
        max_age=cfg.session_days * 86400,
        httponly=True,
        samesite="lax",
        secure=cfg.cookie_secure,
    )
    return {"ok": True}


@router.post("/logout")
async def logout(response: Response):
    response.delete_cookie(auth.COOKIE)
    return {"ok": True}


@router.get("/session")
async def session(request: Request, db: Session = Depends(get_db)):
    cfg = request.app.state.settings
    logged_in = auth.verify_token(cfg.secret, cfg.password, request.cookies.get(auth.COOKIE))
    return {"logged_in": logged_in, "has_player": logged_in and db.get(Player, 1) is not None}


@router.get("/meta")
async def meta(_auth: None = Depends(auth.require_auth)):
    return views.meta()


# --------------------------------------------------------------------------- player


class PlayerIn(BaseModel):
    name: str = Field(min_length=1, max_length=40)
    weapon: str


@router.post("/player")
async def create_player(
    body: PlayerIn,
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
    _auth: None = Depends(auth.require_auth),
):
    try:
        player = engine.create_player(db, body.name, body.weapon, engine.game_day(None, now))
    except engine.GameError as exc:
        raise game_error(exc)
    db.commit()
    return {"ok": True, "name": player.name}


def state_payload(ctx: Ctx) -> dict:
    return {
        "today": ctx.today.isoformat(),
        "player": views.player_view(ctx.db, ctx.player, ctx.today),
        "goals": views.today_goals(ctx.db, ctx.today),
        "events": views.recent_events(ctx.db, 20),
        "notices": views.pending_notices(ctx.db),
        "backfill": views.backfill_view(ctx.db, ctx.player, ctx.today),
    }


@router.get("/state")
async def state(ctx: Ctx = Depends(game_ctx)):
    return state_payload(ctx)


class AckIn(BaseModel):
    ids: list[int]


@router.post("/notices/ack")
async def ack_notices(body: AckIn, ctx: Ctx = Depends(game_ctx)):
    for ev in ctx.db.scalars(select(Event).where(Event.id.in_(body.ids))).all():
        ev.seen = True
    ctx.db.commit()
    return {"ok": True}


class SettingsIn(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=40)
    weapon: str | None = None
    difficulty: str | None = None
    day_start_hour: int | None = Field(default=None, ge=0, le=12)
    timezone: str | None = None
    title_key: str | None = None
    clear_title: bool = False


@router.patch("/player")
async def update_player(body: SettingsIn, ctx: Ctx = Depends(game_ctx)):
    p = ctx.player
    if body.name is not None:
        p.name = body.name.strip()[:40] or p.name
        easter_eggs.check_name_egg(ctx.db, p, ctx.today)
    if body.weapon is not None:
        if body.weapon not in content.WEAPONS:
            raise HTTPException(400, "未知的武器类型")
        p.weapon = body.weapon
    if body.difficulty is not None:
        if body.difficulty not in rules.DIFFICULTY_PRESETS:
            raise HTTPException(400, "未知的难度档位")
        p.difficulty = body.difficulty
    if body.day_start_hour is not None:
        p.day_start_hour = body.day_start_hour
    if body.timezone is not None:
        try:
            ZoneInfo(body.timezone)
        except (ZoneInfoNotFoundError, ValueError):
            raise HTTPException(400, "无效的时区")
        p.timezone = body.timezone
    if body.clear_title:
        p.title_key = None
    elif body.title_key is not None:
        if ctx.db.get(Title, body.title_key) is None:
            raise HTTPException(400, "尚未获得该称号")
        p.title_key = body.title_key
    ctx.db.commit()
    return views.player_view(ctx.db, p, engine.game_day(p))


@router.get("/character")
async def character(ctx: Ctx = Depends(game_ctx)):
    return views.character_view(ctx.db, ctx.player, ctx.today)


@router.get("/events")
async def events(limit: int = 50, ctx: Ctx = Depends(game_ctx)):
    return views.recent_events(ctx.db, min(max(limit, 1), 200))


# --------------------------------------------------------------------------- story chronicle


class ReadStoryIn(BaseModel):
    key: str | None = None


@router.get("/story")
async def get_story(ctx: Ctx = Depends(game_ctx)):
    return story.view(ctx.player)


@router.post("/story/read")
async def read_story(body: ReadStoryIn, ctx: Ctx = Depends(game_ctx)):
    story.mark_read(ctx.player, body.key)
    ctx.db.commit()
    return {"player": player_payload(ctx), **story.view(ctx.player)}


# --------------------------------------------------------------------------- side quests, festivals, easter eggs, EX cycle & export


@router.get("/sidequests")
async def list_sidequests(ctx: Ctx = Depends(game_ctx)):
    return sidequests.view(ctx.player)


@router.post("/sidequests/{key}/advance")
async def advance_sidequest(key: str, ctx: Ctx = Depends(game_ctx)):
    try:
        res, effects = sidequests.advance(ctx.db, ctx.player, key, ctx.today)
    except ValueError as exc:
        ctx.db.rollback()
        raise HTTPException(400, str(exc))
    achievements.evaluate(ctx.db, ctx.player, ctx.today, effects)
    ctx.db.commit()
    return {"result": res, "effects": effects, "player": player_payload(ctx), **sidequests.view(ctx.player)}


@router.get("/festivals")
async def list_festivals(ctx: Ctx = Depends(game_ctx)):
    return festivals.calendar_view(ctx.player, ctx.today)


@router.post("/festivals/{key}/claim")
async def claim_festival(key: str, ctx: Ctx = Depends(game_ctx)):
    try:
        effects = festivals.claim(ctx.db, ctx.player, key, ctx.today)
    except ValueError as exc:
        ctx.db.rollback()
        raise HTTPException(400, str(exc))
    achievements.evaluate(ctx.db, ctx.player, ctx.today, effects)
    ctx.db.commit()
    return {"effects": effects, "player": player_payload(ctx), **festivals.calendar_view(ctx.player, ctx.today)}


class EasterEggIn(BaseModel):
    speaker: str | None = None


@router.get("/easter-eggs")
async def list_easter_eggs(ctx: Ctx = Depends(game_ctx)):
    return easter_eggs.view(ctx.player)


@router.post("/easter-eggs/{key}")
async def trigger_easter_egg(key: str, body: EasterEggIn | None = None, ctx: Ctx = Depends(game_ctx)):
    try:
        res = easter_eggs.trigger_interactive(
            ctx.db, ctx.player, key, ctx.today, speaker=body.speaker if body else None
        )
    except ValueError as exc:
        ctx.db.rollback()
        raise HTTPException(400, str(exc))
    achievements.evaluate(ctx.db, ctx.player, ctx.today, res["effects"])
    ctx.db.commit()
    return {**res, "player": player_payload(ctx), "summary": easter_eggs.view(ctx.player)}


@router.post("/player/new-cycle")
async def start_new_cycle(ctx: Ctx = Depends(game_ctx)):
    try:
        effects = engine.start_new_cycle(ctx.db, ctx.player, ctx.today)
    except engine.GameError as exc:
        ctx.db.rollback()
        raise game_error(exc)
    ctx.db.commit()
    return {"effects": effects, **state_payload(ctx)}


@router.get("/export")
async def export_backup(ctx: Ctx = Depends(game_ctx)):
    """Download every record as human-readable JSON: check-ins with notes, daily results, the battle log,
    gear and rewards. It is a readable archive, not a restore file: restore from the daily database
    snapshots in /data/backups (see README)."""
    p = ctx.player
    goal_names = {g.id: g.name for g in ctx.db.scalars(select(Goal)).all()}
    return {
        "version": "1.0.3",
        "exported_at": ctx.now.isoformat(),
        "today": ctx.today.isoformat(),
        "player": {
            "name": p.name,
            "weapon": p.weapon,
            "title_key": p.title_key,
            "total_exp": p.total_exp,
            "hp": p.hp,
            "coins": p.coins,
            "floor": p.floor,
            "exploration": p.exploration,
            "boss_hp": p.boss_hp,
            "attributes": {"STR": p.attr_str, "AGI": p.attr_agi, "INT": p.attr_int, "VIT": p.attr_vit, "SPR": p.attr_spr},
            "deaths": p.deaths,
            "clear_streak": p.clear_streak,
            "best_clear_streak": p.best_clear_streak,
            "difficulty": p.difficulty,
            "timezone": p.timezone,
            "day_start_hour": p.day_start_hour,
            "created_day": p.created_day.isoformat(),
            "stats": {k: v for k, v in (p.stats or {}).items() if k != "undo_log"},
        },
        "goals": [
            {
                "id": g.id, "name": g.name, "kind": g.kind, "difficulty": g.difficulty, "attribute": g.attribute,
                "weekly_target": g.weekly_target, "proficiency": g.proficiency, "done": g.done,
                "description": g.description, "due_day": g.due_day.isoformat() if g.due_day else None,
                "created_day": g.created_day.isoformat(),
                "archived_day": g.archived_day.isoformat() if g.archived_day else None,
            }
            for g in ctx.db.scalars(select(Goal).order_by(Goal.id)).all()
        ],
        "checkins_count": len(ctx.db.scalars(select(CheckIn.id)).all()),
        "checkins": [
            {
                "day": c.day.isoformat(), "goal_id": c.goal_id, "goal": goal_names.get(c.goal_id, ""), "note": c.note,
                "exp": c.exp, "coins": c.coins, "hp": c.hp, "floor": c.floor_at, "exploration": c.exploration,
                "boss_damage": c.boss_damage, "crit": c.crit, "backfill": c.backfill,
                "created_at": iso_utc(c.created_at),
            }
            for c in ctx.db.scalars(select(CheckIn).order_by(CheckIn.day, CheckIn.id)).all()
        ],
        "days": [
            {
                "day": r.day.isoformat(), "full_clear": r.full_clear, "active": r.active, "missed": r.missed,
                "hp_loss": r.hp_loss, "bonus_exp": r.bonus_exp, "bonus_hp": r.bonus_hp, "bonus_coins": r.bonus_coins,
            }
            for r in ctx.db.scalars(select(DayRecord).order_by(DayRecord.day)).all()
        ],
        "events": [
            {"day": e.day.isoformat(), "kind": e.kind, "text": e.text,
             "created_at": iso_utc(e.created_at)}
            for e in ctx.db.scalars(select(Event).order_by(Event.id)).all()
        ],
        "packs": [
            {"kind": k.kind, "attribute": k.attribute, "source": k.source, "day": k.day.isoformat(), "floor": k.floor,
             "opened": k.opened}
            for k in ctx.db.scalars(select(Pack).order_by(Pack.id)).all()
        ],
        "titles": [
            {"key": t.key, "name": t.name, "desc": t.desc, "unlocked_day": t.unlocked_day.isoformat()}
            for t in ctx.db.scalars(select(Title).order_by(Title.unlocked_day)).all()
        ],
        "achievements": [
            {"key": a.key, "achieved_day": a.achieved_day.isoformat(), "claimed": a.claimed}
            for a in ctx.db.scalars(select(AchievementState).order_by(AchievementState.achieved_day)).all()
        ],
        "items": [views_loot.item_view(it) for it in ctx.db.scalars(select(Item).order_by(Item.id)).all()],
        "rewards": [views_loot.reward_view(r) for r in ctx.db.scalars(select(Reward).order_by(Reward.id)).all()],
        "redemptions": [
            {"name": r.name, "price": r.price, "day": r.day.isoformat()}
            for r in ctx.db.scalars(select(Redemption).order_by(Redemption.id)).all()
        ],
    }


# --------------------------------------------------------------------------- goals


class GoalIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    kind: str
    difficulty: int = Field(default=2, ge=1, le=3)
    attribute: str = "INT"
    weekly_target: int | None = Field(default=None, ge=1, le=7)
    due_day: date | None = None
    description: str = Field(default="", max_length=500)


class GoalPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=60)
    difficulty: int | None = Field(default=None, ge=1, le=3)
    attribute: str | None = None
    weekly_target: int | None = Field(default=None, ge=1, le=7)
    due_day: date | None = None
    clear_due_day: bool = False
    description: str | None = Field(default=None, max_length=500)
    sort: int | None = None


def get_goal(ctx: Ctx, goal_id: int) -> Goal:
    goal = ctx.db.get(Goal, goal_id)
    if goal is None:
        raise HTTPException(404, "委托不存在")
    return goal


@router.get("/goals")
async def list_goals(archived: bool = False, ctx: Ctx = Depends(game_ctx)):
    q = select(Goal)
    q = q.where(Goal.archived_day.is_not(None)) if archived else q.where(Goal.archived_day.is_(None))
    goals = views.sorted_goals(ctx.db.scalars(q).all())
    return [views.goal_view(ctx.db, g, ctx.today) for g in goals]


@router.post("/goals")
async def create_goal(body: GoalIn, ctx: Ctx = Depends(game_ctx)):
    if body.kind not in content.KINDS:
        raise HTTPException(400, "未知的委托类型")
    if body.attribute not in content.ATTRIBUTES:
        raise HTTPException(400, "未知的属性")
    goal = Goal(
        name=body.name.strip(),
        kind=body.kind,
        difficulty=body.difficulty,
        attribute=body.attribute,
        weekly_target=(body.weekly_target or 3) if body.kind == "weekly" else None,
        due_day=body.due_day if body.kind == "todo" else None,
        description=body.description.strip(),
        proficiency=0,
        done=False,
        sort=0,
        created_day=ctx.today,
    )
    ctx.db.add(goal)
    ctx.db.commit()
    return views.goal_view(ctx.db, goal, ctx.today)


@router.patch("/goals/{goal_id}")
async def update_goal(goal_id: int, body: GoalPatch, ctx: Ctx = Depends(game_ctx)):
    goal = get_goal(ctx, goal_id)
    if body.name is not None:
        goal.name = body.name.strip()
    if body.difficulty is not None:
        goal.difficulty = body.difficulty
    if body.attribute is not None:
        if body.attribute not in content.ATTRIBUTES:
            raise HTTPException(400, "未知的属性")
        goal.attribute = body.attribute
    if body.weekly_target is not None and goal.kind == "weekly":
        goal.weekly_target = body.weekly_target
    if body.clear_due_day:
        goal.due_day = None
    elif body.due_day is not None and goal.kind == "todo":
        goal.due_day = body.due_day
    if body.description is not None:
        goal.description = body.description.strip()
    if body.sort is not None:
        goal.sort = body.sort
    ctx.db.commit()
    return views.goal_view(ctx.db, goal, ctx.today)


@router.post("/goals/{goal_id}/archive")
async def archive_goal(goal_id: int, ctx: Ctx = Depends(game_ctx)):
    goal = get_goal(ctx, goal_id)
    goal.archived_day = ctx.today
    ctx.db.commit()
    return {"ok": True}


@router.post("/goals/{goal_id}/restore")
async def restore_goal(goal_id: int, ctx: Ctx = Depends(game_ctx)):
    goal = get_goal(ctx, goal_id)
    goal.archived_day = None
    ctx.db.commit()
    return {"ok": True}


@router.delete("/goals/{goal_id}")
async def delete_goal(goal_id: int, ctx: Ctx = Depends(game_ctx)):
    goal = get_goal(ctx, goal_id)
    if engine.checkin_for(ctx.db, goal.id, ctx.today) is not None:
        raise HTTPException(400, "今日已达成的委托请先撤回记录再删除")
    ctx.db.delete(goal)
    ctx.db.commit()
    return {"ok": True}


# --------------------------------------------------------------------------- check-ins


class CheckInBody(BaseModel):
    note: str = Field(default="", max_length=500)


@router.post("/goals/{goal_id}/checkin")
async def check_in(goal_id: int, body: CheckInBody, ctx: Ctx = Depends(game_ctx)):
    goal = get_goal(ctx, goal_id)
    try:
        effects = engine.check_in(ctx.db, ctx.player, goal, ctx.today, body.note, now=ctx.now)
    except engine.GameError as exc:
        ctx.db.rollback()
        raise game_error(exc)
    ctx.db.commit()
    return {"effects": effects, **state_payload(ctx)}


@router.post("/goals/{goal_id}/backfill")
async def backfill(goal_id: int, body: CheckInBody, ctx: Ctx = Depends(game_ctx)):
    """补签: check a quest in for yesterday and settle yesterday again."""
    goal = get_goal(ctx, goal_id)
    try:
        effects = engine.backfill_check_in(ctx.db, ctx.player, goal, ctx.today, body.note)
    except engine.GameError as exc:
        ctx.db.rollback()
        raise game_error(exc)
    ctx.db.commit()
    return {"effects": effects, **state_payload(ctx)}


@router.delete("/goals/{goal_id}/checkin")
async def undo_check_in(goal_id: int, ctx: Ctx = Depends(game_ctx)):
    goal = get_goal(ctx, goal_id)
    try:
        engine.undo_check_in(ctx.db, ctx.player, goal, ctx.today)
    except engine.GameError as exc:
        ctx.db.rollback()
        raise game_error(exc)
    ctx.db.commit()
    return state_payload(ctx)


@router.patch("/goals/{goal_id}/checkin")
async def update_note(goal_id: int, body: CheckInBody, ctx: Ctx = Depends(game_ctx)):
    ci = engine.checkin_for(ctx.db, goal_id, ctx.today)
    if ci is None:
        raise HTTPException(400, "今日尚未达成该委托")
    ci.note = body.note.strip()
    ctx.db.commit()
    return {"ok": True}


# --------------------------------------------------------------------------- calendar


@router.get("/calendar/{year}/{month}")
async def calendar(year: int, month: int, ctx: Ctx = Depends(game_ctx)):
    if not (1 <= month <= 12 and 2000 <= year <= 2100):
        raise HTTPException(400, "无效的月份")
    return views.calendar_month(ctx.db, ctx.player, year, month, ctx.today)


@router.get("/day/{day}")
async def day(day: date, ctx: Ctx = Depends(game_ctx)):
    return views.day_detail(ctx.db, ctx.player, day, ctx.today)


@router.get("/report/{kind}")
async def report(kind: str, offset: int = 0, ctx: Ctx = Depends(game_ctx)):
    if kind not in ("week", "month") or not 0 <= offset <= 120:
        raise HTTPException(400, "无效的战报周期")
    return views_loot.report(ctx.db, ctx.player, kind, offset, ctx.today)


# --------------------------------------------------------------------------- loot coffers & items


def player_payload(ctx: Ctx) -> dict:
    return views.player_view(ctx.db, ctx.player, ctx.today)


@router.get("/supply")
async def supply(ctx: Ctx = Depends(game_ctx)):
    return views_loot.supply(ctx.db, ctx.player)


@router.post("/packs/{pack_id}/open")
async def open_pack(pack_id: int, ctx: Ctx = Depends(game_ctx)):
    pack = ctx.db.get(Pack, pack_id)
    if pack is None:
        raise HTTPException(404, "秘匣不存在")
    try:
        made, effects = engine.open_pack(ctx.db, ctx.player, pack, ctx.today)
    except engine.GameError as exc:
        ctx.db.rollback()
        raise game_error(exc)
    ctx.db.commit()
    return {
        "pack": views_loot.pack_view(pack),
        "items": [views_loot.item_view(it) for it in made],
        "effects": effects,
        "player": player_payload(ctx),
    }


@router.get("/inventory")
async def inventory(ctx: Ctx = Depends(game_ctx)):
    return views_loot.inventory(ctx.db)


def get_item(ctx: Ctx, item_id: int) -> Item:
    it = ctx.db.get(Item, item_id)
    if it is None:
        raise HTTPException(404, "装备不存在")
    return it


class EquipIn(BaseModel):
    slot: str | None = None


@router.post("/items/{item_id}/equip")
async def equip(item_id: int, body: EquipIn, ctx: Ctx = Depends(game_ctx)):
    it = get_item(ctx, item_id)
    try:
        effects = engine.equip(ctx.db, ctx.player, it, body.slot, ctx.today)
    except engine.GameError as exc:
        ctx.db.rollback()
        raise game_error(exc)
    ctx.db.commit()
    return {"effects": effects, "player": player_payload(ctx), **views_loot.inventory(ctx.db)}


@router.post("/items/{item_id}/unequip")
async def unequip(item_id: int, ctx: Ctx = Depends(game_ctx)):
    engine.unequip(ctx.db, ctx.player, get_item(ctx, item_id))
    ctx.db.commit()
    return {"player": player_payload(ctx), **views_loot.inventory(ctx.db)}


class FavoriteIn(BaseModel):
    favorite: bool


@router.post("/items/{item_id}/favorite")
async def favorite(item_id: int, body: FavoriteIn, ctx: Ctx = Depends(game_ctx)):
    it = get_item(ctx, item_id)
    it.favorite = body.favorite
    ctx.db.commit()
    return views_loot.item_view(it)


class SalvageIn(BaseModel):
    ids: list[int] = Field(min_length=1, max_length=500)


@router.post("/items/salvage")
async def salvage(body: SalvageIn, ctx: Ctx = Depends(game_ctx)):
    found = ctx.db.scalars(select(Item).where(Item.id.in_(body.ids))).all()
    try:
        coins, effects = engine.salvage(ctx.db, ctx.player, found, ctx.today)
    except engine.GameError as exc:
        ctx.db.rollback()
        raise game_error(exc)
    ctx.db.commit()
    return {"coins": coins, "effects": effects, "player": player_payload(ctx), **views_loot.inventory(ctx.db)}


# --------------------------------------------------------------------------- commendations


@router.get("/achievements")
async def list_achievements(ctx: Ctx = Depends(game_ctx)):
    return {**achievements.view(ctx.db, ctx.player, ctx.today), "easter_eggs": easter_eggs.view(ctx.player)}


@router.post("/achievements/{key}/claim")
async def claim_achievement(key: str, ctx: Ctx = Depends(game_ctx)):
    try:
        effects = achievements.claim(ctx.db, ctx.player, key, ctx.today)
    except ValueError as exc:
        ctx.db.rollback()
        raise HTTPException(400, str(exc))
    ctx.db.commit()
    return {"effects": effects, "player": player_payload(ctx), **achievements.view(ctx.db, ctx.player, ctx.today)}


# --------------------------------------------------------------------------- trading post


class RewardIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    price: int = Field(ge=1, le=1_000_000)
    icon: str = Field(default="🎁", max_length=8)
    description: str = Field(default="", max_length=300)


class RewardPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=60)
    price: int | None = Field(default=None, ge=1, le=1_000_000)
    icon: str | None = Field(default=None, max_length=8)
    description: str | None = Field(default=None, max_length=300)


def get_reward(ctx: Ctx, reward_id: int) -> Reward:
    r = ctx.db.get(Reward, reward_id)
    if r is None or r.archived:
        raise HTTPException(404, "犒赏条目不存在")
    return r


@router.get("/shop")
async def shop(ctx: Ctx = Depends(game_ctx)):
    return views_loot.shop(ctx.db, ctx.player)


@router.post("/rewards")
async def create_reward(body: RewardIn, ctx: Ctx = Depends(game_ctx)):
    ctx.db.add(Reward(name=body.name.strip(), price=body.price, icon=body.icon or "🎁",
                      description=body.description.strip(), archived=False))
    ctx.db.commit()
    return views_loot.shop(ctx.db, ctx.player)


@router.patch("/rewards/{reward_id}")
async def update_reward(reward_id: int, body: RewardPatch, ctx: Ctx = Depends(game_ctx)):
    r = get_reward(ctx, reward_id)
    if body.name is not None:
        r.name = body.name.strip()
    if body.price is not None:
        r.price = body.price
    if body.icon is not None:
        r.icon = body.icon or "🎁"
    if body.description is not None:
        r.description = body.description.strip()
    ctx.db.commit()
    return views_loot.shop(ctx.db, ctx.player)


@router.delete("/rewards/{reward_id}")
async def delete_reward(reward_id: int, ctx: Ctx = Depends(game_ctx)):
    get_reward(ctx, reward_id).archived = True  # history keeps its name
    ctx.db.commit()
    return views_loot.shop(ctx.db, ctx.player)


@router.post("/rewards/{reward_id}/redeem")
async def redeem(reward_id: int, ctx: Ctx = Depends(game_ctx)):
    r = get_reward(ctx, reward_id)
    if ctx.player.coins < r.price:
        raise HTTPException(400, f"柯尔不足，尚差 {r.price - ctx.player.coins}")
    ctx.player.coins -= r.price
    ctx.db.add(Redemption(reward_id=r.id, name=r.name, icon=r.icon, price=r.price, day=ctx.today))
    engine.add_event(ctx.db, ctx.today, "redeem", f"在城镇商会兑换【{r.name}】，支出 {r.price} 柯尔")
    effects: list[dict] = []
    achievements.evaluate(ctx.db, ctx.player, ctx.today, effects)
    ctx.db.commit()
    return {"effects": effects, "player": player_payload(ctx), **views_loot.shop(ctx.db, ctx.player)}
