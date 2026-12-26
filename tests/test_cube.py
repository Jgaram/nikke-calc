"""큐브 고유 효과 중 전투 시작 상시가 아닌 것 — 발동·지속·재발동."""
import unittest

from calculator.buff_manager import BuffManager

NAME = "크라운"
BASE_HP = 1000.0


def make(cube: dict) -> BuffManager:
    char = {
        "name": NAME, "level": 200, "breakthrough": 3, "core_enhancement": 7, "affinity": 30,
        "skill_levels": {"1": 10, "2": 10, "3": 10},
        "equipment": {p: {"level": 5, "skills": []} for p in ("머리", "몸통", "팔", "다리")},
        "cube": cube,
        "console": {"common_level": 10, "class_level": 10, "company_level": 10},
        "collection_stage": "SR15",
    }
    state = {"full_burst": False, "hp_pct": {NAME: 100.0}, "hp": {NAME: BASE_HP},
             "base_stats": {NAME: {"hp": BASE_HP, "atk": 1.0, "def": 1.0}}}
    bm = BuffManager([char], state)
    bm.battle_start(0.0)
    bm.tick(0.0)
    return bm


class RelicAssister(unittest.TestCase):
    """「착용자의 체력이 20% 이하일 때 최대 체력 N% ▲ 20초 유지」"""

    def setUp(self):
        self.bm = make({"name": "렐릭 어시스터 큐브", "level": 15})

    def set_hp(self, hp: float, t: float):
        self.bm.tick(t)
        self.bm.state["hp"][NAME] = hp
        self.bm.sync_hp(NAME)

    def max_hp(self) -> float:
        return self.bm.effective_max_hp(NAME)

    def test_only_at_or_below_threshold(self):
        self.assertAlmostEqual(self.max_hp(), 1000.0)
        self.set_hp(201.0, 1.0)
        self.assertAlmostEqual(self.max_hp(), 1000.0)
        self.set_hp(200.0, 2.0)
        self.assertAlmostEqual(self.max_hp(), 1121.4)
        self.assertAlmostEqual(self.bm.state["hp"][NAME], 321.4)   # max_hp_pct = 현재 체력 동반 증가

    def test_expires_and_retriggers(self):
        self.set_hp(200.0, 2.0)
        self.bm.tick(21.9)
        self.assertAlmostEqual(self.max_hp(), 1121.4)
        self.bm.tick(22.1)
        self.assertAlmostEqual(self.max_hp(), 1000.0)
        self.set_hp(100.0, 23.0)
        self.assertAlmostEqual(self.max_hp(), 1121.4)

    def test_level_value(self):
        self.bm = make({"name": "렐릭 어시스터 큐브", "level": 1})
        self.set_hp(200.0, 1.0)
        self.assertAlmostEqual(self.max_hp(), 1060.7)


if __name__ == "__main__":
    unittest.main()
