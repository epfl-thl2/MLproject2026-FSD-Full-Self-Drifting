# Mario Kart project update · 10 December 2026

## Afternoon meeting script · about five minutes

Good afternoon. Our V8 controller can finish all three laps of Peach Circuit. That gives us a way to ask two more useful questions. If a player steers the kart off its usual line, can the controller recover? And before that happens, can we show the player what holding a button for another second is likely to do?

Let me start with the controller itself. V8 learned from human driving demonstrations. Every four game frames, it takes one grayscale image, 160 pixels high by 240 wide, and chooses one of three actions: accelerate, accelerate and steer right, or accelerate and steer left. It has five trainable layers. The three convolutional layers have 32, 64 and 64 filters. After pooling, a fully connected layer with 512 units feeds the three action scores. That comes to about 1.65 million trainable parameters.

For post-training, we kept that architecture and started from the V8 weights. We fine-tuned all five layers on driving examples that included recoveries and corrections to the policy’s own mistakes. The training run that produced V8 used five epochs at a learning rate of 0.0001, starting from V6. For the post-trained model, which we call Stage 4 Combined, we used six epochs at 0.0002. Both runs used Adam, a batch size of 64 and class-weighted cross-entropy.

What changed on the track? In the team’s evaluation across 20 normal starts, both models finished all 20 races. Median three-lap time fell from 235.5 seconds for V8 to 158.1 for Combined. Both still placed eighth. On a second computer, we used a substitute save because the original evaluation save was unavailable. Both models recovered from the scripted disturbance there. That matters because the team had also seen cases where only Combined recovered. For our next comparison, I would save the exact game state when the forced steering ends and give that same state to both models. Then we can see which one regains control sooner from the same position, speed and heading.

The second question is about prediction. Imagine I am holding the accelerator just before a left turn. I want to see where that takes me in one second, and what V8 would recommend **at that future moment**. We pair the current image and button with the actual screenshot taken after exactly 60 game updates under that button. Each training example has one real target image. We average the pixel errors when training. The player keeps control throughout.

Our teammate’s images show why pixel error alone can be misleading. In one example, adding a road-edge position constraint made the predicted boundary detectable at the annotated points, even though the full-image error got slightly worse. That example was selected for its improvement. To find out whether this helps the player, our first test is narrower: when V8 sees the real future frame and recommends a left turn, how often does it also recommend left from the predicted frame? We will score right turns separately and compare both against simply giving V8 the current frame. This tells us whether prediction gives earlier access to V8’s steering advice. The benefit to a human player still needs a driving test.

Our teammate also built an independent controller. It finds road edges from RGB colors, estimates the centerline and uses steering rules to press the buttons. V8 takes no part in those decisions. The teammate reports a fastest lap of about 23 seconds with PD steering, and about 40 seconds with PID and additional constraints. Forward road estimates can be inaccurate in sharp turns. We still need the runnable versions and a definition of the grass metric before comparing those runs with our three-lap results.

My proposal is to keep V8 as our reference, test Combined from matched recovery states, and evaluate the one-second predictor on held-out races. Once we can reproduce the rule controller, we can run it from the same start. That gives us a fair way to decide what improves recovery, what improves lap time, and what actually helps a player anticipate a turn.

## Speaker’s reference · model size

V8 and Stage 4 Combined have identical layer dimensions. Convolutional widths count learned filters. The 512 units belong to the dense hidden layer.

| Trainable layer | Configuration | Output per frame | Parameters including bias |
|---|---|---|---:|
| Convolution 1 | 1 → 32 channels, 8 × 8 kernel, stride 4 | 32 × 39 × 59 | 2,080 |
| Convolution 2 | 32 → 64 channels, 4 × 4 kernel, stride 2 | 64 × 18 × 28 | 32,832 |
| Convolution 3 | 64 → 64 channels, 3 × 3 kernel, stride 1 | 64 × 16 × 26 | 36,928 |
| Dense hidden | Adaptive average pooling to 64 × 6 × 8, then 3,072 → 512 | 512 | 1,573,376 |
| Dense output | 512 → 3 | 3 action scores | 1,539 |
| **Total** | **3 convolutional + 2 dense** | | **1,646,755** |

ReLU follows each convolution and the dense hidden layer. Pooling, flattening, ReLU and dropout add zero trainable parameters. [Model definition](../SupervisedLearning/src/model.py)

## Speaker’s reference · training settings

| Setting | V8 training run | Stage 4 Combined post-training |
|---|---|---|
| Starting weights | V6 checkpoint | V8 checkpoint |
| Trainable layers | All five | All five |
| Epochs | 5 | 6 |
| Optimizer and objective | Adam, class-weighted cross-entropy | Same |
| Learning rate | 0.0001 | 0.0002 |
| Batch size | 64 | 64 |
| Weight decay | 0.0001 | 0.0001 |
| Dropout after dense hidden layer | 5% | 5% |
| Random seed | 2026 | 2026 |

These settings belong to the two driving policies. The separate frame predictor uses pixelwise L1 as its baseline loss. Its measured training configuration should be taken from its own checkpoint and training log. [Prediction specification](PredictionModel.md) · [Prediction metrics](PreMetrics.md)

## If asked about the results

- **Did the second computer reproduce the original recovery result?** In the team’s three strictly comparable held-out recovery cases, V8 recovered in 0/3 and Combined in 3/3. On our substitute start, both recovered in the one disturbance we tested. They met the recovery criterion in 360 and 161 frames respectively. A fixed injection time can put different-speed drivers at different points on the track. [Cross-computer test record](Progressing.md)
- **What did the road-edge example show?** On the selected frame, the full-image error changed from 15.5 to 16.5. Reported edge missingness fell from 100% to 0%, with 0.7 px error for the position-constrained model. With every baseline point missing, the displayed baseline value of 10 px needs its scoring definition before we interpret it as a distance.
- **What would show that the predictor uses the button input?** Restore the same held-out state three times, hold A, A+left or A+right for 60 updates, and check whether each prediction matches its own real future better than the other two. Compare against an image-only model. An acceleration-only experiment cannot settle this question. [Evaluation protocol](PreMetrics.md)
- **What does “zero on grass” mean in the 40-second version?** The teammate’s wording leaves open whether it refers to time spent on grass or speed while on grass. Ask for the metric definition, numerator and denominator before quoting a zero off-road rate.
