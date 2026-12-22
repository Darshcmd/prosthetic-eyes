# Prosthetic Eyes / EGO: research map

Version 0.1, 2026-12-22. Written by the research agent overnight. Scope: the EGO brief v3
(`docs/EGO_Project_Brief_v3.pdf`) and the two-eye hardware in `DESIGN.md`.

**How to read the evidence labels**

- `[abs]` = the claim comes from the abstract (arXiv API or OpenAlex record), read on 2026-12-22.
- `[full]` = the claim comes from the full text (arXiv HTML version), read on 2026-12-22.
- `[inf]` = my inference. It is not stated in the paper. Check it before you cite it.

All links were resolved on 2026-12-22. arXiv metadata came from `export.arxiv.org/api`. Journal and
conference metadata came from OpenAlex (`api.openalex.org`) via the DOI.

---

## 1. Check of the 10 papers in the brief

Result: **10 verified, 0 mismatch, 0 not found.** Authors, year and ID match the brief for all ten.
The "What it already does" column in the brief is consistent with each abstract. For GigaEvo-Robotics
the shell-game claim is only in the full text, not in the abstract (details below).

| # | Brief entry | Status | Link |
|---|---|---|---|
| 1 | Persson et al., Semantic relational object tracking, IEEE TCDS 2019 | verified | https://doi.org/10.1109/TCDS.2019.2915763 |
| 2 | Cherepanov et al., GigaEvo-Robotics, arXiv:2612.02290, 2026 | verified | https://arxiv.org/abs/2612.02290 |
| 3 | Van Hoorick et al., Tracking through containers and occluders in the wild, arXiv:2305.03052, 2023 | verified | https://arxiv.org/abs/2305.03052 |
| 4 | Kim, Sentis, Active object tracking using context estimation, arXiv:1912.06754, 2019 | verified | https://arxiv.org/abs/1912.06754 |
| 5 | Shin et al., Can video world models track unobserved world states?, arXiv:2608.30692, 2026 | verified | https://arxiv.org/abs/2608.30692 |
| 6 | Geng et al., AWAM, arXiv:2610.23396, 2026 | verified | https://arxiv.org/abs/2610.23396 |
| 7 | Go, What world model does active object search need?, arXiv:2611.15689, 2026 | verified | https://arxiv.org/abs/2611.15689 |
| 8 | Vyas et al., Towards smart and adaptive agents for active sensing on edge devices, arXiv:2501.06262, 2025 | verified | https://arxiv.org/abs/2501.06262 |
| 9 | Kerr et al., Eye, Robot, arXiv:2506.10968, 2025 | verified | https://arxiv.org/abs/2506.10968 |
| 10 | Sommerlade, Reid, Probabilistic surveillance with multiple active cameras, ICRA 2010 | verified | https://doi.org/10.1109/ROBOT.2010.5509736 |

### 1.1 Summaries

**1. Persson, Zuidberg Dos Martires, De Raedt, Loutfi (2019). Semantic Relational Object Tracking.
IEEE Trans. Cognitive and Developmental Systems.**
Combines object anchoring with a probabilistic tracker that reasons about the state of unobserved
objects, so occluded objects are kept in memory [abs]. Demonstrated on a shell-game scenario, where
anchored objects are kept by preserving relations through probabilistic reasoning [abs]. The abstract
does not describe gaze control or a moving camera [abs].

**2. Cherepanov et al. (2026). GigaEvo-Robotics: From Failed Rollouts to Reusable Skills for
Long-Horizon Tasks in Simulation and on Real Robots. arXiv:2612.02290.**
An agentic evolutionary framework (coding agents plus quality-diversity search) that evolves
executable robot controllers and keeps a library of reusable skills [abs]. It reports 98.36% success on
90 MIKASA-Robo-VLA memory tasks [abs]. Section 4.5.4: a person shuffles three identical cups over a
red cube while the SO-101 arm "remains parked"; the arm then hovers over the chosen cup; cameras are a
fixed table camera and a wrist camera; the physical result is a single qualitative demonstration
[full]. So the brief's description ("arm parked while cups move") is correct [full].

**3. Van Hoorick, Tokmakov, Stent, Li, Vondrick (2023). Tracking through Containers and Occluders in
the Wild (TCOW). arXiv:2305.03052.**
A benchmark and model for segmenting a target and its container or occluder through heavy occlusion
and containment in video, with synthetic and annotated real data [abs]. Finds that transformer video
models are capable in some settings but do not yet show true object permanence [abs]. Passive video
only [abs].

**4. Kim, Sentis (2019). Active Object Tracking using Context Estimation: Handling Occlusions and
Detecting Missing Targets. arXiv:1912.06754.**
A dynamic Bayesian network with a particle filter over target state and an information-theoretic
utility inside a POMDP, so the robot looks where the target most likely is [abs]. Runs in real time on a
mobile robot and handles obstruction or absence of a target [abs].

**5. Shin, Hong, Park, Huang (2026). Can Video World Models Track Unobserved World States?
arXiv:2608.30692.**
An action-conditioned video Shell Game (a visual analogue of S5 state tracking) [abs]. Standard video
backbones render plausible videos and get the ball right up to 5 swaps, but fail to generalise to
longer swap chains [abs]. Length generalisation needs a revisable state carried across chunks; negative
eigenvalue linear attention or nonlinear TTT fast weights achieve this [abs]. The ball is visible only at
the start and the reveal [full]. No physical camera, no gaze [inf from abs].

**6. Geng, Liu, Wu, Fu (2026). AWAM: Active Trajectory-Conditioned View Imagination for Robust Robot
Manipulation. arXiv:2610.23396.**
"Virtual active perception": the model plans a virtual camera trajectory and a geometry-conditioned
world model imagines the views, which become a memory prior for a diffusion policy [abs]. Reports
75.9% LIBERO-Occ, 62.4% LIBERO-Plus, 76.5% RLBench-OG Occlusion1, 94.4% real-robot trials [abs]. The
camera does not physically move to gather the imagined views [inf from "virtual"].

**7. Go (2026). What World Model Does Active Object Search Need? A Study under Imperfect Detection.
arXiv:2611.15689.**
BAMOS: Bayesian active search that models target belief, occupancy belief and detector errors (missed
and false detections) [abs]. Ablations in Isaac Sim and HSSD houses show that target belief and its
update are the most important parts, more so as detector errors increase [abs]. Code:
github.com/gokyeongryeol/BAMOS [abs]. Static scene and simulation, per the brief [brief claim, not
re-checked in full text].

**8. Vyas, Pižurica, Milović, Jovančević, de Prado, Verbelen (2025). Towards smart and adaptive agents
for active sensing on edge devices. arXiv:2501.06262.**
An active-inference agent for on-device perception and planning, memory footprint as low as 300 MB
[abs]. A "saccade agent" controls an IoT pan-tilt camera on an NVIDIA Jetson [abs]. arXiv journal ref:
Pervasive Intelligence (book) 2026 [arXiv metadata].

**9. Kerr, Hari, Weber, Kim, Yi, Bonnen, Goldberg, Kanazawa (2025). Eye, Robot: Learning to Look to
Act with a BC-RL Perception-Action Loop. arXiv:2506.10968.**
A mechanical eyeball that rotates freely; a gaze policy trained with RL inside a simulator built from
360-degree camera recordings, jointly with a BC hand policy [abs]. A foveal policy architecture gives
stable fixation, object tracking and ignoring of distractors [abs]. Five panoramic manipulation tasks
[abs]. This is the closest hardware precedent: a real eyeball with an in-eye camera and learned gaze
[inf].

**10. Sommerlade, Reid (2010). Probabilistic surveillance with multiple active cameras. ICRA 2010.**
Controls several pan-tilt-zoom cameras by maximising expected mutual information gain [abs].
Behaviours such as camera hand-off, close-ups and scene exploration emerge without hand-written rules
[abs].

---

## 2. Additional related work (17 entries, all verified to exist)

Grouped by theme. "Threat" = how much this paper weakens the EGO novelty claim
(High / Medium / Low), with the reason.

### 2.1 Physical shell game and robot memory benchmarks

| Paper | Link | What it does | Threat |
|---|---|---|---|
| Guo et al. 2026, **Chameleon**: Control-Indexed Prospective Memory for Visuomotor Manipulation | https://arxiv.org/abs/2603.24576 | ~60M visuomotor policy with event memory; uses the shell game as the motivating example; introduces Camo-Dataset, a real-robot benchmark where the decision scene is ambiguous and the answer depends on earlier observations; 75.1% on MIKASA-Robo [abs] | **Medium-High.** Real robot, shell-game-style memory. No active gaze or partial view is mentioned [abs]. Must be cited. |
| Ye et al. 2026, **Reins**: Frontier Multimodal Models Driving Real Robot Arms on Long-Horizon Tasks, Zero-Shot | https://arxiv.org/abs/2611.16632 | Harness for a frontier multimodal model driving a dual-arm robot; a "narrator" instance watches the cameras; without the harness the model "fails every shell game" [abs] | **Medium.** Physical shell game with a real robot, but the problem is LLM tool use, not gaze or a small world model [abs, inf]. Good contrast case. |
| Cherepanov et al. 2025, **MIKASA**: Memory, Benchmark & Robots | https://arxiv.org/abs/2502.10550 | Memory RL benchmark; MIKASA-Robo has 32 memory-intensive tabletop tasks [abs]. GigaEvo cites its ShellGame tasks [full of 2612.02290] | Low-Medium. Simulation, fixed cameras [inf]. Useful as a sim benchmark to report against. |
| Dai et al. 2026, **RoboMME**: Benchmarking and Understanding Memory for Robotic Generalist Policies (ICML per OpenAlex) | https://arxiv.org/abs/2603.04639 | Large standardized benchmark for VLA models on long-horizon, history-dependent tasks, including objects that become temporarily occluded [abs] | Low. Simulation benchmark for passive-camera policies [inf]. |

### 2.2 Object permanence and tracking through occlusion (passive camera)

| Paper | Link | What it does | Threat |
|---|---|---|---|
| Peng, Wang, Shah, Figueroa 2024, **Object Permanence Filter** for Robust Tracking with Interactive Robots, ICRA 2024 | https://arxiv.org/abs/2403.08231 , https://doi.org/10.1109/ICRA57147.2024.10611528 | Object-permanence rules inside a particle filter; ensemble of K linked filters for multi-object, multi-agent scenes; robust under prolonged full occlusion [abs] | **Medium.** Very close to EGO's memory module (version A physics). No gaze choice [abs]. Use as a memory baseline. |
| Tokmakov, Li, Burgard, Gaidon 2021, Learning to Track with Object Permanence | https://arxiv.org/abs/2103.14258 | Online multi-object tracker that localises objects through full occlusion [abs] | Low. Passive video. |
| Shamsian, Kleinfeld, Globerson, Chechik 2020, Learning Object Permanence from Video | https://arxiv.org/abs/2003.10469 | Learns to localise occluded and contained objects in video (CATER-based setup) [abs; CATER from my memory of the paper, not re-checked] | Low. Passive video. |
| Traub, Becker, Otte, Butz 2023, **Loci-Looped**: Learning Object Permanence from Videos via Latent Imaginations | https://arxiv.org/abs/2310.10372 | Slot-based model fuses imagined latent states with observations; tracks through occlusion, anticipates reappearance, shows "surprise" at implausible events [abs] | Low-Medium. Learned world model for permanence, passive. Good candidate for "version B". |

### 2.3 Active vision, gaze and world models

| Paper | Link | What it does | Threat |
|---|---|---|---|
| Hu, Yuan, Liang, Fang 2026, **CST-WM**: A Causally Structured World Model for Embodied Visual Tracking | https://arxiv.org/abs/2609.06302 | Action-conditioned world model + MPC to keep a target in view and re-acquire it after occlusion or distractor crossings; EVT-Bench and Habitat 3.0 [abs] | **High for the gaze half.** It measures the value of a world model for choosing camera/robot actions under occlusion. Differences: mobile robot in simulation, one target, no containment, no identical objects [abs, inf]. |
| Gong et al. 2026, **TrackWAM**: Learning Predictive Dynamics for Embodied Visual Tracking | https://arxiv.org/abs/2611.39292 | "World Expert" predicts target future state; ForkTrack-Bench with controlled look-alike distractors; 80.0% success on a Unitree Go2 including crowded scenes [abs] | **High for the person-following demo**, Low for cup game. |
| Liu et al. 2025, **TrackVLA++** | https://arxiv.org/abs/2510.07134 | VLA for embodied tracking with a Target Identification Memory for long occlusions and similar distractors [abs] | Medium for person demo. |
| Chuang et al. 2024/2025, **Active Vision Might Be All You Need** (AV-ALOHA), ICRA 2025 | https://arxiv.org/abs/2409.17435 | 7-DoF arm carries a stereo camera; active-vision policy learned from VR demonstrations beats fixed cameras under limited visibility [abs] | Low. Manipulation, no hidden-object memory [abs]. |
| Xiong et al. 2025, **Vision in Action (ViA)** | https://arxiv.org/abs/2506.15666 | 6-DoF robot neck; active perception (search, track, focus) learned from human VR demos [abs] | Low. |
| Luo et al. 2026, **Recovering the View** (BAVO-Bench) | https://arxiv.org/abs/2609.37292 | Benchmark for physical active vision under occlusion; Camera-attributable Visibility Gain metric isolates gains due to camera motion [abs] | Low-Medium. Its CVG metric is a useful idea for separating gaze benefit from scene change. |
| Zhong et al. 2021, Towards Distraction-Robust Active Visual Tracking (ICML 2021 per my memory, not re-checked) | https://arxiv.org/abs/2106.10110 | Multi-agent game where distractors try to make an active tracker fail; recurrent attention tracker [abs] | Medium for person demo (simulation). |

### 2.4 Robotic eyes and binocular heads

| Paper | Link | What it does | Threat |
|---|---|---|---|
| Kamali Tabrizi et al. 2026, **DIJIT**: A Robotic Head for an Active Observer, IEEE RA-L | https://doi.org/10.1109/LRA.2026.3682980 | Binocular head, 9 mechanical DoF + 4 optical DoF, vergence/version/cyclotorsion, 85% of human peak saccade speed, ~1.1° saccade error [abs] | Low for the research claim, **High for any hardware-novelty claim**. Do not claim the eye hardware as novel. |
| Lelais et al. 2019, Autonomous Development of Active Binocular and Motion Vision Through Active Efficient Coding, Frontiers in Neurorobotics | https://doi.org/10.3389/fnbot.2019.00049 | Learns vergence and tracking eye movements on a simulated iCub via active efficient coding [abs] | Low. Reference for the vergence demo. |
| Penčić et al. 2022, Anthropomorphic Robotic Eyes: Structural Design and Non-Verbal Communication Effectiveness, Sensors | https://doi.org/10.3390/s22083060 | 9-DoF eyes/eyelids/eyebrows mechanism on robot MARKO; eyeball mechanism supports binocular function [abs] | Low. Mechanism reference. |
| Kim, Sentis 2019 (brief #4), Vyas 2025 (brief #8) | see section 1 | | |

Not included because I could not verify a paper (only maker videos/repos): the Will Cogley and
Ikkalebob eye mechanisms. Cite them as hardware credits (repo or video link), not as papers.

---

## 3. Novelty check

**Brief's claim:** a physical eye that tracks hidden moving objects when it cannot see the whole scene,
with a measurement of how much a world model helps memory and gaze separately.

**Searches done (2026-12-22):** arXiv API queries for "shell game" + robot; "shell game" + gaze /
active camera / active vision (0 hits); "cup game" + robot; "information gain" + gaze + occlusion
(0 hits); "object permanence" + tracking; "embodied visual tracking" + distractor; "active inference"
+ saccade + robot; OpenAlex queries for vergence robots, iCub eyes, robotic eyeball cameras, active
vision gaze + information gain + occlusion, object permanence + active camera. IEEE Xplore, Scopus and
Google Scholar were **not** searched. A null search is not proof of novelty.

**Findings**

1. No paper found that combines all four parts: (a) physical, rotating narrow-view camera, (b) hidden
   moving objects with containment and identical objects, (c) a world model, and (d) a separate
   measurement of the world model's benefit for memory vs for gaze choice.
2. Physical shell games now exist in at least three 2026 robot papers: GigaEvo-Robotics (parked arm,
   fixed + wrist cameras) [full], Chameleon (real-robot Camo-Dataset) [abs], and Reins (frontier model
   harness) [abs]. None of their abstracts describes active gaze under partial view. The brief must
   cite Chameleon and Reins, which are missing from it.
3. "World model helps choose where to look under occlusion" is now directly studied for embodied
   tracking: CST-WM (re-acquisition after occlusion, ablations of the world model) and TrackWAM
   (predictive "World Expert") [abs]. These are mobile robots and single targets, without
   containment [abs, inf]. EGO's gaze claim must be framed against them, not as a first.
4. "Which parts of the world model matter for active search" is studied by BAMOS (brief #7) in static
   simulated scenes [abs].
5. Eyeball hardware with an in-eye camera is not novel (Eye, Robot [abs]; DIJIT binocular head [abs]).

**Honest verdict:** the combination still looks unoccupied in what I could search, but the margin is
narrow and shrinking (three of the closest papers appeared in Sept to Dec 2026). The most defensible
contribution is the **measurement**: a controlled, physical experiment that separates the world model's
effect on memory from its effect on gaze, with containment and identical objects, plus an open dataset.
The two-eye hardware adds one more distinct question (does a second independent narrow eye beat one
eye at memory), which I did not find studied for hidden-object memory.

**Recommended wording change:** "To our knowledge, no prior work measures separately how much a world
model helps memory and gaze choice for a physical narrow-view eye tracking hidden, contained, identical
objects. Close work studies physical shell games with fixed or parked cameras [GigaEvo, Chameleon,
Reins] and world models for active tracking of single visible-then-occluded targets [CST-WM, TrackWAM]."

---

## 4. Demo and experiment catalogue

Ranked by research value / effort. Effort assumes the ROS 2 stack in `ros2_ws/` works (camera,
servo driver, detector, memory, gaze planner). "Ground truth" = the fixed overhead camera from the brief.

| Rank | Demo | Research value | Effort |
|---|---|---|---|
| 1 | L2 hard cup game, ablation grid | Highest (core claim) | Medium-High |
| 2 | Target person through a crowd | High (and user priority) | Medium |
| 3 | Independent eyes vs linked stereo | High (new question) | Low once #1 runs |
| 4 | Ball behind screen, time to emerge (L3) | Medium-High | Low-Medium |
| 5 | Saccade-blur down-weighting ablation | Medium (supports #1) | Low |
| 6 | L1 simple cup game | Low research, high demo value | Low |
| 7 | Vergence depth estimation | Low for EGO, good calibration test | Low-Medium |

### 4.1 L2 hard cup game, full ablation (rank 1)

- **Setup:** 6 identical cups in a row, 2 balls, scripted swaps (printed schedule or a simple
  cup-pushing rig so swaps repeat exactly), only 2 or 3 cups fit in one eye's view. One eye active.
  Overhead camera records ground truth.
- **Conditions:** the five gaze strategies from the brief's toy sim × {no prediction, model A physics,
  model B GRU}. Same memory module for all.
- **Metric:** % of games with both balls located at the reveal; also mean belief entropy over time and
  log-likelihood of the true ball position. Report 95% Wilson intervals. Aim for ≥100 games per cell
  if swaps are automated, or fewer with scripted human swaps and a power estimate from the toy sim.
- **Baselines:** fixed gaze, side-to-side scan, follow-the-probable-cups, all-cups-visible upper bound
  (second camera or zoomed-out lens).
- **What it proves:** the toy-sim result holds on real hardware with real detector errors and blur.
- **World-model claim tested:** (a) memory gain = prediction vs no prediction at fixed gaze rule;
  (b) gaze gain = info-gain-with-prediction vs follow-probable-cups at same memory.
- **Effort:** 3-5 weeks after the stack works; the swap rig is the hard part.

### 4.2 Target person through a crowd (rank 2, user priority)

- **Setup:** an operator selects one person (click on the image or "the first person who waves").
  2-5 other people walk between the person and the eyes, some in similar clothes. The target may
  leave the view and come back. Eyes are fixed on the base, so this is "follow with gaze", not with
  a mobile base.
- **Pipeline:** YOLO person detector → re-ID embedding (e.g. OSNet or a small CLIP-style model,
  TensorRT) → memory keeps a belief over the target's position with constant-velocity prediction
  through occlusion (world model A) → gaze planner looks where the target is predicted to re-emerge
  and refuses to switch identity unless re-ID and the motion prediction both agree.
- **Frame it as:** object permanence (target still exists behind the crowd) + re-identification
  (appearance) + world-model prediction (where and when the target re-emerges).
- **Metric:** % of frames where the gaze target is the correct person (from overhead ground truth or
  manual labels); identity switches per minute; time to re-acquire after full occlusion;
  ID-F1 / HOTA-style association score if you label tracks.
- **Baselines:** re-ID only (no motion prediction), motion only (no re-ID), nearest-detection
  following (naive), and the full system. Optional strong baseline: an off-the-shelf multi-object
  tracker (e.g. ByteTrack or BoT-SORT) driving the gaze.
- **What it proves:** prediction helps the eye wait at the right place and avoid identity switches when
  look-alike people cross; separates appearance memory from motion memory.
- **World-model claim tested:** the "gaze" half (look where the target will re-emerge) and the
  "memory" half (keep the right identity through occlusion).
- **Closest work:** TrackWAM, CST-WM, TrackVLA++, Ye et al. 2023 (re-ID with online continual
  learning, https://arxiv.org/abs/2309.11727), Zhong et al. 2021. These use mobile robots; EGO's
  difference is a fixed-position rotating eye with a narrow view [inf].
- **Effort:** 2-3 weeks; mostly software. Needs volunteers and consent for recordings.

### 4.3 Independent eyes vs linked stereo (rank 3)

- **Setup:** L2 cup game. Compare (i) one eye, (ii) two eyes linked (same gaze, stereo), (iii) two
  eyes independent, each running the info-gain planner on a shared belief (joint planning over both
  eyes' gaze choices).
- **Metric:** same as 4.1, plus "coverage" (fraction of cups in view of at least one eye).
- **Baselines:** one eye; two eyes linked; two independent eyes with fixed split (left eye watches
  left half).
- **What it proves:** whether a second independent narrow view gives more memory than the same pixels
  used as stereo. Sommerlade & Reid 2010 did multi-camera info gain for surveillance; I found no
  hidden-object/containment version [abs, inf].
- **World-model claim tested:** does the world-model benefit shrink when coverage grows (prediction
  should matter less with more views, per the brief's trend that the benefit grows as view narrows).
- **Effort:** low once 4.1 runs (planner change + more trials).

### 4.4 Ball behind screen, time to emerge (L3) (rank 4)

- **Setup:** a ramp of known angle; a ball rolls behind an opaque screen of known width; the eye must
  fixate where and when the ball comes out. Vary speed and screen width.
- **Metric:** timing error (ms) and position error (deg) of the predicted emergence; % of trials
  where the ball is in view at the moment it emerges.
- **Baselines:** reactive tracking (wait until re-detected), last-seen position hold, model A,
  model B.
- **What it proves:** the world model predicts unseen motion in time, not only identity.
- **World-model claim tested:** prediction for gaze (anticipatory saccade). Similar idea to
  Loci-Looped's "anticipates reappearance", but on a physical eye [abs, inf].
- **Effort:** 1 week. Easiest hardware rig.

### 4.5 Saccade-blur down-weighting ablation (rank 5)

- **Setup:** run 4.1 or 4.4 with fast saccades. Condition A: every frame updates memory. Condition B:
  frames are weighted by blur (servo speed from bus-servo feedback, or Laplacian variance).
- **Metric:** false "object gone" events per game; final accuracy.
- **What it proves:** method item 4 of the brief; needed because the brief's sim has no blur.
- **Effort:** a few days once logging exists. Uses SCS0009 position feedback (DESIGN.md).

### 4.6 L1 simple cup game (rank 6)

- **Setup:** 3 cups, 1 ball, person swaps. All cups in view.
- **Value:** a clean video for the website and a pipeline smoke test. The brief itself says it is too
  easy as a research test.
- **Effort:** low, stage 3 of the brief's plan.

### 4.7 Vergence depth estimation (rank 7)

- **Setup:** both eyes fixate the same target at 0.3-2 m; depth from the vergence angle
  (baseline 64 mm, DESIGN.md) and from stereo disparity; compare with a tape-measured distance.
- **Metric:** depth error vs distance; repeatability of fixation (deg).
- **What it proves:** the kinematic chain and servo feedback are calibrated; a sanity check for the
  frame tree. Expect poor accuracy past ~1 m with a 64 mm baseline [inf].
- **Related:** Lelais et al. 2019 (active efficient coding vergence on iCub), DIJIT 2026.
- **Effort:** 1 week.

---

## 5. Venue targets (checked 2026-12-22)

| Venue | Fit | Deadline status |
|---|---|---|
| IEEE ICRA 2027 main track | Full system paper | **Passed.** The ICRA 2027 site (https://2027.ieee-icra.org/call-for-papers/) shows a "Submission Deadline Extended" notice and a video-submission update dated 17 Sep 2026; the paper deadline was in autumn 2026. |
| ICRA 2027 workshops (active perception, world models, embodied AI) | 4-page workshop paper with L1/L4 results | Unknown. Workshop calls usually appear early in the conference year; check the ICRA 2027 site from February 2027. |
| IEEE/RSJ IROS 2027 | Full paper after L2 results | Unknown. iros2027.org did not resolve on 2026-12-22. IROS deadlines were around early March in past years [inf, not verified for 2027]. |
| CoRL 2027 | Learning-heavy version (model B, learned gaze) | Unknown. corl.org still shows 2026 dates (full paper 28 May 2026). Expect a similar spring deadline [inf]. |
| IEEE RA-L | Journal letter; can be paired with ICRA/IROS presentation | Rolling submission (RA-L page: https://www.ieee-ras.org/publications/ra-l). |
| IEEE ICDL 2027 (development and learning; object permanence fits) | Cognitive framing (object permanence, infant-like tasks) | Unknown; site did not resolve. Persson et al. published in IEEE TCDS, the related journal. |
| IEEE TCDS (journal) | Longer cognitive-robotics paper | Rolling (no deadline) [inf]. |

Suggested path: L1 + L4 result → ICRA 2027 workshop paper (spring 2027) → L2 ablation + two-eye
experiment → IROS 2027 or RA-L.

---

## 6. Reading list before writing (priority order)

1. CST-WM (2609.06302), full text: exactly how they ablate the world model for action choice.
2. GigaEvo-Robotics §4.5.4 and Chameleon Camo-Dataset: their physical shell-game protocol.
3. BAMOS (2611.15689): world-model component ablations; reuse their belief-update design.
4. Object Permanence Filter (2403.08231): a ready memory baseline.
5. Eye, Robot (2506.10968): eyeball hardware and foveated gaze policy.
6. Shin et al. (2608.30692): why model B needs a revisable state (GRU is fine; a plain KV-cache is not).
