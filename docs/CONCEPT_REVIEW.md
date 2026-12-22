# Concept, logic and deep-learning review of EGO on Prosthetic Eyes

Reviewer: Claude (overnight run, 2026-12-22). Scope: the EGO brief v3 and how it maps onto the two-eye
hardware. Labels: **[issue]** = must fix before experiments, **[risk]** = may break a claim,
**[suggest]** = improvement. Literature status: see `research/RESEARCH_MAP.md`.

## 1. Research question: sound, keep it narrow

The question "how much does a small world model improve (a) memory of hidden objects and (b) gaze
choice" is answerable and falsifiable. The toy simulation already shows that (a) has a large effect
(+33 points) and (b) a small one (+1.6 to +4.5 points). Recent papers (CST-WM, TrackWAM, BAMOS; see
the research map) moved close to the novelty claim. So the contribution should be framed as the
**separate measurement** of the memory effect and the gaze effect on a physical active eye, as
the research map suggests. The hardware alone is not new (Eye, Robot; DIJIT).

## 2. Memory model

- **[issue] Use a joint belief over ball assignments, not independent per-ball marginals.** With 2
  identical balls in 6 identical cups, the balls are not independent: they cannot be under the same
  cup, and one observation of an empty cup constrains both. The joint state space is small (C(6,2) =
  15 assignments, or 36 if a cup may hold both balls). An exact joint Bayes filter is cheap, and it
  makes information gain exact. Independent marginals overstate the uncertainty, which biases the
  gaze planner. Keep marginals only as a display.
- **[issue] Define the swap prior explicitly.** "Unseen movement spreads probability" needs a model:
  which pairs can swap (adjacent only, any pair), how many swaps per step, and the swap probability.
  The scripted L2 swaps must be drawn from exactly this prior, or the comparison is unfair. Report
  results under a mismatched prior as a robustness check.
- **[issue] Separate "container identity" from "container position".** Cups are identical, so the
  memory must track cup *tracks* (identity through continuous motion), and ball-in-track links. A
  lost cup track during a swap out of view is the real failure mode, not a lost ball.
- **[suggest] Swaps the eye partly sees.** The brief says that physics cannot predict which cup a
  person picks, only where a moving cup goes. So the world model's gain comes from swaps that start
  in view and finish out of view. Log, per swap, the fraction of its trajectory that was observed.
  This is the variable that should explain the prediction gain. Plot gain vs observed fraction.

## 3. World model

- **Version A (physics).** Constant velocity + no interpenetration + containment. **[suggest]** Add an
  interacting-multiple-model (IMM) Kalman filter (constant position / constant velocity / swap-arc
  motion) as a stronger classical baseline. A reviewer will ask why a GRU beats a well-tuned IMM.
- **Version B (GRU).** **[risk] data size.** A small GRU on object states needs on the order of
  hundreds to thousands of swap sequences. Plan: pre-train on the simulator with randomised swap
  speeds and arc shapes, then fine-tune on real swaps recorded with the overhead ground-truth camera.
  Hold out by *person* (the swapper), not by clip, or the test leaks. Metrics: average and final
  displacement error (ADE/FDE) at fixed horizons, plus "correct destination cup" accuracy. The
  brief's stop condition ("not better than chance") should be "not better than IMM", which is stricter
  and more honest.
- **[suggest] Hands.** The brief lists hand detection but does not use it. Hand approach direction
  predicts which cup will move *before* it moves. Physics cannot do this, so it is a clean extra
  world-model input (MediaPipe Hands or YOLO-pose). Report it as an ablation.
- **[risk] The "70% prediction reliability" in the toy simulation is assumed.** Replace it with the
  measured destination accuracy of A and B on real data, then re-run the simulation table with these
  measured values. That links the simulation to the hardware.

## 4. Gaze planner

- **[issue] Information gain per unit time, not per step.** A saccade costs time (SCS0009 speed must
  be measured; a typical micro servo needs about 0.1 s per 60°). During it, frames are blurred and
  down-weighted. A far target with slightly higher gain can lose to a near one. Use expected entropy
  reduction divided by (saccade time + dwell time), or plan over a short horizon (2 to 3 fixations)
  with time accounted.
- **[suggest] Observation model per gaze.** The probability of detecting a ball depends on whether
  the cup is lifted, the view angle and the blur. Learn it from data. Do not use a fixed 70%.
- **[suggest] Two eyes give a joint action space.** In INDEPENDENT mode, plan the pair of gazes that
  jointly maximise gain. Greedy one eye then the other is a fine approximation. This gives the 3rd
  ranked experiment (independent vs linked).

## 5. Perception and the camera

- **[risk] Rolling shutter (IMX219) vs global shutter (brief).** Rolling shutter skews images during
  saccades. Mitigation: use the servo's own velocity feedback to flag frames ("saccadic suppression").
  This is exactly the brief's "unreliable views" mechanism, and it now has a measured signal instead
  of an image-blur estimate. Keep the global-shutter OV9281 as a planned ablation.
- **[issue] Camera center is not the rotation center.** The lens sits about 12 mm in front of the
  eyeball center. Kinematics (URDF) must include this offset, or bearings to near objects (cups at
  30 to 60 cm) carry about 1° of parallax error. It is in `DESIGN.md` and the CAD; check that the
  URDF matches.
- **[suggest] Calibration.** Intrinsics per eye (checkerboard), eye-to-head extrinsics from servo
  angles (hand-eye style: one board, many servo poses), and a servo zero offset per joint.
- **Detector.** YOLO (TensorRT on AGX Orin) for cups, balls, hands and people. Identical cups need a
  tracker with a motion model (ByteTrack/OC-SORT), not appearance re-ID.

## 6. Person-following mode (user request)

Framing: object permanence for one chosen person among look-alikes.
- **Re-ID:** OSNet / torchreid embeddings, a gallery of the chosen person built over the first seconds
  and updated only on confident frames (avoid drift onto a passer-by).
- **Occlusion:** when a group walks in front, keep a belief over where the person is (constant
  velocity or a learned motion model). The gaze planner fixates where the person is predicted to
  reappear.
- **Two eyes:** linked stereo gives depth, which separates the target from nearer occluders. Or use
  a **wide + narrow split**: put a wide lens in one eye as "periphery" and a narrow lens in the
  other as "fovea". This is biologically motivated, and it is cheap to try because the caps and
  lenses swap.
- **Metrics:** identity switches per minute, re-acquisition time after occlusion, % of time the
  target is in the narrow view. Baselines: re-ID only, motion only, BoT-SORT.

## 7. Ground truth

The overhead camera is good. Identical cups need ground-truth identity: put small ArUco tags on cup
*tops*. The side-looking eye sees them only rarely, and the eye pipeline must ignore them (mask, or
use tags the detector is never trained on). Log all streams with ROS 2 bags (`ros2 bag record`) and
timestamp everything with the Jetson clock.

## 8. Logic checks of the brief

- The toy-simulation claim "Three cups are too easy: with two or three cups in view every strategy
  scores 100%" refers to the 3-cup L1 game. The table refers to the 6-cup L2 game. State this
  explicitly to avoid confusion.
- "Information gain without prediction" equals "follow the probable cups" at 3 in view (61.6% vs
  61.6%). This is the brief's own stop condition, "Follow the probable cups equals EGO", and it
  nearly triggers at 3 in view. The gaze claim therefore rests on narrow views (2 in view). Run the
  physical experiments with 2 in view or narrower.
- The hardware has 2 eyes, but the brief has 1. Keep a **single-eye condition** in every experiment,
  so the results answer the brief's question. Report the second eye as an extra axis.

## 9. Verdict

The concept is coherent and the plan is staged sensibly. Must fix before running experiments: the
joint belief, the explicit swap prior, gain per unit time, the camera offset in the kinematics, and
an IMM baseline. The biggest scientific risk is that the gaze benefit (+1.6 to +4.5 points in
simulation) is within noise on hardware. Plan enough trials: at ±2 points, about 1,000 games per
condition. Use 2 cups in view or fewer, and report the memory result as the main claim if the gaze
gain vanishes, as the brief's own plan already says.
