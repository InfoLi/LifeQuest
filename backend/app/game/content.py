"""艾恩葛朗特世界设定：武器与剑技、100 层楼层与守关领主、公会委托预设。"""

import json
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"

WEAPONS = {
    "one_handed": {
        "name": "单手直剑",
        "role": "单手剑士",
        "icon": "sword",
        "moves": ["斜斩", "音速冲击", "水平四方斩", "夺命击", "新星升天"],
    },
    "rapier": {
        "name": "细剑",
        "role": "细剑使",
        "icon": "rapier",
        "moves": ["线性攻击", "平行刺击", "闪光穿刺", "星屑飞溅", "圣母圣咏"],
    },
    "two_handed": {
        "name": "双手巨剑",
        "role": "重剑士",
        "icon": "greatsword",
        "moves": ["雪崩", "旋风斩", "爆裂重击", "崩山裂斩", "灾厄陨落"],
    },
    "katana": {
        "name": "太刀",
        "role": "太刀使",
        "icon": "katana",
        "moves": ["辻风", "绯扇", "散华", "浮舟", "绝空"],
    },
    "spear": {
        "name": "长枪",
        "role": "长枪使",
        "icon": "spear",
        "moves": ["迅刺", "双翼旋风", "螺旋突进", "疾风穿云", "苍穹贯星"],
    },
    "sword_shield": {
        "name": "单手剑盾",
        "role": "圣盾剑士",
        "icon": "shield",
        "moves": ["重盾猛击", "铁壁反击", "十字圣剑", "神圣壁垒", "天命裁决"],
    },
}

ATTRIBUTES = {
    "STR": {"name": "力量", "hint": "体魄锤炼、运动、高强度行动"},
    "AGI": {"name": "敏捷", "hint": "作息执行、早起、高效推进"},
    "INT": {"name": "智力", "hint": "阅读研习、思考、技艺精进"},
    "VIT": {"name": "体质", "hint": "饮食节律、睡眠、精力养护"},
    "SPR": {"name": "精神", "hint": "专注定力、冥想、心魔克制"},
}

KINDS = {
    "daily": "日常委托",
    "weekly": "周常委托",
    "todo": "支线委托",
    "avoid": "戒律委托",
}

FLOORS: dict[int, dict] = {
    int(k): v for k, v in json.loads((DATA_DIR / "floors.json").read_text(encoding="utf-8")).items()
}

QUEST_TEMPLATES = [
    {
        "name": "托尔巴纳破晓晨训",
        "kind": "daily",
        "difficulty": 2,
        "attribute": "AGI",
        "description": "按时早起整备出发，抢在第一缕晨光前开启当日行动。",
    },
    {
        "name": "大图书馆古籍研读",
        "kind": "daily",
        "difficulty": 2,
        "attribute": "INT",
        "description": "专注阅读或钻研专业课题至少 30 分钟。",
    },
    {
        "name": "安全区篝火冥思",
        "kind": "daily",
        "difficulty": 1,
        "attribute": "SPR",
        "description": "静心冥想或复盘当日得失 10 分钟，稳固心神。",
    },
    {
        "name": "前线剑技挥剑百回",
        "kind": "weekly",
        "weekly_target": 3,
        "difficulty": 2,
        "attribute": "STR",
        "description": "完成一次完整运动或力量训练。",
    },
    {
        "name": "午夜迷宫禁行令",
        "kind": "avoid",
        "difficulty": 2,
        "attribute": "VIT",
        "description": "零点前入睡休整，不在深夜透支体力。",
    },
    {
        "name": "幻惑魔眼抵抗试炼",
        "kind": "avoid",
        "difficulty": 2,
        "attribute": "SPR",
        "description": "克制无意义的刷屏与游荡，守住专注时段。",
    },
    {
        "name": "迷雾森林药草采集",
        "kind": "todo",
        "difficulty": 1,
        "attribute": "VIT",
        "description": "出门散步透风或采购生活物资。",
    },
    {
        "name": "琳达斯铁匠铺晶矿委托",
        "kind": "todo",
        "difficulty": 3,
        "attribute": "STR",
        "description": "集中火力攻克一件积压已久的高难度事项。",
    },
    {
        "name": "黑铁宫文书整编",
        "kind": "todo",
        "difficulty": 2,
        "attribute": "AGI",
        "description": "清理积压消息、账单与桌面杂物。",
    },
]


def floor_for(floor: int) -> dict:
    info = FLOORS.get(floor)
    if info:
        return info
    return {
        "region": f"艾恩葛朗特 · 第 {floor} 层",
        "boss": f"第 {floor} 层守关领主",
        "desc": f"盘踞在第 {floor} 层迷宫塔顶端的强悍领主。",
        "arc": "苍穹篇",
        "dungeon": f"第 {floor} 层迷宫区",
        "title": f"第{floor}层突破者",
        "tagline": f"第 {floor} 层前线",
        "boss_intro": f"推开第 {floor} 层王座厅巨门，守关领主已拔刃相向。",
        "boss_defeat": f"第 {floor} 层守关领主化作漫天光粒消散，通往上层的转移门亮起蓝光。",
        "habit": "",
        "habit_line": "",
        "daily_hint": "",
        "hp": 6000 + 80 * (floor - 1),
    }


def boss_for(floor: int) -> dict:
    info = floor_for(floor)
    return {
        "name": info["boss"],
        "desc": info["desc"],
        "region": info["region"],
        "arc": info.get("arc", ""),
        "dungeon": info.get("dungeon", ""),
        "title": info.get("title", f"第{floor}层突破者"),
        "tagline": info.get("tagline", ""),
        "boss_intro": info.get("boss_intro", info["desc"]),
        "boss_defeat": info.get("boss_defeat", ""),
        "habit": info.get("habit", ""),
        "habit_line": info.get("habit_line", ""),
        "daily_hint": info.get("daily_hint", ""),
    }


def move_for(weapon: str, tier: int) -> str:
    if tier <= 0:
        return "普通斩击"
    moves = WEAPONS.get(weapon, WEAPONS["one_handed"])["moves"]
    return moves[min(tier, len(moves)) - 1]
