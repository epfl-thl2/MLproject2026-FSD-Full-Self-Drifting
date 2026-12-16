"""The public commands must work after moving into task subpackages."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[3]


class EntrypointTests(unittest.TestCase):
    def test_driving_help_from_outside_repository(self):
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run(
                [sys.executable, str(ROOT / 'Project2/prediction/control/launch_road.py'), '--help'],
                cwd=directory, capture_output=True, text=True, timeout=60,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('--laps', result.stdout)

    def test_collection_package_entrypoint(self):
        result = subprocess.run(
            [sys.executable, '-m', 'Project2.prediction.collection.collect_branches', '--help'],
            cwd=ROOT, capture_output=True, text=True, timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('--prepare-only', result.stdout)


if __name__ == '__main__':
    unittest.main()
