"""`scraper/profile_fetch.py`의 변환 규칙 — 네트워크·로그인 세션 없이 확인할 수 있는 것만."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scraper"))

import profile_fetch  # noqa: E402


class UnsyncedTest(unittest.TestCase):
    def test_manually_leveled_is_unsynced(self):
        """이슈 #12 — 소대 밖에서 손으로 올린 Lv 2~20도 소대 밖이다."""
        for lv in (1, 2, 20, 423):
            self.assertTrue(profile_fetch._unsynced({"lv": lv}, 424), lv)
        for lv in (424, 425):
            self.assertFalse(profile_fetch._unsynced({"lv": lv}, 424), lv)

    def test_falls_back_without_synchro_level(self):
        for missing in (None, 0):
            self.assertTrue(profile_fetch._unsynced({"lv": 1}, missing))
            self.assertFalse(profile_fetch._unsynced({"lv": 2}, missing))


if __name__ == "__main__":
    unittest.main()
