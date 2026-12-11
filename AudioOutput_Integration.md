# AudioOutput Integration

## 1. Interface

Use `audio_output.py` from this branch. Import the adapter directly:

```python
from audio_output import AudioOutput
```

Initialize one adapter outside the inference loop:

```python
audio = AudioOutput(voice="auto", rate=220)
```

`AudioOutput` is non-blocking. It owns one worker and starts at most one macOS `say` process at a time. The default policy is `baseline`, which speaks when the decoded action mask changes and suppresses repeated identical masks.

`announce()` accepts these model-output forms:

- A class index (`int`) together with `class_masks`.
- A logits tensor with `argmax()` together with `class_masks`.
- A dict containing `predicted_mask`, `executed_mask`, or `mask`.
- A raw GBA action mask (`int`) when `class_masks` is omitted.

Call it like this:

```python
spoken = audio.announce(prediction, class_masks)
```

It returns `True` when a speech request was submitted, and `False` for unsupported masks, duplicate baseline actions, or failed requests.

Release resources before the program exits:

```python
audio.close()
```

If you want the last queued phrase to finish first, call `audio.wait_for_completion(timeout=10.0)` before `close()`.

## 2. Action Mapping

The adapter currently supports three action masks:

| Action Mask | Value | GBA Buttons | Speech |
|---|---:|---|---|
| `KEY_A` | `1` | A | `Accelerate` |
| `KEY_A \| KEY_RIGHT` | `17` | Right + A | `Turn right` |
| `KEY_A \| KEY_LEFT` | `33` | Left + A | `Turn left` |

Do not hardcode class IDs. Decode predictions with the checkpoint action table:

```python
index = int(logits.argmax(dim=1).item())
mask = class_masks[index]          # e.g. 1, 17, or 33
audio.announce(mask)               # or: audio.announce(index, class_masks)
```

`class_masks` comes from the checkpoint metadata and maps a model class index to a GBA action mask. Unsupported masks produce no speech.

## 3. Integration Example

Model prediction example, using the existing behavior-cloning loader and preprocessing:

```python
import torch

from audio_output import AudioOutput
from src import model

CHECKPOINT = "/path/to/bc_model_v8.pt"

audio = AudioOutput(voice="auto", rate=220)
try:
    network, class_masks, _ = model.load_checkpoint(
        CHECKPOINT, torch.device("cpu")
    )

    for observation in your_observation_stream:  # uint8 array, shape (160, 240)
        tensor = torch.from_numpy(observation).to(
            device="cpu", dtype=torch.float32
        ).div_(255.0).unsqueeze_(0).unsqueeze_(0)

        with torch.inference_mode():
            logits = network(tensor)

        prediction = int(logits.argmax(dim=1).item())
        audio.announce(prediction, class_masks)
finally:
    audio.close()
```

Direct action-mask examples for another prediction model:

```python
from audio_output import AudioOutput

audio = AudioOutput(voice="auto", rate=220)
try:
    audio.announce(1)                         # "Accelerate"
    audio.announce(17)                        # "Turn right"
    audio.announce({"predicted_mask": 33})    # "Turn left"
finally:
    audio.close()
```

With no `class_masks` argument, an integer is treated as an already-decoded GBA action mask.

## 4. Configuration

- System speech uses macOS `/usr/bin/say`. An installed English voice is required.
- `voice="auto"` is the default. It prefers `Albert`, then `Alex`, `Samantha`, `Daniel`, then an `en_US` voice. Use `voice="Albert"` to force a specific installed voice, or `voice=None` to use the system default.
- `rate=None` uses the system default speech rate. Use `rate=220` for faster prompts.
- macOS is the supported and verified platform. Windows and Linux are not supported out of the box.

## 5. Known Limitations

Decision Aggregation is not implemented. When model actions change rapidly, each new action can replace the active phrase, so speech may be cancelled mid-playback. Only the three mapped action masks above produce speech.
