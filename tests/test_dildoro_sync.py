"""딜도로 계산 로직 갱신(2026-10-02 ~ 12-26) 반영분 회귀.

    python -m unittest tests.test_dildoro_sync -v

근거 날짜는 각 테스트 이름 옆 docstring에 적었다. 값이 아니라 **규칙**을 고정한다 — 딜 수치는
`runner.snapshot`이 본다. 시뮬은 규칙이 드러나는 데까지만 짧게 돌린다.
"""
from __future__ import annotations

import collections
import unittest

from calculator.buff_manager import BuffManager
from calculator.timeline import CharState, simulate
from runner import spec
from tests.test_max_hp import A, B, make

FRAME = 1 / 60


def run(names, over=None, enemy=None, **config):
    squad = spec.build_squad(names, over or {})
    cfg = spec.build_config(squad, config)
    cfg["rng_mode"] = "expected"
    return simulate(squad, cfg, enemy or {}, verbose=True)


def shots(result, who, skill="기본 공격"):
    return sorted({round(h.t * 60) for h in result.hits if h.caster == who and h.skill_name == skill})


def bursts(result, who):
    return [e.t for e in result.log.burst_log if e.caster == who and "사용" in e.event]


def buff(stat, target, value, *, name="시험", duration=5.0, condition=()):
    return {"type": "buff", "name": name, "trigger": {"timing": ["battle_start"], "condition": list(condition)},
            "target": target, "stat": stat, "fixed_value": value, "polarity": "beneficial",
            "max_stack": 1, "duration": duration}


def atk_manager() -> BuffManager:
    """A 공격력 100, B 공격력 90 — 순위가 버프 하나로 뒤집힌다."""
    bm = make()
    bm.state["base_stats"][A]["atk"], bm.state["base_stats"][B]["atk"] = 100.0, 90.0
    return bm


class BuffTargets(unittest.TestCase):
    def test_conditional_buff_counts_only_while_on(self):
        """11-08 — 꺼져 있는 조건부 공격력 버프는 순위에 세지 않는다."""
        bm = atk_manager()
        bm._activate(buff("atk_pct", "self", 50.0, duration=-1, condition=["during_full_burst"]), B, 0.0)
        self.assertAlmostEqual(bm._effective_atk(B), 90.0)
        bm.state["full_burst"] = True
        self.assertAlmostEqual(bm._effective_atk(B), 135.0)

    def test_retrigger_picks_target_again(self):
        """11-06 — 끝나기 전에 다시 걸려도 그 순간의 1위를 새로 고르고, 이전 1위는 남은 시간만 받는다."""
        bm = atk_manager()
        eff = buff("crit_dmg", "allies_top_atk:1", 10.0)
        got = lambda n, t: bm.get_buffs(n, "__enemy__", t).get("crit_dmg", 0.0)
        bm.tick(0.0); bm._activate(eff, A, 0.0)
        self.assertEqual((got(A, 0.0), got(B, 0.0)), (10.0, 0.0))
        bm._activate(buff("atk_pct", "self", 100.0, name="역전", duration=-1), B, 1.0)
        bm.tick(2.0); bm._activate(eff, A, 2.0)
        self.assertEqual((got(A, 2.0), got(B, 2.0)), (10.0, 10.0))
        bm.tick(5.5)
        self.assertEqual((got(A, 5.5), got(B, 5.5)), (0.0, 10.0))

    def test_same_target_is_not_doubled(self):
        """같은 대상이 다시 뽑히면 갱신이다 — 옛 몫과 새 몫을 두 번 받지 않는다."""
        bm = atk_manager()
        eff = buff("crit_dmg", "allies_top_atk:1", 10.0)
        for t in (0.0, 2.0, 4.0):
            bm.tick(t); bm._activate(eff, A, t)
            self.assertEqual(bm.get_buffs(A, "__enemy__", t).get("crit_dmg"), 10.0)


class FireTiming(unittest.TestCase):
    def test_charge_interval_is_whole_frames(self):
        """10-12 — 누르고 있으면 풀차지마다 쏘는 니케는 차지 시간만큼(남는 프레임 없이) 간격이 난다."""
        r = run(["리타", "크라운", "네온 : 비전 아이"], duration=20)
        ts = shots(r, "네온 : 비전 아이")
        gaps = collections.Counter(b - a for a, b in zip(ts, ts[1:]))
        self.assertEqual(gaps.most_common(1)[0][0], 55)

    def test_empty_clip_reload_has_a_dry_first_cycle(self):
        """10-06 — 클립 RL이 탄창을 비우고 재장전하면 탄이 안 들어오는 사이클이 하나 더 있다."""
        r = run(["센티"], duration=40)
        log = [e.event for e in r.log.reload_log if e.caster == "센티"]
        i = log.index("재장전 시작")
        self.assertEqual(log[i + 1:log.index("재장전 완료")].count("클립 재장전"), 3)

    def test_isabel_burst_lands_late(self):
        """10-15 — 이사벨 버스트 대미지는 시전 2.4초 뒤에 들어간다."""
        r = run(["리타", "크라운", "이사벨"], duration=20)
        t0 = bursts(r, "이사벨")[0]
        hits = [h.t - t0 for h in r.hits if h.caster == "이사벨" and h.skill_name.startswith("소닉 체이서")]
        self.assertTrue(hits)
        self.assertAlmostEqual(min(hits), 2.4, delta=2 * FRAME)

    def test_hongryeon_sinsal_first_shots(self):
        """11-05 — 「만개」 첫 발은 버스트 0.07초 뒤."""
        r = run(["리타", "크라운", "홍련 : 신살"], duration=20)
        t0 = bursts(r, "홍련 : 신살")[0]
        first = min(t / 60 for t in shots(r, "홍련 : 신살") if t / 60 > t0)
        self.assertAlmostEqual(first - t0, 0.07, delta=2 * FRAME)


class Splash(unittest.TestCase):
    def test_only_two_launchers_do_not_splash(self):
        """10-24 — 신데렐라·홍련 : 흑영 일반 공격은 폭발로 번지지 않는다."""
        for name, want in (("신데렐라", False), ("홍련 : 흑영", False), ("앵커", True), ("아니스 : 스타", True)):
            with self.subTest(name):
                self.assertEqual(CharState(spec.build_squad([name], {})[0], 1000.0, "수냉")._splashes, want)


class Layers(unittest.TestCase):
    CHARGE = "burst_charge"

    def charger(self, names, over=None):
        over = over or {}
        squad = spec.build_squad(names, over)
        return [c["name"] for c in squad if spec._is_burst_charge(c.get("control"))]

    def test_burst_charge_carrier(self):
        """11-14 프리카 · 12-17 이사벨과 함께인 아르카나 — 담당은 늘 한 명이다."""
        self.assertEqual(self.charger(["프리카", "크라운", "앨리스"]), ["프리카"])
        self.assertEqual(self.charger(["볼륨", "아르카나", "앨리스"]), [])
        self.assertEqual(self.charger(["프리카", "아르카나", "이사벨"]), ["아르카나"])
        own = {"앨리스": {"control": {"tap_fire": {"rate": 4.0, "window": self.CHARGE}}}}
        self.assertEqual(self.charger(["프리카", "크라운", "앨리스"], own), ["앨리스"])

    def pattern(self, names, who):
        return (spec.build_config(spec.build_squad(names, {}), {}).get("burst_pattern") or {}).get(who)

    def test_save_for_last_only_when_others_can_cover(self):
        """10-02·10-14 — 실제로 3버스트에 서는 니케가 셋 이상일 때만 아낀다."""
        m = "메이든 : 아이스 로즈"
        self.assertEqual(self.pattern(["리타", "크라운", m, "앨리스", "신데렐라"], m), "last")
        self.assertIsNone(self.pattern(["리타", "크라운", m, "앨리스", "나유타"][:4], m))
        # 1버스트가 없으면 라피 : 레드 후드가 1버스트로 선다 → 3버스트는 둘뿐
        self.assertIsNone(self.pattern(["라피 : 레드 후드", "크라운", m, "앨리스"], m))
        self.assertEqual(self.pattern(["리타", "라피 : 레드 후드", "크라운", m, "앨리스"], m), "last")

    def test_last_pattern_fires_once_at_the_end(self):
        m = "메이든 : 아이스 로즈"
        r = run(["리타", "크라운", m, "앨리스", "신데렐라"], duration=60)
        fb = [e.t for e in r.log.burst_log if e.event == "full_burst 시작"]
        used = bursts(r, m)
        self.assertEqual(len(used), 1)
        self.assertGreater(used[0], fb[-2] - 1.0)

    def test_unknown_burst_pattern_is_rejected(self):
        squad = spec.build_squad(["리타", "크라운", "앨리스"], {})
        with self.assertRaises(ValueError):
            simulate(squad, {"burst_pattern": {"앨리스": "맨끝"}, "duration": 5}, {})

    def test_sky_blocks_stun(self):
        """11-19·12-04 — 하이 텐션이 끝나기 전에 풀차지를 쥐어 로우 텐션·기절을 막는다."""
        r = run(["스카이", "크라운", "앨리스"], duration=60)
        self.assertFalse([e for e in r.log.buff_events if e.name == "기력 저하" and e.kind == "activate"])
        self.assertTrue([e for e in r.log.buff_events if e.name == "저항 정신" and 30 < e.t < 45])


if __name__ == "__main__":
    unittest.main()
