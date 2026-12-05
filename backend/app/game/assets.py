"""Static pixel-art asset mappings under /sprites/aincrad/."""

CHARACTER_SPRITES = {
    "agil": "/sprites/aincrad/agil.png",
    "argo": "/sprites/aincrad/argo.png",
    "asuna": "/sprites/aincrad/asuna.png",
    "diavel": "/sprites/aincrad/diavel.png",
    "kirito": "/sprites/aincrad/kirito.png",
    "klein": "/sprites/aincrad/klein.png",
    "leone": "/sprites/aincrad/leone.png",
    "lisbeth": "/sprites/aincrad/lisbeth.png",
    "silica": "/sprites/aincrad/silica.png",
    "yui": "/sprites/aincrad/yui.png",
}

BOSS_SPRITES = {
    1: "/sprites/aincrad/bosses/illfang.png",
    2: "/sprites/aincrad/bosses/asterius.png",
    3: "/sprites/aincrad/bosses/nerius.png",
    4: "/sprites/aincrad/bosses/wiezge.png",
    5: "/sprites/aincrad/bosses/fuscus.png",
    6: "/sprites/aincrad/bosses/sylcius.png",
    7: "/sprites/aincrad/bosses/baltor.png",
    8: "/sprites/aincrad/bosses/urd.png",
    35: "/sprites/aincrad/bosses/floor-35-drunken-ape.png",
    46: "/sprites/aincrad/bosses/floor-46-giant-ant.png",
    55: "/sprites/aincrad/bosses/floor-55-white-dragon.png",
    74: "/sprites/aincrad/bosses/gleam-eyes.png",
    75: "/sprites/aincrad/bosses/skull-reaper.png",
}

FLOOR_MONSTERS = {
    1: [
        {"name": "狂躁山猪", "sprite": "/sprites/aincrad/monsters/frenzy-boar.png"},
        {"name": "废墟狗头人突击兵", "sprite": "/sprites/aincrad/monsters/ruin-kobold.png"},
    ],
    2: [{"name": "风黄蜂", "sprite": "/sprites/aincrad/monsters/wind-wasp.png"}],
    3: [
        {"name": "咆哮狼", "sprite": "/sprites/aincrad/monsters/howling-wolf.png"},
        {"name": "灌木丛蜘蛛", "sprite": "/sprites/aincrad/monsters/thicket-spider.png"},
    ],
    4: [{"name": "浅水钳蟹", "sprite": "/sprites/aincrad/monsters/shallows-crab.png"}],
    5: [{"name": "小型魔像", "sprite": "/sprites/aincrad/monsters/lesser-stone-golem.png"}],
    6: [{"name": "贪欲史莱姆", "sprite": "/sprites/aincrad/monsters/covetous-ooze.png"}],
    7: [{"name": "维鲁提亚枪甲虫", "sprite": "/sprites/aincrad/monsters/virutia-lance-beetle.png"}],
    8: [{"name": "暴风野犬", "sprite": "/sprites/aincrad/monsters/storm-hound.png"}],
    55: [{"name": "霜之骸骨", "sprite": "/sprites/aincrad/monsters/floor-55-frost-skeleton.png"}],
    74: [
        {"name": "蜥蜴人领主", "sprite": "/sprites/aincrad/monsters/floor-74-lizardman-lord.png"},
        {"name": "恶魔奴仆", "sprite": "/sprites/aincrad/monsters/floor-74-demonic-servant.png"},
    ],
}

FLOOR_SCENES = {
    1: "/sprites/aincrad/scenes/tolbana-fountain.webp",
    2: "/sprites/aincrad/scenes/urbus-basin.webp",
    3: "/sprites/aincrad/scenes/mistwood.webp",
    4: "/sprites/aincrad/scenes/rovia-canals.webp",
    5: "/sprites/aincrad/scenes/karuruein-ruins.webp",
    6: "/sprites/aincrad/scenes/stachion-grid-quarter.webp",
    7: "/sprites/aincrad/scenes/floor-07-painted-tower.webp",
    8: "/sprites/aincrad/scenes/floor-08-frost-altar.webp",
    22: "/sprites/aincrad/scenes/lakeside-log-cabin.webp",
    35: "/sprites/aincrad/scenes/floor-35-lost-forest.webp",
    46: "/sprites/aincrad/scenes/floor-46-ant-valley.webp",
    48: "/sprites/aincrad/scenes/lindarth-smithy.webp",
    50: "/sprites/aincrad/scenes/agil-shop.webp",
    55: "/sprites/aincrad/scenes/floor-55-western-snow-mountain.webp",
    61: "/sprites/aincrad/scenes/floor-61-selm-burg.webp",
    74: "/sprites/aincrad/scenes/floor-74-sandstone-corridor.webp",
    75: "/sprites/aincrad/scenes/floor-75-obsidian-corridor.webp",
}

# Each theme lists its floors, scene file stem, monster name, and monster file stem.
# Dedicated floor scenes and monsters take priority independently.
_THEMED_FLOORS = (
    (
        (9, 14, 22, 35, 47, 62, 79, 87, 98),
        "shared-forest-trail", "藤甲兽", "shared-vineback",
    ),
    (
        (10, 11, 28, 43, 51, 60, 72, 96),
        "shared-ridge-gate", "岩羽兽", "shared-cragwing",
    ),
    (
        (16, 61, 66, 71, 89),
        "shared-tidal-channel", "潮壳兽", "shared-tideshell",
    ),
    (
        (15, 38, 45, 56, 57),
        "shared-marsh", "泥沼团", "shared-mudling",
    ),
    (
        (13, 23, 48, 52, 73),
        "shared-lava-forge", "火石偶", "shared-ember-golem",
    ),
    (
        (55, 59),
        "shared-frozen-shore", "冰壳虫", "shared-ice-shell",
    ),
    (
        (24, 32, 33, 46, 74),
        "shared-limestone-shaft", "洞晶节虫", "shared-crystal-crawler",
    ),
    (
        (
            12, 20, 21, 42, 50, 54, 58, 63, 65, 75, 76, 78, 80, 81,
            82, 84, 85, 86, 90, 91, 92, 93, 94, 97, 100,
        ),
        "shared-tower-hall", "巡廊铠卫", "shared-hall-sentry",
    ),
    (
        (19, 27, 34, 36, 37, 70, 77, 95),
        "shared-archive", "纸页灵", "shared-page-spirit",
    ),
    (
        (29, 44, 49, 64, 67),
        "shared-caravan-court", "拟态行囊", "shared-satchel-mimic",
    ),
    (
        (18, 26, 39, 41, 68, 83, 88),
        "shared-sandstone-arena", "砂壳蜥", "shared-sandscale",
    ),
    (
        (17, 25, 30, 31, 40, 53, 69, 99),
        "shared-geometric-gallery", "棱镜灵", "shared-prism-wisp",
    ),
)

_THEMED_SCENES = {
    floor: f"/sprites/aincrad/scenes/{scene}.webp"
    for floors, scene, _, _ in _THEMED_FLOORS
    for floor in floors
}
_THEMED_MONSTERS = {
    floor: {"name": name, "sprite": f"/sprites/aincrad/monsters/{monster}.png"}
    for floors, _, name, monster in _THEMED_FLOORS
    for floor in floors
}

CHAPTER_SCENES = {
    "prologue": "/sprites/aincrad/scenes/town-of-beginnings.webp",
    "revive_1": "/sprites/aincrad/scenes/town-of-beginnings.webp",
    "dual_blades_awakening": "/sprites/aincrad/scenes/floor-74-blue-flame-chamber.webp",
    "epilogue": "/sprites/aincrad/scenes/town-of-beginnings.webp",
    "f1_start": "/sprites/aincrad/scenes/tolbana-fountain.webp",
    "f1_mid": "/sprites/aincrad/scenes/floor-01-labyrinth-tower.webp",
    "f1_gate": "/sprites/aincrad/scenes/floor-01-labyrinth-tower.webp",
    "f1_clear": "/sprites/aincrad/scenes/floor-01-labyrinth-tower.webp",
    "f22_mid": "/sprites/aincrad/scenes/floor-22-fishing-lake.webp",
    "f55_gate": "/sprites/aincrad/scenes/floor-55-white-dragon-shaft.webp",
    "f74_gate": "/sprites/aincrad/scenes/floor-74-blue-flame-chamber.webp",
    "f74_clear": "/sprites/aincrad/scenes/floor-74-blue-flame-chamber.webp",
    "f75_start": "/sprites/aincrad/scenes/floor-75-colinia-plaza.webp",
}

CHAPTER_CAMEOS = {
    "f1_start": {"key": "diavel", "name": "迪亚贝尔", "role": "第 1 层攻略队长", "avatar": CHARACTER_SPRITES["diavel"]},
    "f1_gate": {"key": "diavel", "name": "迪亚贝尔", "role": "第 1 层攻略队长", "avatar": CHARACTER_SPRITES["diavel"]},
    "f1_clear": {"key": "asuna", "name": "亚丝娜", "role": "细剑使 · 初遇的战友", "avatar": CHARACTER_SPRITES["asuna"]},
    "f2_start": {"key": "argo", "name": "「鼠」阿尔戈", "role": "前线情报商", "avatar": CHARACTER_SPRITES["argo"]},
    "f2_clear": {"key": "klein", "name": "克莱因", "role": "风林火山会长", "avatar": CHARACTER_SPRITES["klein"]},
    "f10_start": {"key": "klein", "name": "克莱因", "role": "风林火山会长", "avatar": CHARACTER_SPRITES["klein"]},
    "f22_start": {"key": "yui", "name": "结衣", "role": "湖畔木屋的少女", "avatar": CHARACTER_SPRITES["yui"]},
    "f22_clear": {"key": "yui", "name": "结衣", "role": "湖畔木屋的少女", "avatar": CHARACTER_SPRITES["yui"]},
    "f35_start": {"key": "silica", "name": "西莉卡与毕娜", "role": "驯兽师", "avatar": CHARACTER_SPRITES["silica"]},
    "f35_clear": {"key": "silica", "name": "西莉卡与毕娜", "role": "驯兽师", "avatar": CHARACTER_SPRITES["silica"]},
    "f47_clear": {"key": "silica", "name": "西莉卡与毕娜", "role": "驯兽师", "avatar": CHARACTER_SPRITES["silica"]},
    "f48_start": {"key": "lisbeth", "name": "莉兹贝特", "role": "琳达司武器铺 · 锻冶师", "avatar": CHARACTER_SPRITES["lisbeth"]},
    "f50_start": {"key": "agil", "name": "艾基尔", "role": "艾基尔商会 · 巨斧战士", "avatar": CHARACTER_SPRITES["agil"]},
    "f55_mid": {"key": "lisbeth", "name": "莉兹贝特", "role": "琳达司武器铺 · 锻冶师", "avatar": CHARACTER_SPRITES["lisbeth"]},
    "f59_start": {"key": "asuna", "name": "亚丝娜", "role": "血盟骑士团副团长", "avatar": CHARACTER_SPRITES["asuna"]},
    "f74_gate": {"key": "kirito", "name": "黑衣剑士", "role": "独特技能「二刀流」", "avatar": CHARACTER_SPRITES["kirito"]},
    "f75_gate": {"key": "asuna", "name": "亚丝娜", "role": "「闪光」", "avatar": CHARACTER_SPRITES["asuna"]},
    "dual_blades_awakening": {"key": "kirito", "name": "黑衣剑士", "role": "二刀流觉醒", "avatar": CHARACTER_SPRITES["kirito"]},
    "epilogue": {"key": "asuna", "name": "亚丝娜", "role": "并肩至终焉的伙伴", "avatar": CHARACTER_SPRITES["asuna"]},
}


def character_sprite(key: str) -> str | None:
    return CHARACTER_SPRITES.get(key)


def boss_sprite(floor: int) -> str | None:
    return BOSS_SPRITES.get(floor)


def floor_scene(floor: int, exploration: float = 0.0, boss_active: bool = False) -> str | None:
    if floor == 1 and (exploration >= 50 or boss_active):
        return "/sprites/aincrad/scenes/floor-01-labyrinth-tower.webp"
    if floor == 22 and exploration >= 50 and not boss_active:
        return "/sprites/aincrad/scenes/floor-22-fishing-lake.webp"
    if floor == 55 and boss_active:
        return "/sprites/aincrad/scenes/floor-55-white-dragon-shaft.webp"
    if floor == 74 and boss_active:
        return "/sprites/aincrad/scenes/floor-74-blue-flame-chamber.webp"
    return FLOOR_SCENES.get(floor) or _THEMED_SCENES.get(floor)


def chapter_scene(key: str, floor: int) -> str | None:
    return CHAPTER_SCENES.get(key) or floor_scene(floor)


def floor_monster(floor: int, exploration: float = 0.0) -> dict | None:
    pool = FLOOR_MONSTERS.get(floor)
    if not pool:
        return _THEMED_MONSTERS.get(floor)
    if len(pool) == 1:
        return pool[0]
    return pool[1] if exploration >= 50 else pool[0]
