"""회복량 증감 — 주는 쪽(`outgoing_heal_pct`)과 받는 쪽(`heal_received_pct`)의 배율."""
import unittest

from calculator.buff_manager import BuffManager

A, B = "크라운", "리타"


def make(cube: str) -> BuffManager:
    chars = [{
        "name": n, "level": 200, "breakthrough": 3, "core_enhancement": 7, "affinity": 30,
        "skill_levels": {"1": 10, "2": 10, "3": 10},
        "equipment": {p: {"level": 5, "skills": []} for p in ("머리", "몸통", "팔", "다리")},
        "cube": {"name": cube if n == A else "공통", "level": 15},
        "console": {"common_level": 10, "class_level": 10, "company_level": 10},
        "collection_stage": "SR15",
    } for n in (A, B)]
    state = {"full_burst": False, "hp_pct": {A: 100.0, B: 100.0}, "hp": {A: 1000.0, B: 1000.0},
             "base_stats": {n: {"hp": 1000.0, "atk": 1.0, "def": 1.0} for n in (A, B)}}
    bm = BuffManager(chars, state)
    bm.battle_start(0.0)
    bm.tick(0.0)
    return bm


def buff(stat: str, val: float) -> dict:
    return {"type": "buff", "name": f"시험:{stat}", "trigger": {"timing": ["battle_start"], "condition": []},
            "target": "self", "stat": stat, "fixed_value": val, "polarity": "beneficial", "duration": None}


class HealMult(unittest.TestCase):
    def test_healing_cube_is_for_the_wearer_only(self):
        self.assertEqual(make("공통").outgoing_heal_mult(A, 0.0), 1.0)
        bm = make("렐릭 힐링 큐브")
        self.assertAlmostEqual(bm.outgoing_heal_mult(A, 0.0), 1.1616)
        self.assertEqual(bm.outgoing_heal_mult(B, 0.0), 1.0)

    def test_does_not_leak_into_received(self):
        bm = make("공통")
        base = bm.heal_received_mult(A, 0.0)
        bm._activate(buff("outgoing_heal_pct", 30.0), A, 0.0)
        self.assertAlmostEqual(bm.outgoing_heal_mult(A, 0.0), 1.3)
        self.assertEqual(bm.heal_received_mult(A, 0.0), base)

    def test_never_negative(self):
        bm = make("공통")
        bm._activate(buff("outgoing_heal_pct", -130.0), A, 0.0)
        self.assertEqual(bm.outgoing_heal_mult(A, 0.0), 0.0)


if __name__ == "__main__":
    unittest.main()
