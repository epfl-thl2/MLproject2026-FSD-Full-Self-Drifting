import io
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch
from Project2.prediction.src import mgba_launch


class LaunchTests(unittest.TestCase):
    def test_unsupported_script_option_does_not_launch_game(self):
        with tempfile.TemporaryDirectory() as t:
            paths=[Path(t)/n for n in ('mGBA.exe','game.gba','bootstrap.lua')]
            for p in paths: p.touch()
            with patch.object(mgba_launch.subprocess,'run',return_value=Mock(stdout=b'--help',stderr=b'')),patch.object(mgba_launch.subprocess,'Popen') as launch:
                with self.assertRaisesRegex(ValueError,'does not support'): mgba_launch.launch_script(*paths,io.StringIO())
                launch.assert_not_called()

    def test_script_and_rom_with_spaces_are_separate_arguments(self):
        with tempfile.TemporaryDirectory(prefix='road launch ') as t:
            paths=[Path(t)/n for n in ('mGBA.exe','Mario Kart.gba','bootstrap.lua')]
            for p in paths: p.touch()
            with patch.object(mgba_launch.subprocess,'run',return_value=Mock(stdout=b'--script FILE',stderr=b'')),patch.object(mgba_launch.subprocess,'Popen') as launch:
                mgba_launch.launch_script(*paths,io.StringIO())
                command=launch.call_args.args[0]
                self.assertEqual(command[command.index('--script')+1],str(paths[2].resolve()))
                self.assertEqual(command[-1],str(paths[1].resolve()))
                self.assertNotIn('shell',launch.call_args.kwargs)
                self.assertIn('autoload=0',command)

    def test_only_owned_running_process_is_stopped(self):
        process=Mock(); process.poll.return_value=None
        process.wait.side_effect=[subprocess.TimeoutExpired('mGBA',10),0]
        mgba_launch.stop_owned_process(process)
        process.terminate.assert_called_once(); process.kill.assert_called_once()
        stopped=Mock(); stopped.poll.return_value=0
        mgba_launch.stop_owned_process(stopped)
        stopped.terminate.assert_not_called()


if __name__=='__main__': unittest.main()
