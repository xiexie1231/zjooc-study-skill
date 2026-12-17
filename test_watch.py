import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).parent / "skills/zjooc-study/scripts"))
import watch


class VideoTests(unittest.TestCase):
    def setUp(self):
        delay = patch.object(watch.time, "sleep")
        self.sleep = delay.start()
        self.addCleanup(delay.stop)

    def monitor(self, states, credits):
        record = Mock(side_effect=credits)
        with patch.object(watch, "state", side_effect=states):
            watch.monitor(Mock(), record, 0, 60)
        return record.call_count

    def test_auto_advance_rechecks_original(self):
        first = ["a", 55, 60, False, False]
        second = ["b", 0, 90, True, False]
        self.assertEqual(self.monitor([first, first, second], [(55, 60), (60, 60)]), 2)

    def test_uncredited_end_stops(self):
        end = ["a", 60, 60, True, True]
        with self.assertRaisesRegex(RuntimeError, "未记满"):
            self.monitor([end, end], [(59, 60), (59, 60)])

    def test_stall_stops(self):
        still = ["a", 25, 60, False, False]
        with self.assertRaisesRegex(RuntimeError, "停滞"):
            self.monitor([still] * 3, [])

    def test_verification_stops(self):
        with self.assertRaisesRegex(RuntimeError, "验证"):
            watch.state(Mock(return_value={"result": "gate"}))

    def test_resume_across_pages(self):
        args = SimpleNamespace(player="p", records="r", first=1, last=2)
        entries = [("1.1 视频 甲", "e1"), ("1.2 视频 乙", "e2")]
        pages = [[["甲", "00:01:00", "00:01:00"]], [["乙", "00:00:00", "00:01:00"]]]
        call = Mock()
        end = ["b", 60, 60, True, True]
        with patch.object(watch, "catalog", return_value=entries), \
             patch.object(watch, "read_page", side_effect=pages + pages + [[["乙", "00:01:00", "00:01:00"]]]), \
             patch.object(watch, "state", return_value=end):
            watch.study(call, args, "")
        clicks = [c.args for c in call.call_args_list if c.args[0] == "click"]
        self.assertEqual(clicks, [("click", "@e2")])

    def test_wrong_title_never_clicks(self):
        args = SimpleNamespace(player="p", records="r", first=1, last=1)
        call = Mock()
        with patch.object(watch, "catalog", return_value=[("1.1 甲", "e1")]), \
             patch.object(watch, "read_page", return_value=[["乙", "00:00:00", "00:01:00"]]), \
             self.assertRaisesRegex(RuntimeError, "标题"):
            watch.study(call, args, "")
        self.assertFalse(any(c.args[0] == "click" for c in call.call_args_list))


if __name__ == "__main__":
    unittest.main()
