"""All game numbers in one place. Tune here."""

import math

MAX_HP = 100

EXP_BY_DIFFICULTY = {1: 10, 2: 20, 3: 40}
PROF_BY_DIFFICULTY = {1: 10, 2: 10, 3: 15}
ATTR_BY_DIFFICULTY = {1: 1, 2: 2, 3: 3}

FULL_CLEAR_EXP = 20
FULL_CLEAR_HP = 10

# 柯尔 (Col): spent in Agil's trading post; salvaging equipment also yields Col.
COINS_BY_DIFFICULTY = {1: 5, 2: 10, 3: 20}
FULL_CLEAR_COINS = 20
BOSS_COINS_PER_FLOOR = 50
EARLY_HOUR = 6  # check-ins between the day start and this hour count as "early"

PROF_MAX = 1000
SKILL_TIERS = [100, 300, 500, 700, 1000]
SKILL_RANKS = ["初学", "习剑", "熟稔", "精湛", "剑豪", "极意"]  # index = tiers unlocked

# Proficiency decays only after a long break, and slowly.
DECAY_AFTER_DAYS = {"daily": 7, "avoid": 7, "weekly": 14}
DECAY_PER_DAY = 5

REVIVE_HP = 50
# Gentle start: every check-in heals a little, and new players are not hurt by missed quests at first.
CHECKIN_HP = 2
GRACE_DAYS = 14
DEFAULT_DIFFICULTY = "gentle"
REVIVE_QUEST_DAYS = 3
REVIVE_BONUS_EXP = 100

DIFFICULTY_PRESETS = {
    "gentle": {"label": "温和", "miss_hp": 5, "daily_cap": 20, "death_exp_pct": 0.05},
    "standard": {"label": "标准", "miss_hp": 10, "daily_cap": 30, "death_exp_pct": 0.10},
    "hardcore": {"label": "死斗", "miss_hp": 15, "daily_cap": 50, "death_exp_pct": 0.20},
}

DAMAGE_SCALE = 10  # boss damage = EXP x this x multipliers
BASE_CRIT = 0.10
CRIT_PER_TIER = 0.04
DAMAGE_PER_TIER = 0.10


def exp_to_next(level: int) -> int:
    return round(100 * level**1.5)


def level_info(total_exp: int) -> tuple[int, int, int]:
    """Return (level, exp into current level, exp needed for next level)."""
    level, remaining = 1, max(0, total_exp)
    while remaining >= exp_to_next(level):
        remaining -= exp_to_next(level)
        level += 1
    return level, remaining, exp_to_next(level)


def level_floor_exp(level: int) -> int:
    """Total EXP at which `level` starts."""
    return sum(exp_to_next(n) for n in range(1, level))


def exploration_gain(exp: int) -> float:
    return exp / 10  # % of the floor's labyrinth


def boss_max_hp(floor: int) -> int:
    return 6000 + 80 * (floor - 1)


def skill_tier(proficiency: int) -> int:
    return sum(1 for t in SKILL_TIERS if proficiency >= t)


def next_tier_at(proficiency: int) -> int | None:
    for t in SKILL_TIERS:
        if proficiency < t:
            return t
    return None


def death_exp_penalty(total_exp: int, difficulty: str) -> int:
    """Lose a share of the current level's span, never dropping a level."""
    level, into, needed = level_info(total_exp)
    pct = DIFFICULTY_PRESETS.get(difficulty, DIFFICULTY_PRESETS["standard"])["death_exp_pct"]
    return min(into, math.ceil(needed * pct))
