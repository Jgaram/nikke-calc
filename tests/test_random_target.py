"""무작위 대상은 버프마다 한 번만 정한다 — 유지되는 동안 조회할 때마다 다시 뽑지 않는다.

릴리 `정밀 조정`·`최고의 엔지니어! 3`: 「무작위 아군 1기에게 시전자 기준 공격력 ▲ [N초 유지]」.
"""
import random
import unittest

from tests.test_max_hp import A, B, make

C = "앨리스"


class RandomTarget(unittest.TestCase):
    def test_target_is_kept_until_expiry(self):
        bm = make()
        bm.squad_names.append(C)
        bm.state["base_stats"][A]["atk"] = 1000.0
        bm.state["base_stats"][C] = {"hp": 1.0, "atk": 1.0, "def": 1.0}
        eff = {"type": "buff", "name": "시험", "trigger": {"timing": ["battle_start"], "condition": []},
               "target": "allies_random:1", "stat": "atk_caster_based_pct", "fixed_value": 40.0,
               "polarity": "beneficial", "max_stack": 1, "duration": 10.0}
        random.seed(1)
        bm._activate(eff, A, 0.0)
        seen = set()
        for i in range(20):
            bm._invalidate_buffs_cache()   # 다른 버프가 걸리고 풀릴 때마다 일어나는 일
            seen.add(tuple(n for n in (B, C) if bm.get_buffs(n, "__enemy__", i * 0.4).get("atk_flat")))
        self.assertEqual(len(seen), 1, seen)
        self.assertEqual(len(next(iter(seen))), 1)


if __name__ == "__main__":
    unittest.main()
