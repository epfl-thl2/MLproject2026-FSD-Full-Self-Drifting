# A Mario Kart Co-Pilot That Can Look Ahead and Recover

*Group meeting · 3 December 2026 · About 3–4 minutes*

## Figure 2 — The driving pipeline

Hi everyone. Imagine hearing “turn left” just as your kart reaches the bend. By the time you hear the cue and press the button, you may already be on the grass. That’s the challenge behind our Mario Kart co-pilot for visually impaired players. We need to give a cue early enough to act on, and we need to know what to suggest if the player misses the turn.

The middle row shows the part that already works. In our early PPO and DQN runs, the kart often learned to keep accelerating. One possible reason is that a missed checkpoint tells us something went wrong, but gives little feedback about when we should have started steering. We switched to learning from human demonstrations. Each training example pairs one game frame with the buttons the player pressed. Our current controller, v8, takes a single grayscale frame and chooses among three actions — accelerate, steer left with throttle, or steer right with throttle. In one logged run on Peach Circuit, it completed all three laps in 896 decisions.

## Figures 3 and 4 — Looking one second ahead

To give the player an earlier cue, we’re testing a predictor. Its question is simple. If I hold this button for one second, what will I see? Our first experiment used acceleration only. The input was the current frame and the button command. The target was the real image 60 emulator frames later.

Look at the striped section of track in the second row of Figure 4. From left to right, you can see the current frame, the real future, our prediction, and the error. The prediction captures the broad shape of the road, but the stripes blur together. That matters because the controller may use those edges to decide when to steer.

These are training examples. Next, we’ll start from the same bend and try three different inputs — straight, left, and right. On held-out races, we’ll ask whether v8 makes the same steering decision from the predicted frame as it does from the real future frame. Simply reusing the current frame gives us a baseline. We’ll also check whether prediction errors vary with entry speed or heading.

## Figure 1 — Training for recovery and race performance

The second half of the project starts from the published v8 weights. The six stages on this slide have three milestones. First, we benchmark v8. For example, we hold left a few frames too long, return control, and record whether the kart gets back on track and passes the next checkpoint.

Second, we train v9 for recovery. A human demonstrates how to steer back from those same kinds of mistakes. We fine-tune v8 on the corrective actions mixed with the original demonstrations. The extra left press creates the training situation. The human’s next move supplies the label. We then check whether v9 recovers more often while preserving its three-lap finishing ability.

Third, we plan to fine-tune the best recovery model on faster racing lines and overtaking demonstrations. We’ll compare v8, v9, and the resulting v10 under the same conditions, using finish rate, recovery rate, official placing, and race time.

For our next meeting, I’d like to show two things. The first is a turn where looking ahead gives the player a useful earlier cue. The second is a mistake that v9 can recover from where v8 struggled. Those are the tests that bring us closer to a useful voice co-pilot.
