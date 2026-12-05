"""Real-world holiday & SAO anniversary mini-events (艾恩葛朗特历法与节日活动).

Uses a built-in 2025–2032 Chinese lunar date table so there are zero external
dependencies. Active festival buffs apply gently during check-in, and each
festival offers a cozy mini-story and commemorative reward.
"""

from datetime import date, timedelta

from sqlalchemy.orm import Session

from ..models import Player
from . import assets, easter_eggs, items, packs
from .common import add_event, unlock_title

# Exact Gregorian dates for major Chinese lunar holidays (2025–2040), checked against the
# lunardate library (HKO tables). Extend this table before 2041, or lunar festivals stop appearing.
# (Spring Festival 初一, Dragon Boat 端午, Qixi 七夕, Mid-Autumn 中秋)
LUNAR_DATES: dict[int, dict[str, tuple[int, int]]] = {
    2025: {"spring": (1, 29), "dragon_boat": (5, 31), "qixi": (8, 29), "mid_autumn": (10, 6)},
    2026: {"spring": (2, 17), "dragon_boat": (6, 19), "qixi": (8, 19), "mid_autumn": (9, 25)},
    2027: {"spring": (2, 6), "dragon_boat": (6, 9), "qixi": (8, 8), "mid_autumn": (9, 15)},
    2028: {"spring": (1, 26), "dragon_boat": (5, 28), "qixi": (8, 26), "mid_autumn": (10, 3)},
    2029: {"spring": (2, 13), "dragon_boat": (6, 16), "qixi": (8, 16), "mid_autumn": (9, 22)},
    2030: {"spring": (2, 3), "dragon_boat": (6, 5), "qixi": (8, 5), "mid_autumn": (9, 12)},
    2031: {"spring": (1, 23), "dragon_boat": (6, 24), "qixi": (8, 24), "mid_autumn": (10, 1)},
    2032: {"spring": (2, 11), "dragon_boat": (6, 12), "qixi": (8, 12), "mid_autumn": (9, 19)},
    2033: {"spring": (1, 31), "dragon_boat": (6, 1), "qixi": (8, 1), "mid_autumn": (9, 8)},
    2034: {"spring": (2, 19), "dragon_boat": (6, 20), "qixi": (8, 20), "mid_autumn": (9, 27)},
    2035: {"spring": (2, 8), "dragon_boat": (6, 10), "qixi": (8, 10), "mid_autumn": (9, 16)},
    2036: {"spring": (1, 28), "dragon_boat": (5, 30), "qixi": (8, 28), "mid_autumn": (10, 4)},
    2037: {"spring": (2, 15), "dragon_boat": (6, 18), "qixi": (8, 17), "mid_autumn": (9, 24)},
    2038: {"spring": (2, 4), "dragon_boat": (6, 7), "qixi": (8, 7), "mid_autumn": (9, 13)},
    2039: {"spring": (1, 24), "dragon_boat": (5, 27), "qixi": (8, 26), "mid_autumn": (10, 2)},
    2040: {"spring": (2, 12), "dragon_boat": (6, 14), "qixi": (8, 14), "mid_autumn": (9, 20)},
}


def _lunar_span(year: int, key: str, before: int = 0, after: int = 0) -> tuple[date, date] | None:
    entry = LUNAR_DATES.get(year)
    if not entry or key not in entry:
        return None
    m, d = entry[key]
    center = date(year, m, d)
    return center - timedelta(days=before), center + timedelta(days=after)


def year_festivals(year: int) -> list[dict]:
    """Build all real-world holiday & SAO calendar events for `year`."""
    specs: list[dict] = [
        {
            "key": "new_year",
            "name": "起始之城镇 · 新年钟声",
            "tag": "元旦",
            "start": date(year, 1, 1),
            "end": date(year, 1, 3),
            "speaker": "asuna",
            "speaker_name": "亚丝娜",
            "quote": "新年快乐！起始之城镇的钟声已经敲响，今年也要一起平安往上走哦。",
            "story": "零点的钟声自黑铁宫顶端荡开，托尔巴纳的广场飘起漫天金色光雪。伙伴们举起热苹果酒，为崭新的一年许下通关的誓言。",
            "buffs": {"coin_pct": 30},
            "buff_label": "柯尔 +30%",
            "target": 1,
            "goal_text": "活动期间达成 1 次委托",
            "reward": {"coins": 120, "pack": "fullclear"},
        },
        {
            "key": "valentines",
            "name": "22 层湖畔花束",
            "tag": "情人节",
            "start": date(year, 2, 14),
            "end": date(year, 2, 14),
            "speaker": "lisbeth",
            "speaker_name": "莉兹贝特",
            "quote": "锵锵——这是我特意找亚丝娜学着烤的巧克力点心，今天不准加班太晚啦！",
            "story": "第 22 层木屋门前摆着一束刚采的冬花，炉火旁飘来甜甜的可可香气。哪怕身处百层迷宫，今天也值得给彼此留一点温柔。",
            "buffs": {"heal_bonus": 3, "exp_pct": 15},
            "buff_label": "EXP +15% · 回复增强",
            "target": 1,
            "goal_text": "活动期间达成 1 次委托",
            "reward": {"coins": 100, "pack": "fullclear"},
        },
        {
            "key": "qingming",
            "name": "追忆之丘 · 花海微风",
            "tag": "清明踏青",
            "start": date(year, 4, 4),
            "end": date(year, 4, 6),
            "speaker": "silica",
            "speaker_name": "西莉卡",
            "quote": "第 47 层回忆之丘的白花开了好多！出来透透气吧，毕娜也在等你呢。",
            "story": "春风吹过回忆之丘的无边花海，清新的草木气息驱散了连日攻略的疲惫。怀念过去的人，也会更有勇气走向明天。",
            "buffs": {"explore_pct": 20},
            "buff_label": "迷宫探索 +20%",
            "target": 2,
            "goal_text": "活动期间累计达成 2 次委托",
            "reward": {"coins": 100, "pack": "basic"},
        },
        {
            "key": "labor_day",
            "name": "琳达司锻冶祭",
            "tag": "劳动节",
            "start": date(year, 5, 1),
            "end": date(year, 5, 3),
            "speaker": "lisbeth",
            "speaker_name": "莉兹贝特",
            "quote": "叮叮当当——琳达司铁匠铺全天免修剑费！好好休整一下，顺便把装备打磨亮吧。",
            "story": "第 48 层琳达司大街挂满了工匠工会的彩旗，铁砧声与欢笑声交织成热烈的节日奏鸣曲。",
            "buffs": {"exp_pct": 20, "coin_pct": 20},
            "buff_label": "EXP +20% · 柯尔 +20%",
            "target": 2,
            "goal_text": "活动期间累计达成 2 次委托",
            "reward": {"coins": 150, "pack": "fullclear"},
        },
        {
            "key": "childrens_day",
            "name": "结衣的湖畔游园日",
            "tag": "儿童节",
            "start": date(year, 6, 1),
            "end": date(year, 6, 1),
            "speaker": "yui",
            "speaker_name": "结衣",
            "quote": "爸爸妈妈，今天不用皱着眉头赶攻略啦！我们去湖边抓萤火虫和吃糖果吧！",
            "story": "结衣戴着亚丝娜编的野花花环在木屋草坪上转圈，大笑着向你伸出手——保持一点赤子之心，剑也会挥得更轻快。",
            "buffs": {"heal_bonus": 4, "coin_pct": 25},
            "buff_label": "柯尔 +25% · 额外回血",
            "target": 1,
            "goal_text": "活动期间达成 1 次委托",
            "reward": {"coins": 100, "pack": "fullclear"},
        },
        {
            "key": "asuna_birthday",
            "name": "「闪光」亚丝娜诞辰",
            "tag": "SAO 纪念日",
            "start": date(year, 9, 30),
            "end": date(year, 9, 30),
            "speaker": "asuna",
            "speaker_name": "亚丝娜",
            "quote": "诶？你还记得 9 月 30 日是我的生日啊……谢谢你！今天的蛋糕我可是亲自烤的哦。",
            "story": "塞尔穆布鲁克湖畔的小屋亮起暖灯，克莱因、莉兹、艾基尔和结衣早早藏好了拉炮。愿「闪光」永远照亮前线的每一道暗影。",
            "buffs": {"crit": 10, "exp_pct": 20},
            "buff_label": "会心率 +10% · EXP +20%",
            "target": 1,
            "goal_text": "活动期间达成 1 次委托",
            "reward": {"coins": 150, "pack": "fullclear"},
        },
        {
            "key": "national_day",
            "name": "前线远征周 · 黑衣剑士诞辰",
            "tag": "国庆 & 10/7 桐人生日",
            "start": date(year, 10, 1),
            "end": date(year, 10, 7),
            "speaker": "kirito",
            "speaker_name": "黑衣剑士",
            "quote": "难得有整整一周的长假节奏——别松懈，但也别忘了好好吃顿热饭。10 月 7 日一起切蛋糕吧。",
            "story": "秋风掠过艾恩葛朗特的云海，前线各大公会联合发起了为期七日的黄金远征周，并在 10 月 7 日为黑衣剑士点亮庆生烛火。",
            "buffs": {"explore_pct": 25, "exp_pct": 15},
            "buff_label": "迷宫探索 +25% · EXP +15%",
            "target": 5,
            "goal_text": "活动期间累计达成 5 次委托",
            "reward": {
                "coins": 300,
                "pack": "gold",
                "title": {"key": f"fest_oct_{year}", "name": "苍穹远征者", "desc": "完成国庆前线远征周活动"},
            },
        },
        {
            "key": "halloween",
            "name": "幽灵迷宫的南瓜夜",
            "tag": "万圣节",
            "start": date(year, 10, 31),
            "end": date(year, 11, 1),
            "speaker": "argo",
            "speaker_name": "「鼠」阿尔戈",
            "quote": "不给柯尔就捣蛋！嘿嘿，开玩笑的——今晚迷宫里的怪物都戴着南瓜头，暴击率超高哦！",
            "story": "卡尔鲁因的石柱挂满橙色南瓜灯，阿尔戈把整条街的酒馆都换成了万圣节限定招牌，冒险者们笑着交换着糖果与补给。",
            "buffs": {"crit": 12, "coin_pct": 20},
            "buff_label": "会心率 +12% · 柯尔 +20%",
            "target": 2,
            "goal_text": "活动期间累计达成 2 次委托",
            "reward": {"coins": 150, "pack": "boss"},
        },
        {
            "key": "sao_anniversary",
            "name": "LINK START · 浮游城纪念日",
            "tag": "SAO 开服/通关纪念",
            "start": date(year, 11, 6),
            "end": date(year, 11, 7),
            "speaker": "kirito",
            "speaker_name": "艾恩葛朗特全员",
            "quote": "11 月 6 日开始，11 月 7 日落幕。虽然这是游戏，但可不是闹着玩的——欢迎回来，攻略者。",
            "story": "起始之城镇中央广场的钟楼在下午一点整准时鸣响。红框警告早已化作温柔的回忆，所有前线伙伴齐聚于此，向永不放弃的剑士致敬。",
            "buffs": {"exp_pct": 30, "coin_pct": 30, "boss_dmg": 20},
            "buff_label": "EXP +30% · 柯尔 +30% · 领主伤害 +20%",
            "target": 1,
            "goal_text": "纪念日期间达成 1 次委托",
            "reward": {
                "coins": 226,
                "pack": "gold",
                "title": {"key": "fest_sao_launch", "name": "链接启动者", "desc": "在 11/6–11/7 SAO 纪念日踏入艾恩葛朗特"},
            },
        },
        {
            "key": "christmas",
            "name": "红鼻子驯鹿 · 平安夜的奇迹",
            "tag": "圣诞特别活动",
            "start": date(year, 12, 24),
            "end": date(year, 12, 26),
            "speaker": "kirito",
            "speaker_name": "雪夜里的回响",
            "quote": "第 35 层巨枞木下，『背叛者尼古拉斯』今夜现身。带着幸的祝福，去赢下那枚奇迹之石吧。",
            "story": "零点的雪花落在迷路森林的巨型圣诞树上，传说中的圣诞限定领主「背叛者尼古拉斯」携着红袋现身。\n\n打倒它之后，旅馆桌上的留声水晶亮起柔光——轻声哼唱的《红鼻子驯鹿》穿越漫长冬夜，化作守护你的温暖力量。",
            "buffs": {"boss_dmg": 25, "exp_pct": 20},
            "buff_label": "领主伤害 +25% · EXP +20%",
            "target": 2,
            "goal_text": "活动期间累计达成 2 次委托",
            "reward": {
                "coins": 250,
                "pack": "boss",
                "canon_item": "revive_crystal_xmas",
                "title": {"key": "fest_xmas_reindeer", "name": "红鼻子驯鹿", "desc": "完成圣诞节「红鼻子驯鹿」特别活动"},
            },
        },
    ]

    # Add Lunar holidays for the year
    sp = _lunar_span(year, "spring", before=1, after=6)
    if sp:
        specs.append({
            "key": "spring_festival",
            "name": "艾恩葛朗特 · 新春红灯笼祭",
            "tag": "春节",
            "start": sp[0],
            "end": sp[1],
            "speaker": "klein",
            "speaker_name": "克莱因与艾基尔",
            "quote": "过年好啊兄弟！艾基尔商会今天大派压岁柯尔红包，风林火山还准备了年夜火锅，快来！",
            "story": "起始之城镇与第 10 层加贺千挂满大红灯笼，漫天像素烟花在百层苍穹下接连绽放。新的一年，愿你的每一份坚持都开花结果！",
            "buffs": {"coin_pct": 50, "explore_pct": 20},
            "buff_label": "柯尔 +50% · 迷宫探索 +20%",
            "target": 3,
            "goal_text": "春节期间累计达成 3 次委托",
            "reward": {
                "coins": 388,
                "pack": "gold",
                "title": {"key": f"fest_spring_{year}", "name": "新春剑士", "desc": "参与艾恩葛朗特新春红灯笼祭"},
            },
        })

    db_span = _lunar_span(year, "dragon_boat", before=1, after=1)
    if db_span:
        specs.append({
            "key": "dragon_boat",
            "name": "水都罗维亚 · 龙舟竞速",
            "tag": "端午节",
            "start": db_span[0],
            "end": db_span[1],
            "speaker": "klein",
            "speaker_name": "克莱因",
            "quote": "水都的贡多拉全都挂上龙头了！快上船，咱们和亚丝娜他们比一局水道冲刺，输了请吃粽子！",
            "story": "第 4 层水都罗维亚的碧波上鼓声震天，装扮成龙舟的贡多拉破浪前行，岸边飘来清甜的粽叶香气。",
            "buffs": {"boss_dmg": 20, "explore_pct": 15},
            "buff_label": "领主伤害 +20% · 探索 +15%",
            "target": 2,
            "goal_text": "活动期间累计达成 2 次委托",
            "reward": {"coins": 150, "pack": "fullclear"},
        })

    qx_span = _lunar_span(year, "qixi", before=0, after=0)
    if qx_span:
        specs.append({
            "key": "qixi",
            "name": "星河鹊桥 · 22 层夜话",
            "tag": "七夕",
            "start": qx_span[0],
            "end": qx_span[1],
            "speaker": "asuna",
            "speaker_name": "亚丝娜",
            "quote": "今晚 22 层湖面映出了整条银河呢。陪我坐在门廊吹一会儿晚风吧。",
            "story": "夏夜的萤火虫绕着湖畔木屋飞舞，水面星河闪烁。无论身在哪个世界，珍惜眼前人都是最动人的奇迹。",
            "buffs": {"exp_pct": 25},
            "buff_label": "EXP +25%",
            "target": 1,
            "goal_text": "活动期间达成 1 次委托",
            "reward": {
                "coins": 177,
                "pack": "fullclear",
                "title": {"key": "fest_qixi", "name": "星河夜行人", "desc": "在七夕之夜赴约 22 层湖畔"},
            },
        })

    ma_span = _lunar_span(year, "mid_autumn", before=1, after=1)
    if ma_span:
        specs.append({
            "key": "mid_autumn",
            "name": "湖上明月夜 · 团圆赏月",
            "tag": "中秋节",
            "start": ma_span[0],
            "end": ma_span[1],
            "speaker": "agil",
            "speaker_name": "艾基尔",
            "quote": "满月高悬在湖上都市上空！商会露台备好了月饼和桂花茶，前线的伙计们都来歇歇脚吧。",
            "story": "圆月倒映在塞尔穆布鲁克清澈的湖面上，亚丝娜端出刚出炉的月饼，结衣仰头数着月影，前线的疲惫在欢笑中融化。",
            "buffs": {"coin_pct": 30, "heal_bonus": 2},
            "buff_label": "柯尔 +30% · 额外回血",
            "target": 2,
            "goal_text": "活动期间累计达成 2 次委托",
            "reward": {"coins": 188, "pack": "fullclear"},
        })

    specs.sort(key=lambda f: f["start"])
    return specs


BUFF_KEYS = ("exp_pct", "coin_pct", "explore_pct", "boss_dmg", "crit", "heal_bonus")


def active_festivals(today: date) -> list[dict]:
    """All festivals running on `today`, earliest start first. Overlapping festivals run side by side."""
    out = []
    # Check adjacent years too, in case an event spans Dec 31 / Jan 1.
    for y in (today.year - 1, today.year, today.year + 1):
        for f in year_festivals(y):
            if f["start"] <= today <= f["end"]:
                out.append({**f, "year": y, "instance_key": f"{y}:{f['key']}"})
    out.sort(key=lambda f: f["start"])
    return out


def active_festival(today: date) -> dict | None:
    """The first festival running on `today`, if any."""
    found = active_festivals(today)
    return found[0] if found else None


def active_buffs(today: date) -> dict:
    """Check-in buffs on `today`. When festivals overlap, each buff takes the highest value (no stacking)."""
    buffs = {k: 0 for k in BUFF_KEYS}
    for f in active_festivals(today):
        for k in BUFF_KEYS:
            buffs[k] = max(buffs[k], f["buffs"].get(k, 0))
    return buffs


def _fest_map(player: Player) -> dict:
    return dict((player.stats or {}).get("festivals") or {})


def _save_fest_map(player: Player, fmap: dict) -> None:
    stats = dict(player.stats or {})
    stats["festivals"] = fmap
    player.stats = stats


def on_checkin(player: Player, today: date) -> list[str]:
    """Count a check-in toward every running festival. Returns the instance keys that gained progress."""
    fmap = _fest_map(player)
    gained = []
    for f in active_festivals(today):
        ik = f["instance_key"]
        ent = dict(fmap.get(ik) or {"progress": 0, "claimed_day": None})
        if not ent.get("claimed_day") and ent["progress"] < f["target"]:
            ent["progress"] += 1
            fmap[ik] = ent
            gained.append(ik)
    if gained:
        _save_fest_map(player, fmap)
    return gained


def revert(player: Player, instance_keys: list[str]) -> None:
    """Take back progress recorded by on_checkin, unless that festival's reward was already claimed."""
    if not instance_keys:
        return
    fmap = _fest_map(player)
    for ik in instance_keys:
        ent = dict(fmap.get(ik) or {})
        if ent and not ent.get("claimed_day") and ent.get("progress", 0) > 0:
            ent["progress"] -= 1
            fmap[ik] = ent
    _save_fest_map(player, fmap)


def claim(db: Session, player: Player, key: str, today: date) -> list[dict]:
    f = next((a for a in active_festivals(today) if a["key"] == key), None)
    if f is None:
        raise ValueError("该节日活动当前未开放")
    fmap = _fest_map(player)
    ik = f["instance_key"]
    ent = dict(fmap.get(ik) or {"progress": 0, "claimed_day": None})
    if ent.get("claimed_day"):
        raise ValueError("本次节日褒奖已领取")
    if ent["progress"] < f["target"]:
        raise ValueError(f"活动进度尚未达成（{ent['progress']}/{f['target']}）")

    effects: list[dict] = []
    rw = f["reward"]
    if rw.get("coins"):
        player.coins += rw["coins"]
        effects.append({"type": "coins", "amount": rw["coins"]})
    if rw.get("pack"):
        p = packs.grant(db, rw["pack"], today, player.floor, f"节日【{f['name']}】")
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
        # Grant exclusive Christmas relic (only once if they don't already own it, else still gift a fresh copy!)
        it = items.make_canon_item(
            rw["canon_item"],
            day=today.isoformat(),
            floor=player.floor,
            source=f"节日【{f['name']}】",
            pack_name="节日限定",
        )
        db.add(it)
        db.flush()
        stats = dict(player.stats or {})
        stats["items_obtained"] = stats.get("items_obtained", 0) + 1
        if items.rarity_index(it.rarity) >= 3:
            stats["ssr"] = stats.get("ssr", 0) + 1
        player.stats = stats
        add_event(db, today, "loot", f"节日活动【{f['name']}】获得限定传承【{it.name}】（{it.rarity}）！", {"item_id": it.id})
    if rw.get("title"):
        t = rw["title"]
        unlock_title(db, t["key"], t["name"], t["desc"], today, effects)

    if f["key"] == "christmas":
        easter_eggs.unlock(db, player, "christmas_reindeer", today, effects)
    elif f["key"] == "sao_anniversary":
        easter_eggs.unlock(db, player, "sao_anniversary", today, effects)

    ent["claimed_day"] = today.isoformat()
    latest_map = _fest_map(player)
    latest_map[ik] = ent
    _save_fest_map(player, latest_map)
    add_event(db, today, "festival", f"领取节日活动【{f['name']}】纪念褒奖！", {"festival": f["key"]})
    effects.append({"type": "festival", "name": f["name"], "tag": f["tag"], "story": f["story"]})
    return effects


def _serialize(f: dict, player: Player, today: date, year: int) -> dict:
    ik = f"{year}:{f['key']}"
    ent = _fest_map(player).get(ik) or {"progress": 0, "claimed_day": None}
    if f["start"] <= today <= f["end"]:
        status = "active"
    elif today < f["start"]:
        status = "upcoming"
    else:
        status = "past"
    days_until = (f["start"] - today).days if status == "upcoming" else 0
    rw = f["reward"]
    canon_spec = items.CANON_ITEMS.get(rw.get("canon_item") or "")
    return {
        "key": f["key"],
        "name": f["name"],
        "tag": f["tag"],
        "start": f["start"].isoformat(),
        "end": f["end"].isoformat(),
        "status": status,
        "days_until": days_until,
        "speaker": f["speaker"],
        "speaker_name": f["speaker_name"],
        "avatar": assets.character_sprite(f["speaker"]),
        "quote": f["quote"],
        "story": f["story"],
        "buff_label": f["buff_label"],
        "target": f["target"],
        "goal_text": f["goal_text"],
        "progress": min(int(ent.get("progress", 0)), f["target"]),
        "claimed": bool(ent.get("claimed_day")),
        "can_claim": status == "active" and not ent.get("claimed_day") and int(ent.get("progress", 0)) >= f["target"],
        "reward_preview": {
            "coins": rw.get("coins", 0),
            "pack": packs.pack_info(rw["pack"])["name"] if rw.get("pack") else None,
            "item_name": canon_spec["name"] if canon_spec else None,
            "title": rw["title"]["name"] if rw.get("title") else None,
        },
    }


def active_views(player: Player, today: date) -> list[dict]:
    return [_serialize(f, player, today, f["year"]) for f in active_festivals(today)]


def active_view(player: Player, today: date) -> dict | None:
    found = active_views(player, today)
    return found[0] if found else None


def next_upcoming(player: Player, today: date) -> dict | None:
    for y in (today.year, today.year + 1):
        for f in year_festivals(y):
            if f["start"] > today:
                return _serialize(f, player, today, y)
    return None


def calendar_view(player: Player, today: date) -> dict:
    cur_list = [_serialize(f, player, today, today.year) for f in year_festivals(today.year)]
    return {
        "year": today.year,
        "active": active_view(player, today),
        "actives": active_views(player, today),
        "upcoming": next_upcoming(player, today),
        "festivals": cur_list,
    }
