# Audio output and player guidance

Run the commands on this page from the repository root. The root scripts call [Project2/audio_output.py](Project2/audio_output.py) and [Project2/in_game_audio_demo.py](Project2/in_game_audio_demo.py). For a fresh checkout, follow the [installation steps](README.md#4-run-the-submission).

## Offline checks

```powershell
python audio_output.py --self-test
python in_game_audio_demo.py --self-test
python Project2/SupervisedLearning/p2_checks.py
```

These checks cover mask decoding, loading V8, synthetic inference, Lua bridge generation and cue scheduling. They do not play sound. To test native speech with an installed English voice, run `python audio_output.py --self-test --speak --wait-for-speech --voice auto --rate 220`. The standalone adapter uses System.Speech via PowerShell on Windows or `say` on macOS.

## Live guidance on Windows

Use mGBA 0.10.5 with Lua scripting and your own compatible game. Cached English speech requires PowerShell, System.Speech and an English voice. Both cached playback and stereo tones use `winsound`. The two examples below run speech and tones respectively.

Start one command, then load its printed `read_only_audio_bridge.lua` in mGBA. This bridge uses its own dynamically allocated port. Wear stereo headphones for the tone condition and verify channel orientation. The player supplies every button press.

```powershell
python in_game_audio_demo.py --advisor hybrid --state-head Project2/SupervisedLearning/checkpoints/state_head_v2.pt --scheduler p2 --player-feedback off --speech-actions all --speech-min-interval 1.0 --speech-repeat-seconds 0.8 --rate 300
python in_game_audio_demo.py --advisor hybrid --state-head Project2/SupervisedLearning/checkpoints/state_head_v2.pt --scheduler p2 --player-feedback off --tone-mode --speech-actions turns --speech-min-interval 0.33 --speech-repeat-seconds 0.33
```

The speech interval limits cue starts. Visual inference continues between cues. Live sessions will differ from the archived logs.

Use `mute`, `unmute` or `end` in the terminal. The default session directory is `Project2/logs/in_game_audio/`. Keep only the current Lua bridge active. The advisor reads the game and never sends button presses.

## Using the standalone speech adapter

The game demo has its own P2 scheduler for conflict checks, duplicate suppression, busy playback and timing. The standalone adapter defaults to the simpler `baseline` policy, which suppresses repeated masks. Pass `policy="stateful"` for debounced state transitions.

The adapter currently supports three action masks:

| Action Mask | Value | GBA Buttons | Speech |
|---|---:|---|---|
| `KEY_A` | `1` | A | `Accelerate` |
| `KEY_A \| KEY_RIGHT` | `17` | Right + A | `Turn right` |
| `KEY_A \| KEY_LEFT` | `33` | Left + A | `Turn left` |

Decode each class index with the checkpoint mask table. Only the three listed masks have a speech mapping. In a model loop, create the adapter once and pass the checkpoint's mask table for each prediction.

```python
from audio_output import AudioOutput


def speak_predictions(predictions, class_masks):
    audio = AudioOutput(voice="auto", rate=220, policy="stateful")
    try:
        for logits in predictions:
            index = int(logits.argmax(dim=1).item())
            audio.announce(index, class_masks)
        audio.wait_for_completion(timeout=10.0)
    finally:
        audio.close()
```
