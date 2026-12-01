"""Stop requests leave the current match to its player and prevent another queue."""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import textwrap
import unittest
from unittest.mock import Mock, patch

from scripts.live import run_gbl
from tests.test_foe_between_looks import pa


class GracefulStop(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.runner = object.__new__(run_gbl.Runner)
        runner = self.runner
        runner.stop_file = self.root / "stop"
        runner.media = self.root
        runner.serial = "offline"
        runner.adb = "offline-adb"
        runner.team = runner.account = runner.team_key = runner.league = runner.season = runner.standing = None
        runner.cp = 1500
        runner.target = runner.max_battles = 5
        runner.wins = runner.losses = runner.battles = 0
        runner.log = Mock()

    def test_stop_before_match_skips_menu_and_player(self):
        self.runner.request_stop()
        with patch.object(run_gbl.subprocess, "run") as call:
            self.assertFalse(self.runner.menu_input("tap", "20", "30"))
            self.assertIsNone(self.runner.play(start_tap=run_gbl.USE_PARTY))
            self.assertEqual(self.runner.run(), "stop requested")
        call.assert_not_called()

    def test_stop_during_menu_ocr_blocks_the_next_queue(self):
        self.runner.shot = Mock(return_value=None)
        self.runner.read = Mock(side_effect=lambda _: self.runner.request_stop() or [("NEXT BATTLE", .5, .8)])
        self.runner.tap = Mock()
        self.assertEqual(self.runner.run(), "stop requested")
        self.runner.tap.assert_not_called()

    def test_stop_allows_match_result_and_blocks_another_match(self):
        def finish(cmd, **kwargs):
            self.assertIn(str(self.runner.stop_file), cmd)
            if os.name != "nt":
                self.assertTrue(kwargs["start_new_session"])
            self.runner.request_stop()
            payload = dict(result="win", opponents=["swalot"], log=str(self.root / "match.jsonl"))
            return subprocess.CompletedProcess(cmd, 0, json.dumps(payload), "")

        with patch.object(run_gbl.subprocess, "run", side_effect=finish) as call:
            self.assertEqual(self.runner.play(start_tap=run_gbl.USE_PARTY), "win")
            self.assertEqual(self.runner.run(), "stop requested")
        self.assertEqual(call.call_count, 1)
        self.assertEqual((self.runner.battles, self.runner.wins), (1, 1))

    def test_player_startup_checks_the_shared_stop_file(self):
        player = object.__new__(pa.Player)
        player.stop_file = self.runner.stop_file
        self.assertTrue(player.match_start_allowed())
        self.runner.request_stop()
        self.assertFalse(player.match_start_allowed())

    @unittest.skipIf(os.name == "nt", "POSIX terminal group signal")
    def test_terminal_interrupt_reaches_controller_and_leaves_player_running(self):
        scripts = self.root / "scripts" / "live"
        scripts.mkdir(parents=True)
        (scripts / "play_android.py").write_text(textwrap.dedent("""\
            import json, time
            from pathlib import Path
            Path("player-started").touch()
            time.sleep(.6)
            print(json.dumps(dict(result="win", opponents=["swalot"], log="battle.jsonl")))
            """))
        controller = textwrap.dedent("""\
            import signal, sys
            from pathlib import Path
            from scripts.live import run_gbl

            run_gbl.ROOT = Path(sys.argv[1])
            runner = object.__new__(run_gbl.Runner)
            runner.media = run_gbl.ROOT
            runner.stop_file = runner.media / "stop"
            runner.serial = "offline"
            runner.team = runner.account = runner.team_key = runner.league = runner.season = runner.standing = None
            runner.cp = 1500
            runner.wins = runner.losses = runner.battles = 0
            runner.log = lambda *a, **k: None
            signal.signal(signal.SIGINT, runner.request_stop)
            print(runner.play(start_tap=run_gbl.USE_PARTY), runner.run(), runner.battles, flush=True)
            """)
        proc = subprocess.Popen([sys.executable, "-c", controller, str(self.root)],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
        try:
            import time
            deadline = time.monotonic() + 5
            while not (self.root / "player-started").exists() and proc.poll() is None and time.monotonic() < deadline:
                time.sleep(.01)
            self.assertTrue((self.root / "player-started").exists())
            os.killpg(proc.pid, signal.SIGINT)
            output, errors = proc.communicate(timeout=5)
            self.assertEqual(proc.returncode, 0, errors)
            self.assertEqual(output.strip(), "win stop requested 1")
            self.assertTrue(self.runner.stop_file.exists())
        finally:
            if proc.poll() is None:
                proc.kill()
            proc.communicate()


if __name__ == "__main__":
    unittest.main()
