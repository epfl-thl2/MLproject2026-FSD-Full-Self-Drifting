"""Input authorization and foreground-query latency regressions."""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] /
                       "Project2" / "SupervisedLearning"))
from src import common, collect

a = common.automatic


class InputAccessTests(unittest.TestCase):
    def test_denial_aborts_before_model_or_bridge(self):
        services = mock.Mock()
        services.CGPreflightListenEventAccess.return_value = False
        services.AXIsProcessTrusted.return_value = False
        with mock.patch.object(a.platform, "system", return_value="Darwin"), \
                mock.patch.object(a.ctypes, "CDLL", return_value=services), \
                mock.patch.object(collect.model, "load_checkpoint") as model, \
                mock.patch.object(common, "open_bridge") as bridge:
            args = collect.build_parser().parse_args([
                "--mode", "racing", "--checkpoint", "unused.pt"])
            with self.assertRaisesRegex(RuntimeError, "KEYBOARD ACCESS REQUIRED"):
                collect.collect(args)
            model.assert_not_called()
            bridge.assert_not_called()

    def test_granted_input_monitoring_passes(self):
        services = mock.Mock()
        services.CGPreflightListenEventAccess.return_value = True
        with mock.patch.object(a.platform, "system", return_value="Darwin"), \
                mock.patch.object(a.ctypes, "CDLL", return_value=services):
            a.require_operator_input_access()

    def test_windows_does_not_load_macos_framework(self):
        with mock.patch.object(a.platform, "system", return_value="Windows"), \
                mock.patch.object(a.ctypes, "CDLL") as loader:
            a.require_operator_input_access()
            loader.assert_not_called()

    def test_unknown_foreground_is_cached_between_key_polls(self):
        with mock.patch.object(a.platform, "system", return_value="Darwin"), \
                mock.patch.object(a, "_FRONTMOST_CACHE", (100.0, None)), \
                mock.patch.object(a.time, "monotonic", return_value=100.05), \
                mock.patch.object(a.subprocess, "run") as query:
            for _ in range(7):
                self.assertIsNone(a.frontmost_app_bundle())
            query.assert_not_called()


if __name__ == "__main__":
    unittest.main()
