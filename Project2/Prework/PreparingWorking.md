# Mario Driving Copilot

## 1. Component
+ Reinforce Learning part
+ Voice Instruction part
+ Image Recognization part

## 2. Reinforcement Learning part
2.1 Aimming
+ Agent could learn how to complete racing without disturbance 
+ Agent could learn how to complete racing with disturbance -> agent could recover human mistakes

2.2 Important Issue
+ This is a prediction task, agent should not only know what it should do this time but also should tell commands about 0.5s or 1s later for there is delay due to broadcast and human reflexation.
+ Ultimately we should not only use screen output but use camera which catch pictures

2.3 Trainning Pipeline
+ Let agent play game itself without any human input
+ During training period, add disturbance input which imitate human mistake output
+ Learn from a "fail situation", for example out of the road(I dont really know)
+ Never terminate like walking robot RL(when it fall)

## 3. Voice Instruction part
3.1 Aimming
+ Broadcast what input e.g. turn right or turn left 
+ support upload audio and learn voice

3.2 Important issue
+ Interface should conclude every control command
+ should set a model which could learn voice

3.3 Training Pipeline
+ could use open source model

## 4. Image recognization
4.1 Aimming
+ could get information that RL need from image 
+ Robust in most situation

4.2 Important Issue
+ What RL lerning need input cannot get from image
+ Different distance to screen, different light...

4.3 Training Pipeline
+ Use YOLOv8 to catch image and get information

## 5. Project Presentation for the Initial Meeting

1. **Train a driving agent.** Use information available from the Switch emulator to train a reinforcement learning agent that can complete a race on its own.
2. **Teach the agent to recover.** Add simulated human control mistakes during training and let the agent learn how to continue after going off course or making a wrong turn.
3. **Turn actions into guidance.** Convert the agent's driving decisions into short spoken instructions, such as when to turn, accelerate, or brake. Support customizable voices, including the option to learn a voice from uploaded audio. This is our first working copilot using emulator information.
4. **Move toward camera input.** Extract the information needed for driving from images of the game. Start with direct screen captures, then test a phone camera pointed at the screen.
5. **Compare the results.** Measure whether the agent finishes races, how well it recovers from mistakes, and whether the spoken instructions help a player complete the race. Compare guidance based on emulator information with guidance based on images.

## 6. Presentation Script

The goal is to give a player spoken guidance while they drive, so that they can make decisions based on what is happening in the game. We have divided our plan **into 4 connected steps**: 
+ learning to drive
+ recovering from mistakes
+ giving spoken instructions
+ using images instead of emulator information

1. RL Agent 1 phase
we want to train a **reinforcement learning agent** that can drive in the Switch emulator. <br>The agent will use the **game information** we can obtain from the emulator, choose the controls, and learn through playing races by itself. We will **first** train it **without human input or added disturbances**. This gives us a driving agent whose decisions we can inspect and whose ability to finish a race we can measure. It is the baseline for the copilot: before the system can suggest an action to a player, it needs to learn which action it would take in that situation.

2. RL Agent 2 phase 
we want the agent to **handle imperfect driving**. A human player might turn too much, miss a turn, or end up outside the normal racing line. During training, we plan to add disturbances to the controls to **imitate such mistakes**. The agent should then learn to continue from the resulting situation. This matters because a copilot that only works while everything is going well would not be very helpful to a player who needs guidance most after making a mistake.

3. Guideance Broadcast
we will turn the agent's decisions into **spoken instructions**. Instead of controlling the game directly, the copilot will **tell the player what to do**, for example, “turn left,” “turn right.” We want these instructions to be **short and easy to follow**. We also plan to support a **customizable voice**, including the possibility of learning a voice from audio uploaded by the user. At this point, with game information coming directly from the emulator, we would have our first working version of the copilot.

4. Image catch
we want to reduce our dependence on information provided by the emulator. We will start **by processing direct captures** of the game screen and trying to extract the information the driving system needs. Then we will test images taken by a phone camera pointed at the screen. This is a **harder setting** because the camera may be at different distances or angles, and the lighting may change. Our longer-term goal is to give guidance using only what the camera can see, without reading internal game information.
