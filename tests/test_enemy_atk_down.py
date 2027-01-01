"""적에게 걸린 「공격력 ▼」는 아군이 주는 대미지를 깎지 않는다.

적 공격력은 보스 → 니케 피해에만 쓰인다. 노아 `때려볼래? 2` · 프리바티 `타겟 지정` 등.
"""
import unittest

from tests.test_max_hp import A, B, make


def atk_down(target: str, duration: float) -> dict:
    return {"type": "debuff", "name": "시험", "trigger": {"timing": ["battle_start"], "condition": []},
            "target": target, "stat": "atk_pct", "fixed_value": -20.0,
            "polarity": "harmful", "max_stack": 1, "duration": duration}


class EnemyAtkDown(unittest.TestCase):
    def atk_pct(self, target: str, duration: float) -> dict:
        bm = make()
        base = {n: bm.get_buffs(n, "__enemy__", 0.0)["atk_pct"] for n in (A, B)}
        bm._activate(atk_down(target, duration), A, 0.0)
        return {n: round(bm.get_buffs(n, "__enemy__", 1.0)["atk_pct"] - base[n], 6) for n in (A, B)}

    def test_enemy_debuff_does_not_reach_shooters(self):
        for duration in (10.0, -1):   # 시한부 · 영구 — 집계 경로(조회 시점 평가 · 미리 접은 계획)가 갈린다
            with self.subTest(duration=duration):
                self.assertEqual(self.atk_pct("all_enemies", duration), {A: 0.0, B: 0.0})

    def test_ally_debuff_still_applies(self):
        for duration in (10.0, -1):
            with self.subTest(duration=duration):
                self.assertEqual(self.atk_pct("self", duration), {A: -20.0, B: 0.0})


if __name__ == "__main__":
    unittest.main()
