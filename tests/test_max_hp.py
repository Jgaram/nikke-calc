"""최대 체력 ▲에 딸린 현재 체력 증가 — 최대 체력이 오를 때만, 오른 만큼만.

근거: 공식 공지 「캐릭터 스킬 조정 안내」(2023-01-09) 1항 — 출처와 해석 범위는
docs/DATA_VERIFY.md §최대 체력 ▲와 현재 체력.
"""
import unittest

from calculator.buff_manager import BuffManager

A, B = "크라운", "리타"


def make() -> BuffManager:
    chars = [{
        "name": n, "level": 200, "breakthrough": 3, "core_enhancement": 7, "affinity": 30,
        "skill_levels": {"1": 10, "2": 10, "3": 10},
        "equipment": {p: {"level": 5, "skills": []} for p in ("머리", "몸통", "팔", "다리")},
        "cube": {"name": "공통", "level": 15},
        "console": {"common_level": 10, "class_level": 10, "company_level": 10},
        "collection_stage": "SR15",
    } for n in (A, B)]
    state = {"full_burst": False, "hp_pct": {A: 10.0, B: 10.0}, "hp": {A: 100.0, B: 50.0},
             "base_stats": {A: {"hp": 1000.0, "atk": 1.0, "def": 1.0},
                            B: {"hp": 500.0, "atk": 1.0, "def": 1.0}}}
    return BuffManager(chars, state)


def buff(stat: str, max_stack: int = 1, target: str = "all_allies") -> dict:
    return {"type": "buff", "name": "시험", "trigger": {"timing": ["battle_start"], "condition": []},
            "target": target, "stat": stat, "fixed_value": 10.0, "polarity": "beneficial",
            "max_stack": max_stack, "duration": 5.0}


class CurrentHpGain(unittest.TestCase):
    def setUp(self):
        self.bm = make()

    def hit(self, eff: dict, t: float) -> tuple[float, float]:
        self.bm.tick(t)
        self.bm._activate(eff, A, t)
        return self.hp()

    def hp(self) -> tuple[float, float]:
        return tuple(round(self.bm.state["hp"][n], 6) for n in (A, B))

    def test_refresh_adds_nothing(self):
        eff = buff("max_hp_pct")
        self.assertEqual(self.hit(eff, 0.0), (200.0, 100.0))   # 받는 쪽 기본 체력의 10%
        self.assertEqual(self.hit(eff, 1.0), (200.0, 100.0))
        self.bm.tick(5.5)                                      # 지속시간은 갱신됐다 (1.0 + 5초)
        self.assertAlmostEqual(self.bm.effective_max_hp(A), 1100.0)

    def test_reapply_after_expiry_adds_again(self):
        eff = buff("max_hp_pct")
        self.hit(eff, 0.0)
        self.assertEqual(self.hit(eff, 6.0), (300.0, 150.0))

    def test_stack_adds_only_the_increase(self):
        eff = buff("max_hp_pct", max_stack=2)
        self.assertEqual(self.hit(eff, 0.0), (200.0, 100.0))
        self.assertEqual(self.hit(eff, 1.0), (300.0, 150.0))
        self.assertEqual(self.hit(eff, 2.0), (300.0, 150.0))   # 상한에서 갱신

    def test_caster_based(self):
        eff = buff("hp_caster_based_pct")
        self.assertEqual(self.hit(eff, 0.0), (200.0, 150.0))   # 시전자 기본 체력의 10%
        self.assertEqual(self.hit(eff, 1.0), (200.0, 150.0))

    def test_copy(self):
        eff = buff("hp_copy", target="self") | {"copy_from": "allies_top_hp:1"}
        self.assertEqual(self.hit(eff, 0.0), (200.0, 50.0))    # 원본(A) 기본 체력의 10%
        self.assertEqual(self.hit(eff, 1.0), (200.0, 50.0))    # 유지 중 갱신 — 신 · 퀀시
        self.assertEqual(self.hit(eff, 7.0), (300.0, 50.0))    # 만료 뒤 재발동


if __name__ == "__main__":
    unittest.main()
