"""Commendations (攻略功勋): progress is computed from game state; rewards are claimed by hand."""

import json
from datetime import date
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import AchievementState, CheckIn, DayRecord, Goal, Item, Pack, Player, Redemption
from . import packs, rules
from .common import add_event, unlock_title

DATA_DIR = Path(__file__).parent / "data"
ACH_FLAVOR: dict[str, str] = json.loads((DATA_DIR / "achievements_copy.json").read_text(encoding="utf-8"))["flavor"]

CATEGORIES = {"persist": "坚守", "growth": "修行", "conquest": "攻略", "collection": "秘宝", "hidden": "秘传"}


def A(key, cat, name, desc, metric, target, coins=0, packs=(), title=None, hidden=False):
    return {
        "key": key, "cat": cat, "name": name, "desc": desc, "metric": metric, "target": target,
        "reward": {"coins": coins, "packs": list(packs), "title": title}, "hidden": hidden,
    }


ACHIEVEMENTS = [
    # 坚守
    A("checkin_1", "persist", "初出起始镇", "完成第 1 次委托", "checkins", 1, 50, ["basic"], "起始镇剑士"),
    A("checkin_10", "persist", "迷宫探路人", "累计达成 10 次委托", "checkins", 10, 50, ["basic"]),
    A("checkin_50", "persist", "前线常客", "累计达成 50 次委托", "checkins", 50, 100, ["fullclear"]),
    A("checkin_100", "persist", "百战剑士", "累计达成 100 次委托", "checkins", 100, 200, ["boss"], "百战剑士"),
    A("checkin_300", "persist", "三百昼夜", "累计达成 300 次委托", "checkins", 300, 300, ["gold"]),
    A("checkin_1000", "persist", "千刃不折", "累计达成 1000 次委托", "checkins", 1000, 1000, ["gold", "gold"], "千刃不折"),
    A("full_1", "persist", "首日全清", "首次在单日内肃清全部日常委托", "full_clear_days", 1, 50, ["fullclear"], "肃清者"),
    A("full_10", "persist", "十度肃清", "累计全清 10 天", "full_clear_days", 10, 100, ["fullclear"]),
    A("full_30", "persist", "满月战果", "累计全清 30 天", "full_clear_days", 30, 200, ["boss"]),
    A("full_100", "persist", "百日无遗", "累计全清 100 天", "full_clear_days", 100, 500, ["gold"], "百日无遗"),
    A("streak_3", "persist", "三日连捷", "连续全清 3 天", "streak", 3, 50, ["basic"]),
    A("streak_7", "persist", "七日剑心", "连续全清 7 天", "streak", 7, 100, ["fullclear"], "七日剑心"),
    A("streak_14", "persist", "双周前线", "连续全清 14 天", "streak", 14, 200, ["boss"]),
    A("streak_30", "persist", "孤高黑衣", "连续全清 30 天", "streak", 30, 400, ["gold"], "黑衣剑士"),
    A("streak_100", "persist", "苍穹铁壁", "连续全清 100 天", "streak", 100, 1000, ["gold", "gold"], "苍穹剑圣"),
    A("week_1", "persist", "无瑕之周", "整周七日皆达成全清", "perfect_weeks", 1, 150, ["fullclear"]),
    A("week_4", "persist", "铁律骑士", "累计达成 4 个无瑕之周", "perfect_weeks", 4, 400, ["gold"], "铁律骑士"),
    # 修行
    A("level_5", "growth", "初露锋芒", "等级达到 Lv.5", "level", 5, 100, ["fullclear"], "新锐剑士"),
    A("level_10", "growth", "封测先行者", "等级达到 Lv.10", "level", 10, 200, ["gold"], "封测者"),
    A("level_20", "growth", "攻略组先锋", "等级达到 Lv.20", "level", 20, 400, ["gold"], "攻略组先锋"),
    A("level_30", "growth", "血盟精锐", "等级达到 Lv.30", "level", 30, 600, ["gold"], "血盟骑士"),
    A("level_50", "growth", "双剑觉醒", "等级达到 Lv.50", "level", 50, 1000, ["gold", "gold"], "二刀流"),
    A("prof_100", "growth", "初窥剑理", "任意技能熟练度达到 100", "max_prof", 100, 50, ["basic"]),
    A("prof_500", "growth", "人剑合一", "任意技能熟练度达到 500", "max_prof", 500, 200, ["boss"]),
    A("prof_1000", "growth", "剑技极意", "任意技能熟练度达到 1000", "max_prof", 1000, 500, ["gold"], "剑技宗师"),
    A("skills_3", "growth", "全能武者", "3 项技能熟练度达到 300", "skills_300", 3, 200, ["fullclear"], "全能武者"),
    A("attr_100", "growth", "千锤百炼", "任意单项属性达到 100", "max_attr", 100, 150, ["fullclear"]),
    # 攻略
    A("floor_1", "conquest", "一层突破", "击破第 1 层领主「伊尔方」", "floors", 1, 100, ["fullclear"]),
    A("floor_3", "conquest", "密林踏破", "击破第 3 层领主「涅里乌斯」", "floors", 3, 200, ["gold"]),
    A("floor_5", "conquest", "遗迹征服者", "击破第 5 层领主「弗斯古斯」", "floors", 5, 300, ["gold"], "前线攻略者"),
    A("floor_10", "conquest", "十层踏破", "击破第 10 层领主「迦具土」", "floors", 10, 600, ["gold", "gold"], "十层踏破"),
    A("floor_22", "conquest", "湖畔微风", "突破第 22 层森林与湖畔区域", "floors", 22, 600, ["gold"], "湖畔旅人"),
    A("floor_35", "conquest", "迷林破雾", "击破第 35 层迷路森林领主", "floors", 35, 700, ["gold"]),
    A("floor_50", "conquest", "半程圣城", "踏破艾恩葛朗特第 50 层钢铁圣城", "floors", 50, 1000, ["gold", "gold"], "半程征服者"),
    A("floor_74", "conquest", "苍蓝烈焰", "击破第 74 层领主「青眼恶魔」", "floors", 74, 1200, ["gold", "gold"], "恶魔讨伐者"),
    A("floor_75", "conquest", "超越系统之剑", "击破第 75 层领主「骸骨猎杀者」", "floors", 75, 1500, ["gold", "gold"], "超越系统者"),
    A("floor_100", "conquest", "红玉宫终焉", "攻略第 100 层红玉宫，解放艾恩葛朗特", "floors", 100, 3000, ["gold", "gold", "gold"], "艾恩葛朗特解放者"),
    A("crit_10", "conquest", "刹那闪光", "累计触发 10 次会心一击", "crits", 10, 50, ["basic"]),
    A("crit_50", "conquest", "疾光剑影", "累计触发 50 次会心一击", "crits", 50, 150, ["boss"], "闪光"),
    A("dmg_1000", "conquest", "一剑千钧", "单次领主伤害达到 1000", "max_damage", 1000, 150, ["fullclear"], "破军之刃"),
    # 秘宝
    A("pack_1", "collection", "初次解封", "解封第 1 个战利品秘匣", "packs_opened", 1, 30),
    A("pack_10", "collection", "迷宫寻宝人", "累计解封 10 个秘匣", "packs_opened", 10, 100, ["basic"]),
    A("pack_50", "collection", "秘匣鉴定师", "累计解封 50 个秘匣", "packs_opened", 50, 200, ["boss"]),
    A("pack_100", "collection", "百匣开启", "累计解封 100 个秘匣", "packs_opened", 100, 400, ["gold"], "秘宝猎人"),
    A("items_50", "collection", "武装陈列", "累计获得 50 件装备", "items", 50, 150, ["fullclear"]),
    A("items_200", "collection", "万剑归宗", "累计获得 200 件装备", "items", 200, 400, ["gold"], "名器藏家"),
    A("ssr_1", "collection", "传说铭刃", "首次获得 SSR 及以上装备", "ssr", 1, 100, [], "传说剑士"),
    A("ssr_5", "collection", "星辉眷顾", "累计获得 5 件 SSR 及以上装备", "ssr", 5, 300, ["gold"]),
    A("ur_1", "collection", "神代遗物", "获得一件 UR 神话装备", "ur", 1, 500, [], "神话持有者"),
    A("equip_4", "collection", "整装待发", "4 个装备栏全部佩满", "equipped", 4, 50, ["basic"]),
    A("redeem_1", "collection", "酒馆小酌", "在城镇商会首次兑换犒赏", "redeemed", 1, 50),
    A("redeem_10", "collection", "艾基尔的贵客", "在城镇商会累计兑换 10 次犒赏", "redeemed", 10, 200, ["fullclear"]),
    A("side_1", "collection", "异闻初探", "完成第 1 条艾恩葛朗特异闻支线", "sidequests_done", 1, 120, ["fullclear"]),
    A("side_5", "collection", "前线百晓生", "累计完成 5 条艾恩葛朗特异闻支线", "sidequests_done", 5, 400, ["boss"], "异闻行者"),
    A("side_10", "collection", "浮游城史官", "完成全部 10 条艾恩葛朗特异闻支线", "sidequests_done", 10, 1000, ["gold", "gold"], "浮游城史官"),
    A("fest_1", "collection", "盛典赴约", "参与 1 次艾恩葛朗特节日或纪念日活动", "festivals_done", 1, 100, ["fullclear"]),
    A("fest_4", "collection", "四季同行", "累计参与 4 次节日或纪念日活动", "festivals_done", 4, 400, ["gold"], "四季剑士"),
    # 秘传
    A("revive_1", "hidden", "绝境生还", "重伤撤退后完成复归试炼重返前线", "revives", 1, 200, ["boss"], "不屈剑士", True),
    A("early_10", "hidden", "黎明斥候", "10 次在清晨 6 点前完成委托", "early", 10, 150, ["fullclear"], "破晓先锋", True),
    A("salvage_50", "hidden", "莉兹贝特的常客", "累计拆解 50 件装备", "salvaged", 50, 200, ["fullclear"], "锻冶挚友", True),
    A("late_night_10", "hidden", "黑衣独行夜", "10 次在深夜 00:00–04:00 达成委托", "late_night", 10, 150, ["fullclear"], "独行剑士", True),
    A("streak_16", "hidden", "十六夜连斩", "连续全清达到 16 天", "streak", 16, 260, ["boss"], "十六连击", True),
    A("egg_1", "hidden", "封测者的记忆", "发现第 1 个艾恩葛朗特隐藏彩蛋", "easter_eggs", 1, 100, ["basic"], None, True),
    A("egg_5", "hidden", "封弊者的直觉", "累计发现 5 个艾恩葛朗特隐藏彩蛋", "easter_eggs", 5, 350, ["gold"], "封弊者", True),
    A("dual_blades", "hidden", "隐藏的独特技能", "觉醒艾恩葛朗特唯一技能「二刀流」", "dual_blades", 1, 500, ["gold"], "星爆剑士", True),
    A("starburst_1", "hidden", "星爆气流斩", "在领主战中发动独特剑技「星爆气流斩」", "starburst", 1, 300, ["boss"], None, True),
    A("ex_cycle", "hidden", "再度启程", "攻略百层后开启新艾恩葛朗特二周目", "ex_cycles", 1, 800, ["gold", "gold"], "轮回攻略者", True),
]
BY_KEY = {a["key"]: a for a in ACHIEVEMENTS}


def metrics(db: Session, player: Player, today: date) -> dict:
    st = player.stats or {}
    today_full = db.scalar(select(DayRecord.full_clear).where(DayRecord.day == today)) or False
    goals = db.scalars(select(Goal.proficiency).where(Goal.kind != "todo")).all()
    sq_map = st.get("side_quests") or {}
    fest_map = st.get("festivals") or {}
    return {
        "checkins": db.scalar(select(func.count()).select_from(CheckIn)),
        "full_clear_days": db.scalar(select(func.count()).select_from(DayRecord).where(DayRecord.full_clear.is_(True))),
        "streak": max(player.best_clear_streak, player.clear_streak + (1 if today_full else 0)),
        "perfect_weeks": st.get("perfect_weeks", 0),
        "level": rules.level_info(player.total_exp)[0],
        "max_prof": max(goals, default=0),
        "skills_300": sum(1 for p in goals if p >= 300),
        "max_attr": max(player.attr_str, player.attr_agi, player.attr_int, player.attr_vit, player.attr_spr),
        "floors": max(player.floor - 1, st.get("max_floor_cleared", 0), 100 if st.get("aincrad_cleared") else 0),
        "crits": st.get("crits", 0),
        "max_damage": st.get("max_damage", 0),
        "packs_opened": db.scalar(select(func.count()).select_from(Pack).where(Pack.opened.is_(True))),
        "items": st.get("items_obtained", 0),
        "ssr": st.get("ssr", 0),
        "ur": st.get("ur", 0),
        "equipped": db.scalar(select(func.count()).select_from(Item).where(Item.equipped.is_not(None))),
        "redeemed": db.scalar(select(func.count()).select_from(Redemption)),
        "revives": st.get("revives", 0),
        "early": st.get("early", 0),
        "salvaged": st.get("salvaged", 0),
        "late_night": st.get("late_night", 0),
        "sidequests_done": sum(1 for v in sq_map.values() if isinstance(v, dict) and v.get("completed_day")),
        "festivals_done": sum(1 for v in fest_map.values() if isinstance(v, dict) and v.get("claimed_day")),
        "easter_eggs": len(st.get("easter_eggs") or []),
        "dual_blades": 1 if st.get("dual_blades") else 0,
        "starburst": st.get("starburst_count", 0),
        "ex_cycles": max(0, int(st.get("cycle", 1)) - 1),
    }


def evaluate(db: Session, player: Player, today: date, effects: list | None = None) -> int:
    """Mark newly reached commendations. Returns how many were reached."""
    db.flush()
    done = set(db.scalars(select(AchievementState.key)))
    pending = [a for a in ACHIEVEMENTS if a["key"] not in done]
    if not pending:
        return 0
    m = metrics(db, player, today)
    reached = 0
    for a in pending:
        if m[a["metric"]] >= a["target"]:
            flavor = ACH_FLAVOR.get(a["key"], "")
            db.add(AchievementState(key=a["key"], achieved_day=today, claimed=False))
            log_text = f"达成功勋【{a['name']}】——{flavor}" if flavor else f"达成功勋【{a['name']}】：{a['desc']}"
            add_event(db, today, "achievement", log_text, {"key": a["key"]})
            if effects is not None:
                effects.append({"type": "achievement", "name": a["name"], "desc": a["desc"], "flavor": flavor})
            reached += 1
    return reached


def achieved_count(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(AchievementState))


def claimable_count(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(AchievementState).where(AchievementState.claimed.is_(False)))


def claim(db: Session, player: Player, key: str, today: date) -> list[dict]:
    state = db.get(AchievementState, key)
    if state is None or key not in BY_KEY:
        raise ValueError("尚未达成该项功勋")
    if state.claimed:
        raise ValueError("该项功勋褒奖已领取")
    a = BY_KEY[key]
    effects: list[dict] = []
    r = a["reward"]
    if r["coins"]:
        player.coins += r["coins"]
        effects.append({"type": "coins", "amount": r["coins"]})
    for kind in r["packs"]:
        p = packs.grant(db, kind, today, player.floor, f"功勋【{a['name']}】")
        info = packs.pack_info(kind)
        effects.append({"type": "pack", "id": p.id, "kind": kind, "name": info["name"], "colors": info["colors"],
                        "icon": info["icon"], "size": info["size"]})
    if r["title"]:
        unlock_title(db, f"ach_{key}", r["title"], a["desc"], today, effects)
    state.claimed = True
    return effects


def view(db: Session, player: Player, today: date) -> dict:
    states = {s.key: s for s in db.scalars(select(AchievementState))}
    m = metrics(db, player, today)
    out = []
    for a in ACHIEVEMENTS:
        s = states.get(a["key"])
        secret = a["hidden"] and s is None
        out.append(
            {
                "key": a["key"],
                "cat": a["cat"],
                "name": "？？？" if secret else a["name"],
                "desc": "未公开的秘传功勋" if secret else a["desc"],
                "flavor": None if secret else ACH_FLAVOR.get(a["key"], ""),
                "progress": min(m[a["metric"]], a["target"]),
                "target": a["target"],
                "achieved": s is not None,
                "claimed": bool(s and s.claimed),
                "day": s.achieved_day.isoformat() if s else None,
                "reward": {
                    "coins": a["reward"]["coins"],
                    "packs": [packs.pack_info(k)["name"] for k in a["reward"]["packs"]],
                    "title": None if secret else a["reward"]["title"],
                },
                "hidden": a["hidden"],
            }
        )
    return {"categories": CATEGORIES, "achievements": out}
