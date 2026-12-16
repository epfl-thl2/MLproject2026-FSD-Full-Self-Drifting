# Stage 4 Candidate Training Results

## Data split

See `split_manifest.json`: train 22 episodes / 1947 pairs, validation 8 / 458, test 4 / 315; parent-race groups are isolated atomically.

## Training configuration

- Initialisation: `checkpoints/bc_model_v8.pt` (SHA-256 `ed4c825717eb4d4d89a6475abe4d0dfc28a392e8d4e850255db68ebda114726d`), never overwritten.
- Common settings: resume, LR `2e-4`, 6 epochs, batch 64, `--correction-repeat 2` (oversamples only the original demonstration), CPU, seed 2026.
- Candidates are saved independently with the following SHA-256 hashes:

| Candidate | checkpoint | SHA-256 | best epoch | val macro_recall | test macro_recall |
|---|---|---|---|---|---|
| Recovery-only | `checkpoints/bc_stage4_recovery.pt` | `1765051007fbc8aeb2d49950fa150e9d587dc7d96124143afa3f962048345a10` | 2 | 0.575 | 0.629 |
| Policy-only | `checkpoints/bc_stage4_policy.pt` | `a6b903207cdadfc624d2bf4997882f83cf479d537d1857ca2150806b4958df50` | 3 | 0.580 | 0.631 |
| Combined | `checkpoints/bc_stage4_combined.pt` | `20fd665ab1966ba9f6b1667c08c6b8eeca7e09493b05c6e820661bc44e9f3fc2` | 3 | 0.600 | 0.668 |

- Training logs: `stage4/train_logs/`; training reports: `log/train_20261207_040751.json` / `040827.json` / `040900.json`.
- Baseline: uses `bc_model_v8.pt` unchanged, with no additional training.

Offline metrics are for reference only; final candidate selection is governed by tuning closed-loop evaluation and sealed_test acceptance.
