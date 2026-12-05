"""SAO fan easter eggs, secret companion chatter, and Dual Blades unique skill."""

from datetime import date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import CheckIn, Goal, Player
from .common import add_event

EASTER_EGGS: list[dict] = [
    {
        "key": "no_logout",
        "name": "消失的登出键",
        "desc": "触碰了隐藏在顶部标题里的系统警告",
        "story": "【SYSTEM WARNING】主菜单最底部的「登出」按钮已消失。这不是 Bug，而是艾恩葛朗特的规格。——茅场晶彦",
        "coins": 50,
    },
    {
        "key": "partner_chatter",
        "name": "前线私密吐槽",
        "desc": "连续戳了前线伙伴的头像，听到了不为人知的闲聊",
        "story": "哪怕身在百层攻略最前线，伙伴们也总有聊不完的披萨、三明治与修剑吐槽。",
        "coins": 30,
    },
    {
        "key": "link_start",
        "name": "LINK START!",
        "desc": "在剑士档案中唤醒了 NerveGear 潜行记忆",
        "story": "五彩光环掠过视野，七项感官校验全绿——「Link Start!」属于你的艾恩葛朗特就此展开。",
        "coins": 30,
    },
    {
        "key": "canon_name",
        "name": "熟悉的游标名",
        "desc": "以艾恩葛朗特传说剑士的名字踏上征途",
        "story": "广场路过的老玩家回头看了你两眼：「咦，这个名字……总觉得在哪本攻略本里见过？」",
        "coins": 0,
    },
    {
        "key": "ragout_quest",
        "name": "S 级委托暗号",
        "desc": "在委托中写下了只有老玩家才懂的艾恩葛朗特暗号",
        "story": "阿尔戈探出半个脑袋：「哟，连杂烩兔和星爆的梗都写进委托板了，识货啊！」",
        "coins": 0,
    },
    {
        "key": "midnight_solo",
        "name": "独行黑衣夜",
        "desc": "在深夜 00:00–04:00 仍独自点亮委托板",
        "story": "午夜的起始之城镇万籁俱寂，只有黑衣剑士还在独自磨砺剑锋。不过——打完这一剑，记得早点休息。",
        "coins": 0,
    },
    {
        "key": "dawn_runner",
        "name": "托尔巴纳的晨风",
        "desc": "在清晨 06:00 前完成了破晓第一剑",
        "story": "托尔巴纳喷泉广场的晨雾还未散尽，你已抢在整座攻略组醒来之前挥出了第一剑。",
        "coins": 0,
    },
    {
        "key": "starburst_omen",
        "name": "十六连击的预兆",
        "desc": "累计达成 16 次委托或连续全清达到 16 日",
        "story": "剑势如潮，一气呵成。仿佛听见风里隐约传来十六声交错的剑鸣。",
        "coins": 0,
    },
    {
        "key": "dual_blades_secret",
        "name": "唯一技能 · 二刀流",
        "desc": "反应速度与剑技突破极限，解锁隐藏独特技能槽",
        "story": "全艾恩葛朗特仅授予反应最快之人的隐藏技能——左手反握第二把剑柄的刹那，世界骤然安静。",
        "coins": 0,
    },
    {
        "key": "starburst_stream",
        "name": "星爆气流斩",
        "desc": "在领主讨伐中发动独特剑技「Starburst Stream」",
        "story": "「Faster……还要更快！」青白交错的十六道剑光划破王座厅的黑暗！",
        "coins": 0,
    },
    {
        "key": "sao_anniversary",
        "name": "2022.11.06 · 开服之日",
        "desc": "在 11 月 6 日或 11 月 7 日的纪念日踏入艾恩葛朗特",
        "story": "那一天下午一点，一万名玩家齐声喊出「Link Start」——而今天，你依然握着属于自己的剑。",
        "coins": 0,
    },
    {
        "key": "christmas_reindeer",
        "name": "红鼻子驯鹿的奇迹",
        "desc": "在平安夜雪林中完成了「背叛者尼古拉斯」特别活动",
        "story": "雪夜里的录音水晶轻轻响起：「圣诞快乐，一定要好好活下去呀。」",
        "coins": 0,
    },
]

BY_KEY: dict[str, dict] = {e["key"]: e for e in EASTER_EGGS}

CANON_NAMES = (
    "桐人", "桐谷和人", "kirito", "kazuto",
    "亚丝娜", "结城明日奈", "asuna",
    "克莱因", "klein",
    "莉兹贝特", "莉兹", "lisbeth",
    "西莉卡", "silica",
    "艾基尔", "agil",
    "阿尔戈", "argo",
    "结衣", "yui",
    "希兹克利夫", "茅场晶彦", "heathcliff", "kayaba",
    "幸", "sachi", "基滋梅尔", "kizmel", "迪亚贝尔", "diavel",
)

CANON_QUEST_KEYWORDS = (
    "杂烩兔", "星爆", "二刀流", "封弊者", "红鼻子驯鹿", "艾恩葛朗特",
    "照烧鸡肉披萨", "披萨", "三明治", "转移水晶", "link start",
)

SECRET_COMPANION_LINES: dict[str, list[str]] = {
    "asuna": [
        "「其实……只要你今天全清了，晚上我就去买 S 级杂烩兔炖给你吃。」",
        "「别老戳我啦！要练习『Switch』的话，可不是这样戳的哦！」",
        "「我带了刚做好的奶酪三明治，趁还没变凉，先休息五分钟吧。」",
    ],
    "klein": [
        "「喂喂别戳头巾！说起来我那块照烧鸡肉披萨到底什么时候能吃上啊……」",
        "「风林火山永远留着你的位置！等通关了，第一顿拉面必须你请！」",
        "「听说高层的太刀帅得要命，老兄，等我攒够柯尔一定要买一把！」",
    ],
    "lisbeth": [
        "「再戳我就拿锻造锤敲你头盔了啊！……好啦，剑磨钝了记得拿来免费帮你修。」",
        "「当年在 55 层雪山差点冻成冰棍的事，绝对不准到处乱说！」",
        "「我的手艺可是琳达司第一，不服的话拿你的剑来试一试！」",
    ],
    "agil": [
        "「哈哈哈，免费试喝一杯现磨咖啡怎么样？当然，鉴定费另算。」",
        "「好装备从来不是靠运气囤出来的，而是靠一天天攒下来的本钱。」",
        "「我老婆在现实世界开着一家小酒吧，通关后记得过来坐坐。」",
    ],
    "argo": [
        "「喂——再戳我的胡须，明天《攻略手册》头版就写你的黑历史哦！」",
        "「这条情报免费送你：今天坚持把最难的那项委托做完，运气会好得出奇～」",
        "「想买『如何一秒觉醒二刀流』的秘籍？嘿嘿，一百万柯尔，概不赊账！」",
    ],
    "leone": [
        "「重剑使的秘诀很简单：把今天该挥的那一剑，稳稳挥下去。」",
        "「别看我话不多，你每天的战绩我可都在后排替你记着呢。」",
        "「要是累了就回安全区歇会儿，前线的大门又不会自己跑掉。」",
    ],
}


def discovered(player: Player) -> list[str]:
    return list((player.stats or {}).get("easter_eggs") or [])


def unlock(db: Session, player: Player, key: str, today: date, effects: list | None = None, *, grant_coins: bool = False) -> bool:
    """Record a discovered easter egg if new. Returns True if newly discovered."""
    spec = BY_KEY.get(key)
    if spec is None:
        return False
    stats = dict(player.stats or {})
    found = list(stats.get("easter_eggs") or [])
    if key in found:
        return False
    found.append(key)
    stats["easter_eggs"] = found
    player.stats = stats
    if grant_coins and spec.get("coins"):
        player.coins += spec["coins"]
        if effects is not None:
            effects.append({"type": "coins", "amount": spec["coins"]})
    add_event(db, today, "easter_egg", f"发现隐藏彩蛋【{spec['name']}】——{spec['story']}", {"egg": key})
    if effects is not None:
        effects.append({"type": "easter_egg", "key": key, "name": spec["name"], "story": spec["story"]})
    return True


def trigger_interactive(db: Session, player: Player, key: str, today: date, *, speaker: str | None = None) -> dict:
    """Handle user-triggered interactive easter eggs from the UI."""
    effects: list[dict] = []
    if key == "partner_chatter":
        pool = SECRET_COMPANION_LINES.get(speaker or "", SECRET_COMPANION_LINES["asuna"])
        stats = dict(player.stats or {})
        idx = int(stats.get("chatter_idx", 0))
        quote = pool[idx % len(pool)]
        stats["chatter_idx"] = idx + 1
        player.stats = stats
        newly = unlock(db, player, "partner_chatter", today, effects, grant_coins=True)
        return {"key": key, "newly_discovered": newly, "quote": quote, "effects": effects}

    if key not in ("no_logout", "link_start"):
        raise ValueError("未知的彩蛋指令")
    spec = BY_KEY[key]
    newly = unlock(db, player, key, today, effects, grant_coins=True)
    return {"key": key, "newly_discovered": newly, "name": spec["name"], "story": spec["story"], "effects": effects}


def check_name_egg(db: Session, player: Player, today: date, effects: list | None = None) -> None:
    low = (player.name or "").strip().lower()
    if any(k == low or (len(k) >= 2 and k in low) for k in CANON_NAMES):
        unlock(db, player, "canon_name", today, effects)


def check_on_checkin(
    db: Session,
    player: Player,
    goal: Goal,
    today: date,
    effects: list[dict],
    *,
    now: datetime | None = None,
) -> dict:
    """Silently check behavioral & Dual Blades easter eggs on check-in (never alters base rewards).

    Returns the stat counters it bumped (e.g. {"late_night": 1}) so an undo can take them back.
    """
    bumped: dict[str, int] = {}
    # 1. Quest name keyword egg
    low_goal = f"{goal.name} {goal.description}".lower()
    if any(k in low_goal for k in CANON_QUEST_KEYWORDS):
        unlock(db, player, "ragout_quest", today, effects)

    # 2. Time-of-day eggs
    if now is not None:
        local = now.astimezone(ZoneInfo(player.timezone))
        if 0 <= local.hour < 4:
            stats = dict(player.stats or {})
            stats["late_night"] = stats.get("late_night", 0) + 1
            player.stats = stats
            bumped["late_night"] = 1
            unlock(db, player, "midnight_solo", today, effects)
        elif player.day_start_hour <= local.hour < 6:
            unlock(db, player, "dawn_runner", today, effects)

    # 3. SAO launch / clear date egg (Nov 6 / Nov 7)
    if today.month == 11 and today.day in (6, 7):
        unlock(db, player, "sao_anniversary", today, effects)

    # 4. 16-hit omen (16th check-in or 16-day streak)
    total_ci = db.scalar(select(func.count()).select_from(CheckIn)) or 0
    if total_ci >= 16 or player.clear_streak >= 16 or player.best_clear_streak >= 16:
        unlock(db, player, "starburst_omen", today, effects)

    # 5. Unique Skill: Dual Blades awakening!
    stats = dict(player.stats or {})
    if not stats.get("dual_blades"):
        max_prof = db.scalar(select(func.max(Goal.proficiency)).where(Goal.kind != "todo")) or 0
        if player.floor >= 74 or (player.attr_agi >= 60 and max_prof >= 500) or (total_ci >= 160 and player.attr_agi >= 40):
            stats["dual_blades"] = True
            player.stats = stats
            add_event(
                db, today, "skill",
                "独特技能【二刀流（Dual Blades）】觉醒！领主讨伐会心一击时将有概率触发十六连击【星爆气流斩】！",
                {"unique_skill": "dual_blades"},
            )
            effects.append({
                "type": "dual_blades",
                "title": "独特技能 · 二刀流",
                "sub": "反应速度突破临界！领主战会心一击有概率发动「星爆气流斩（16 连击）」",
            })
            unlock(db, player, "dual_blades_secret", today, effects)
    return bumped


def view(player: Player) -> dict:
    found = set(discovered(player))
    return {
        "found": len(found),
        "total": len(EASTER_EGGS),
        "dual_blades": bool((player.stats or {}).get("dual_blades")),
        "starburst_count": int((player.stats or {}).get("starburst_count", 0)),
        "eggs": [
            {
                "key": e["key"],
                "name": e["name"] if e["key"] in found else "？？？",
                "desc": e["desc"] if e["key"] in found else "隐藏在艾恩葛朗特某处的彩蛋",
                "story": e["story"] if e["key"] in found else "",
                "found": e["key"] in found,
            }
            for e in EASTER_EGGS
        ],
    }
