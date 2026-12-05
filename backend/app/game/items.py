"""Random equipment: rarity rolls, affixes, names, scores and the capped bonuses they give."""

import random
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Item

RARITIES = ["N", "R", "SR", "SSR", "UR"]
RARITY_RATES = [0.55, 0.32, 0.10, 0.027, 0.003]
RARITY_BASE_SCORE = {"N": 10, "R": 20, "SR": 35, "SSR": 55, "UR": 80}
AFFIX_FLOOR = {"N": "N", "R": "N", "SR": "R", "SSR": "R", "UR": "SR"}
AFFIX_COUNT = {"N": (1, 1), "R": (1, 2), "SR": (2, 2), "SSR": (3, 3), "UR": (4, 4)}
SALVAGE_COINS = {"N": 5, "R": 15, "SR": 40, "SSR": 120, "UR": 400}

SLOT_NAMES = {"weapon": "武器", "armor": "防具", "accessory": "饰品"}
SLOT_WEIGHTS = {"weapon": 0.35, "armor": 0.25, "accessory": 0.40}
EQUIP_SLOTS = {"weapon": ["weapon"], "armor": ["armor"], "accessory": ["acc1", "acc2"]}

BASES = {
    "weapon": ["one_handed", "rapier", "two_handed", "katana", "spear", "sword_shield"],
    "armor": ["light_armor", "heavy_armor", "cloak"],
    "accessory": ["ring", "amulet", "watch", "charm", "glasses", "badge"],
}

BASE_NOUNS = {
    "one_handed": ["黑铁剑", "白银剑", "骑士剑", "韧炼剑"],
    "rapier": ["细剑", "风花剑", "白银刺剑"],
    "two_handed": ["黑铁巨剑", "斩岩剑", "破城重剑"],
    "katana": ["黑漆太刀", "白鞘打刀", "绯樱太刀"],
    "spear": ["黑铁枪", "白银骑枪", "十字长枪"],
    "sword_shield": ["骑士剑盾", "圣堂鸢盾", "精钢剑盾"],
    "light_armor": ["夜行衣", "斥候皮甲", "前线风衣"],
    "heavy_armor": ["黑铁重铠", "白银胸甲", "圣殿板甲"],
    "cloak": ["暗夜斗篷", "绯红披风", "迷雾外套"],
    "ring": ["秘银戒", "星辉指环", "黑曜戒"],
    "amulet": ["苍蓝吊坠", "圣痕护符", "琥珀坠"],
    "watch": ["星盘怀表", "时砂表"],
    "charm": ["剑士徽记", "前线护符"],
    "glasses": ["鹰眼单镜", "索敌目镜"],
    "badge": ["攻略徽章", "血盟纹章"],
}

PLAIN_ADJ = {
    "N": ["制式", "粗锻", "起始", "旧铁", "旅人"],
    "R": ["精锻", "百炼", "良质", "铭文", "锐锋"],
}

# Main stat per slot, value by rarity index.
MAIN = {"weapon": "boss_dmg", "armor": "max_hp", "accessory": "exp_pct"}
MAIN_VALUES = {"boss_dmg": [3, 5, 8, 12, 16], "max_hp": [5, 8, 12, 16, 20], "exp_pct": [2, 3, 5, 7, 10]}

ATTR_NAMES = {"STR": "力量", "AGI": "敏捷", "INT": "智力", "VIT": "体质", "SPR": "精神"}

AFFIXES = {
    "exp_pct": {"label": "EXP +{v}%", "values": [2, 3, 5, 7, 10], "prefix": ["启明", "星轨", "天启"]},
    "coin_pct": {"label": "柯尔 +{v}%", "values": [3, 5, 8, 12, 16], "prefix": ["黄金", "丰穰", "秘宝"]},
    "explore_pct": {"label": "迷宫探索 +{v}%", "values": [3, 5, 8, 12, 16], "prefix": ["拓荒", "苍风", "星图"]},
    "boss_dmg": {"label": "领主伤害 +{v}%", "values": [3, 5, 8, 12, 16], "prefix": ["阐释", "逐暗", "破晓"]},
    "crit": {"label": "会心率 +{v}%", "values": [1, 2, 3, 5, 7], "prefix": ["闪烁", "迅雷", "流星"]},
    "max_hp": {"label": "HP 上限 +{v}", "values": [3, 5, 8, 12, 15], "prefix": ["血盟", "不落", "磐石"]},
    "miss_reduce": {"label": "结算减伤 +{v}", "values": [1, 1, 2, 2, 3], "prefix": ["苍穹", "铁壁", "圣护"], "flat": True},
    "fullclear_hp": {"label": "全清回复 +{v} HP", "values": [2, 3, 5, 8, 10], "prefix": ["朝露", "回天", "圣泉"]},
    "attr_exp": {"label": "{attr}委托 EXP +{v}%", "values": [4, 6, 10, 15, 20]},
}
ATTR_PREFIX = {
    "STR": ["狂剑", "刚力"],
    "AGI": ["绝影", "疾风"],
    "INT": ["星咏", "秘法"],
    "VIT": ["龙血", "坚城"],
    "SPR": ["夜空", "静月"],
}

SPECIALS = {
    "guard": {"label": "转移结晶", "desc": "每周抵消一次结算时的 HP 损伤", "prefix": ["转移"]},
    "feather": {"label": "还魂圣晶", "desc": "HP 归零重伤撤退时不损失 EXP", "prefix": ["还魂"]},
}

AFFIX_WEIGHTS = {
    "weapon": {"boss_dmg": 3, "crit": 3, "exp_pct": 1, "coin_pct": 1, "explore_pct": 1, "attr_exp": 2},
    "armor": {"max_hp": 2, "miss_reduce": 3, "fullclear_hp": 2, "exp_pct": 1, "coin_pct": 1, "attr_exp": 1},
    "accessory": {"exp_pct": 2, "coin_pct": 2, "explore_pct": 2, "attr_exp": 3, "crit": 1, "fullclear_hp": 1},
}

CAPS = {
    "exp_pct": 30,
    "coin_pct": 50,
    "explore_pct": 40,
    "boss_dmg": 60,
    "crit": 20,
    "max_hp": 40,
    "miss_reduce": 6,
    "fullclear_hp": 15,
    "attr_exp": 50,
}

# Iconic SAO Aincrad relics granted by side quests, festivals, and rare drops.
CANON_ITEMS: dict[str, dict] = {
    "anneal_blade": {
        "slot": "weapon",
        "base": "one_handed",
        "rarity": "SR",
        "name": "韧炼之剑",
        "main": {"key": "boss_dmg", "value": 10},
        "affixes": [
            {"key": "crit", "value": 4, "rarity": "SR"},
            {"key": "explore_pct", "value": 10, "rarity": "SR"},
        ],
        "lore": "第 1 层霍尔干卡任务『秘药之森』的最终报酬。无数前线剑士告别制式铁剑的第一把真正佩刃。",
    },
    "dark_elf_cloak": {
        "slot": "armor",
        "base": "cloak",
        "rarity": "SR",
        "name": "黑精灵骑士披风",
        "main": {"key": "max_hp", "value": 13},
        "affixes": [
            {"key": "explore_pct", "value": 10, "rarity": "SR"},
            {"key": "fullclear_hp", "value": 6, "rarity": "SR"},
        ],
        "lore": "永雾大森林黑暗精灵近卫队长基滋梅尔赠予的暗紫披风，织入森林的夜色与誓言。",
    },
    "argo_ring": {
        "slot": "accessory",
        "base": "ring",
        "rarity": "SR",
        "name": "情报鼠的秘银戒",
        "main": {"key": "exp_pct", "value": 6},
        "affixes": [
            {"key": "coin_pct", "value": 12, "rarity": "SR"},
            {"key": "explore_pct", "value": 10, "rarity": "SR"},
        ],
        "lore": "「鼠」阿尔戈从不轻易示人的线人信物，戒圈内侧刻着一行极小的字：『情报就是命』。",
    },
    "fuurinkazan_katana": {
        "slot": "weapon",
        "base": "katana",
        "rarity": "SR",
        "name": "绯樱太刀·风林火山",
        "main": {"key": "boss_dmg", "value": 10},
        "affixes": [
            {"key": "crit", "value": 4, "rarity": "SR"},
            {"key": "coin_pct", "value": 10, "rarity": "SR"},
        ],
        "lore": "克莱因在起始之城镇许下『大家一起活着通关』誓言后，交予前线盟友的野太刀。",
    },
    "sachi_crystal": {
        "slot": "accessory",
        "base": "amulet",
        "rarity": "SSR",
        "name": "幸的留声水晶",
        "main": {"key": "exp_pct", "value": 8},
        "affixes": [
            {"key": "guard", "value": 1, "rarity": "SSR"},
            {"key": "fullclear_hp", "value": 9, "rarity": "SSR"},
            {"key": "attr_exp", "attr": "SPR", "value": 15, "rarity": "SSR"},
        ],
        "lore": "月夜黑猫团共同储物箱里留下的圣诞录制水晶。按下播放键，仍能听见轻声哼唱的《红鼻子驯鹿》。",
    },
    "yui_heart": {
        "slot": "accessory",
        "base": "amulet",
        "rarity": "SSR",
        "name": "结衣之心",
        "main": {"key": "exp_pct", "value": 9},
        "affixes": [
            {"key": "guard", "value": 1, "rarity": "SSR"},
            {"key": "exp_pct", "value": 8, "rarity": "SSR"},
            {"key": "attr_exp", "attr": "VIT", "value": 15, "rarity": "SSR"},
        ],
        "lore": "自黑铁宫地下迷宫终端抢救出的白色泪滴结晶——『只要爸爸妈妈在一起，结衣就会永远在心里。』",
    },
    "pina_charm": {
        "slot": "accessory",
        "base": "charm",
        "rarity": "SSR",
        "name": "毕娜的羽翼护符",
        "main": {"key": "exp_pct", "value": 8},
        "affixes": [
            {"key": "explore_pct", "value": 13, "rarity": "SSR"},
            {"key": "coin_pct", "value": 13, "rarity": "SSR"},
            {"key": "attr_exp", "attr": "AGI", "value": 15, "rarity": "SSR"},
        ],
        "lore": "缀着第 47 层回忆之丘「灵魂之花」花瓣与羽翼龙微光的护符，西莉卡亲手系上了红丝带。",
    },
    "dark_repulser": {
        "slot": "weapon",
        "base": "one_handed",
        "rarity": "SSR",
        "name": "逐暗者",
        "main": {"key": "boss_dmg", "value": 14},
        "affixes": [
            {"key": "crit", "value": 6, "rarity": "SSR"},
            {"key": "boss_dmg", "value": 14, "rarity": "SSR"},
            {"key": "attr_exp", "attr": "AGI", "value": 16, "rarity": "SSR"},
        ],
        "lore": "第 48 层琳达司锻冶师莉兹贝特以第 55 层白龙水晶石英块亲手锻造的苍青之剑，映出雪山冰蓝的天光。",
    },
    "lambent_light": {
        "slot": "weapon",
        "base": "rapier",
        "rarity": "SSR",
        "name": "闪烁之光",
        "main": {"key": "boss_dmg", "value": 14},
        "affixes": [
            {"key": "crit", "value": 7, "rarity": "SSR"},
            {"key": "explore_pct", "value": 13, "rarity": "SSR"},
            {"key": "attr_exp", "attr": "AGI", "value": 16, "rarity": "SSR"},
        ],
        "lore": "血盟骑士团副团长「闪光」亚丝娜的专属细剑。出剑如流星划破暗夜，连残影都追不上的神速之刃。",
    },
    "elucidator": {
        "slot": "weapon",
        "base": "one_handed",
        "rarity": "UR",
        "name": "阐释者",
        "main": {"key": "boss_dmg", "value": 18},
        "affixes": [
            {"key": "crit", "value": 8, "rarity": "UR"},
            {"key": "boss_dmg", "value": 18, "rarity": "UR"},
            {"key": "exp_pct", "value": 10, "rarity": "UR"},
            {"key": "feather", "value": 1, "rarity": "UR"},
        ],
        "lore": "第 50 层魔物掉落的漆黑魔剑，与『逐暗者』并称黑衣剑士的双壁。锋刃低鸣之时，十六连击将撕裂一切绝望。",
    },
    "revive_crystal_xmas": {
        "slot": "accessory",
        "base": "amulet",
        "rarity": "SSR",
        "name": "还魂的圣晶石",
        "main": {"key": "exp_pct", "value": 8},
        "affixes": [
            {"key": "feather", "value": 1, "rarity": "SSR"},
            {"key": "fullclear_hp", "value": 10, "rarity": "SSR"},
            {"key": "attr_exp", "attr": "SPR", "value": 16, "rarity": "SSR"},
        ],
        "lore": "平安夜击破树海深处「背叛者尼古拉斯」所得的奇迹道具。纵然只有十秒的微光，也值得为所爱之人奔赴雪夜。",
    },
    "liberator_shield": {
        "slot": "weapon",
        "base": "sword_shield",
        "rarity": "UR",
        "name": "解放者圣盾剑",
        "main": {"key": "boss_dmg", "value": 17},
        "affixes": [
            {"key": "max_hp", "value": 15, "rarity": "UR"},
            {"key": "miss_reduce", "value": 3, "rarity": "UR"},
            {"key": "guard", "value": 1, "rarity": "UR"},
            {"key": "attr_exp", "attr": "STR", "value": 18, "rarity": "UR"},
        ],
        "lore": "传闻归属于血盟骑士团团长希兹克利夫的十字圣剑与巨盾。唯有直面艾恩葛朗特终焉之人，方能举起这份重量。",
    },
}


def make_canon_item(key: str, *, day: str, floor: int, source: str, pack_name: str = "艾恩葛朗特传承") -> Item:
    """Instantiate an iconic SAO canon relic as a ready-to-save Item."""
    spec = CANON_ITEMS[key]
    main = dict(spec["main"])
    affixes = [dict(a) for a in spec["affixes"]]
    return Item(
        slot=spec["slot"],
        base=spec["base"],
        rarity=spec["rarity"],
        name=spec["name"],
        main=main,
        affixes=affixes,
        score=item_score(spec["rarity"], main, affixes),
        seed=abs(hash(key)) % (2**31 - 1) or 74,
        origin={"day": day, "floor": floor, "pack": pack_name, "source": source, "lore": spec["lore"], "canon_key": key},
        equipped=None,
        favorite=True,
    )


def rarity_index(r: str) -> int:
    return RARITIES.index(r)


def roll_rarity(rng, floor: str = "N") -> str:
    """Roll a rarity at or above `floor`, keeping the relative rates of what remains."""
    lo = rarity_index(floor)
    pool, weights = RARITIES[lo:], RARITY_RATES[lo:]
    return rng.choices(pool, weights=weights)[0]


def _value(key: str, rarity: str, rng) -> int:
    base = AFFIXES[key]["values"][rarity_index(rarity)]
    if AFFIXES[key].get("flat"):
        return base
    return max(1, round(base * rng.uniform(0.85, 1.15)))


def _affix_score(af: dict) -> int:
    idx = rarity_index(af["rarity"])
    if af["key"] in SPECIALS:
        return 60 + idx * 10
    top = AFFIXES[af["key"]]["values"][-1]
    return round(af["value"] / top * 50 + idx * 8)


def item_score(rarity: str, main: dict, affixes: list) -> int:
    main_top = MAIN_VALUES[main["key"]][-1]
    return RARITY_BASE_SCORE[rarity] + round(main["value"] / main_top * 40) + sum(_affix_score(a) for a in affixes)


def generate(rng, rarity: str, *, slot: str | None = None, weapon_pref: str | None = None, attr: str | None = None) -> dict:
    """Return the fields of a new random item (not yet saved)."""
    slot = slot or rng.choices(list(SLOT_WEIGHTS), weights=list(SLOT_WEIGHTS.values()))[0]
    if slot == "weapon" and weapon_pref in BASES["weapon"] and rng.random() < 0.5:
        base = weapon_pref
    else:
        base = rng.choice(BASES[slot])

    main_key = MAIN[slot]
    main_val = MAIN_VALUES[main_key][rarity_index(rarity)]
    main = {"key": main_key, "value": max(1, round(main_val * rng.uniform(0.9, 1.1)))}

    lo, hi = AFFIX_COUNT[rarity]
    count = rng.randint(lo, hi)
    affixes: list[dict] = []
    used: set[str] = set()
    weights = AFFIX_WEIGHTS[slot]
    item_idx = rarity_index(rarity)
    for i in range(count):
        a_rarity = roll_rarity(rng, AFFIX_FLOOR[rarity])
        a_rarity = RARITIES[min(rarity_index(a_rarity), item_idx + 1)]
        if rarity_index(a_rarity) >= 3 and rng.random() < 0.3:
            special = rng.choice([k for k in SPECIALS if k not in used] or [None])
            if special:
                used.add(special)
                affixes.append({"key": special, "value": 1, "rarity": a_rarity})
                continue
        if attr and i == 0:
            key = "attr_exp"
        else:
            choices = [k for k in weights if k not in used or k == "attr_exp"]
            key = rng.choices(choices, weights=[weights[k] for k in choices])[0]
        affix = {"key": key, "value": _value(key, a_rarity, rng), "rarity": a_rarity}
        if key == "attr_exp":
            options = [a for a in ATTR_NAMES if f"attr_exp:{a}" not in used]
            affix["attr"] = attr if attr and f"attr_exp:{attr}" not in used else rng.choice(options or list(ATTR_NAMES))
            used.add(f"attr_exp:{affix['attr']}")
        else:
            used.add(key)
        affixes.append(affix)

    return {
        "slot": slot,
        "base": base,
        "rarity": rarity,
        "name": make_name(rng, base, rarity, affixes),
        "main": main,
        "affixes": affixes,
        "score": item_score(rarity, main, affixes),
        "seed": rng.randint(0, 2**31 - 1),
    }


def make_name(rng, base: str, rarity: str, affixes: list) -> str:
    noun = rng.choice(BASE_NOUNS[base])
    if rarity in PLAIN_ADJ:
        return f"{rng.choice(PLAIN_ADJ[rarity])}{noun}"
    lead = max(affixes, key=lambda a: rarity_index(a["rarity"])) if affixes else None
    if lead is None:
        prefix = "星辉"
    elif lead["key"] in SPECIALS:
        prefix = rng.choice(SPECIALS[lead["key"]]["prefix"])
    elif lead["key"] == "attr_exp":
        prefix = rng.choice(ATTR_PREFIX[lead["attr"]])
    else:
        prefix = rng.choice(AFFIXES[lead["key"]]["prefix"])
    return f"{prefix}·{noun}"


def affix_text(af: dict) -> dict:
    """Display label/desc for an affix or main stat."""
    key = af["key"]
    if key in SPECIALS:
        return {"label": SPECIALS[key]["label"], "desc": SPECIALS[key]["desc"]}
    label = AFFIXES[key]["label"].format(v=af["value"], attr=ATTR_NAMES.get(af.get("attr", ""), ""))
    return {"label": label, "desc": ""}


# --------------------------------------------------------------------------- bonuses


def equipped_items(db: Session) -> list[Item]:
    return db.scalars(select(Item).where(Item.equipped.is_not(None))).all()


def bonuses(items: list[Item]) -> dict:
    """Sum the stats of equipped items and apply the caps."""
    total: dict[str, float] = defaultdict(float)
    attr_exp: dict[str, float] = defaultdict(float)
    flags: set[str] = set()
    for it in items:
        for af in [it.main, *it.affixes]:
            key = af["key"]
            if key in SPECIALS:
                flags.add(key)
            elif key == "attr_exp":
                attr_exp[af["attr"]] += af["value"]
            else:
                total[key] += af["value"]
    out = {k: min(total.get(k, 0), cap) for k, cap in CAPS.items() if k != "attr_exp"}
    out["attr_exp"] = {a: min(attr_exp.get(a, 0), CAPS["attr_exp"]) for a in ATTR_NAMES}
    out["guard"] = "guard" in flags
    out["feather"] = "feather" in flags
    return out


def current_bonuses(db: Session) -> dict:
    return bonuses(equipped_items(db))


def bonus_lines(b: dict) -> list[dict]:
    """Human-readable summary of active bonuses (for the bag / character page)."""
    lines = []
    for key in ["exp_pct", "coin_pct", "explore_pct", "boss_dmg", "crit", "max_hp", "miss_reduce", "fullclear_hp"]:
        if b.get(key):
            lines.append({"key": key, "label": AFFIXES[key]["label"].format(v=round(b[key])), "capped": b[key] >= CAPS[key]})
    for attr, v in b["attr_exp"].items():
        if v:
            lines.append({"key": f"attr_exp:{attr}", "label": f"{ATTR_NAMES[attr]}委托 EXP +{round(v)}%", "capped": v >= CAPS["attr_exp"]})
    for key in SPECIALS:
        if b.get(key):
            lines.append({"key": key, "label": SPECIALS[key]["label"], "desc": SPECIALS[key]["desc"], "capped": False})
    return lines


def default_rng():
    return random.Random()
