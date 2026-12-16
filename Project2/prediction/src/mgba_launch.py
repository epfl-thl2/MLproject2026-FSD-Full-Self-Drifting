"""Launch a separate mGBA process with a Lua startup script, without GUI clicks."""
import os
from pathlib import Path
import subprocess


def launch_script(emulator, rom, script, log):
    emulator, rom, script = (Path(p).resolve() for p in (emulator, rom, script))
    for path in (emulator, rom, script):
        if not path.is_file():
            raise ValueError(f'Launch file not found: {path}')
    startup = None
    if os.name == 'nt':
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = 0
    try:
        help_result = subprocess.run([str(emulator), '--help'], capture_output=True,
                                     timeout=15, startupinfo=startup)
    except subprocess.TimeoutExpired as error:
        raise RuntimeError('mGBA --help timed out; no game was launched') from error
    if b'--script' not in help_result.stdout + help_result.stderr:
        raise ValueError('This mGBA does not support --script; use a compatible Qt development build')
    command = [str(emulator), '--script', str(script), '--scale', '3',
               '-C', 'fullscreen=0',
               '-C', 'pauseOnFocusLost=0', '-C', 'pauseOnMinimize=0',
               '-C', 'autoload=0', '-C', 'autosave=0', str(rom)]
    # Keep the capability probe hidden, but show the actual game window.
    if startup is not None:
        startup.wShowWindow = 5  # SW_SHOW
    return subprocess.Popen(command, cwd=emulator.parent, stdout=log,
                            stderr=subprocess.STDOUT, startupinfo=startup)


def stop_owned_process(process):
    """Only terminate the child returned by this launch, never other mGBA sessions."""
    if process is not None and process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=10)
