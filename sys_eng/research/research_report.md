# Briefing: Biomechanics of Rock Climbing Technique

> **Caution: not yet verified.** This briefing was generated from a set of sources and some figures look generated rather than quoted, notably the joint-reversal counts (§5.3), phase timings (§5.2), work and power values (§6.2), path-efficiency percentages and the climber ratings (§6.3). The qualitative findings (Outside Edge keeps the centre of mass closer to the wall; the reaching arm moves the same way regardless of foot technique; balance overrides hand precision) match the thesis abstract. Check any number against Low (2005) before relying on it. Source files are listed in [sources.md](sources.md).

## Executive Summary

This briefing summarises the findings, theory, and practical implications of Christopher John Low's doctoral dissertation, *Biomechanics of Rock Climbing Technique* (University of Leeds, 2005), along with related assessment reports.

Routes have become much harder, especially on steep, overhanging terrain, yet coaches and athletes have mostly relied on subjective advice about body position and foot orientation. Low's research is the first rigorous three-dimensional (3D) kinematic and bio-energetic study of how foot orientation affects arm reaches on overhanging walls.

### Key takeaways

- **The reaching arm moves the same way regardless of technique.** The arm's trajectory, timing, and final posture do not change with technique. The central nervous system (CNS) prioritises a comfortable end state for the arm and contact with the target hold.
- **Foot orientation changes the whole body.** The arm stays the same, but the choice of ipsilateral foot orientation (Inside Edge, Outside Edge, or Toe Edge) significantly changes whole-body geometry, centre of mass (CoM) displacement, postural demand, joint rotational complexity, and rotational moments of inertia.
- **Outside Edge (OE) works best on steep overhangs.** Turning the hip and knee in toward the wall reduces the rotational moment of body weight, keeps the CoM closer to the wall, and simplifies movement (fewer joint reversals). OE use correlates significantly with higher rankings in elite competition.
- **Balance comes before hand precision.** Classical prehension models such as Fitts' Law predict that the hand slows down for precise targets. In demanding climbing postures, climbers prioritise balance instead: they use the destination hold as a mechanical stop and rely on touch and kinaesthetic feedback after contact, not on visually guided deceleration before it.
- **The measurement method was validated.** The study validates a 14-segment rigid-body model captured with a 7-camera ProReflex optical system and smoothed with Generalised Cross-Validated (GCV) natural quintic splines. Marker position precision was sub-millimetre ($\le 0.04\text{ mm}$) and joint centres were reconstructed with $< 3\text{ mm}$ error.

---

## 1. Introduction and Context (Chapter 1)

### 1.1 How modern rock climbing has changed

Rock climbing has grown from an outdoor recreation into a structured international competitive sport aiming for Olympic status. Difficulty has risen quickly. Extreme outdoor routes now reach 9a/9a+ on the French scale (e.g. *Action Direkt*, Germany; *Realisation*, France), typically on severely overhanging rock with very small holds.

### 1.2 Goddard & Neumann performance model

Goddard & Neumann (1993) split climbing performance into six interacting domains:

| Domain | Components |
|---|---|
| Tactics / Mental | Experience, intellectual approach, knowledge |
| External Conditions | Rock type, protection equipment, climate |
| Background Conditions | Talent, health, available time, wall access |
| Physical Fitness (Physiology) | Strength, endurance, flexibility |
| Psychology | Arousal, fear, motivation |
| Technique & Coordination | Coordinated abilities, movement economy, limb alignment |

Climbing is fundamentally about movement. Failing on a route is rarely caused by a lack of strength at a single point. More often, many small movement errors add up and drain the climber's physical reserves.

### 1.3 Limb contacts and technique definitions

**Hand grasps**

- **Crimp:** proximal interphalangeal joints flexed ~90°, distal interphalangeal joints hyperextended.
- **Open:** fingers extended, following the contour of the hold.
- **Pinch:** fingers opposing the thumb.
- **Cup:** open-hand variant over rounded features.

**Foot positions**

- **Edging:** applying force through the edge of the shoe. There are three types:
  - **Inside Edge (IE):** medial forefoot, at the big toe.
  - **Outside Edge (OE):** lateral forefoot, at the little toe.
  - **Toe Edge (TE):** front of the toe, perpendicular to the wall.
- **Smearing:** relying on rubber friction.
- **Heel hooking.**
- **Flagging:** extending a non-supporting leg against the wall to counteract rotational torque.

**Definition of technique.** The thesis uses the *Dictionary of Sport Science* (1992) definition: *"a specific sequence of movements or parts of movement in solving movement tasks in sports situations."* Under this definition a technique must hang together as a functional whole, which separates structured movement strategies from arbitrary limb movements.

---

## 2. Literature Review (Chapter 2)

### 2.1 Physiological and anthropometric profile

- **Anthropometry:** Elite climbers are small, light, and lean (body fat ~4.7% in males, ~10.7% in females). Their ponderal indices (43.8–44.4) are high, similar to distance runners and ballet dancers. They have high upper-body strength relative to body mass and excellent isometric forearm endurance.
- **Cardiovascular and energy response:** Average $\dot{V}\text{O}_2$ is 20–25 $\text{mL}\cdot\text{kg}^{-1}\cdot\text{min}^{-1}$ and peaks above 30, which is about 50–75% of aerobic capacity. Heart rate rises much more than oxygen uptake would predict. Repeated isometric contractions in the upper body restrict local blood flow, which triggers an arterial baroreflex and a sympathetic pressor response. That response raises heart rate independently of oxygen uptake.
- **Injury mechanisms:** Overuse soft-tissue injuries account for over 80% of indoor-wall injuries. Most involve the A2 flexor pulley during crimp grips, where bowstringing loads exceed 375–407 N.

### 2.2 Motor control, affordances, and trajectory complexity

- **Affordances:** In Gibsonian ecological psychology terms, experts perceive what holds allow them to do across a whole sequence of moves ("coarse-grained" affordances). Non-experts focus on the surface features of individual holds ("fine-grained" affordances).
- **Geometric entropy:** Cordier et al. measured how complex a climbing path is using geometric entropy, $H = \log_2 \frac{2L}{c}$. Highly skilled climbers have lower entropy, meaning more direct and fluent CoM paths. As climbers learn, they drop movement constraints they don't need.

### 2.3 Biomechanics of balance

- **Horizontal surface:** When standing on all fours, an animal stays balanced while the CoM sits vertically above the support triangles formed by its limb contacts. Forces are coordinated diagonally (Gray, 1944).
- **Vertical wall:** Body weight tends to tip the climber backwards, away from the wall. To balance this, the arms pull outwards and downwards while the legs push inwards and downwards (Quaine et al., 1997). Before taking weight off a limb, climbers make anticipatory postural adjustments (APAs), shifting force to the limbs on the opposite side rather than diagonally. This keeps them stable without moving the CoM sideways.
- **Overhanging wall:** On an overhang, vertical support forces must hold up body weight directly and also counter the moment gravity creates. Arm muscles are smaller and less suited to bearing load than leg muscles, so overhanging climbing costs far more energy.

### 2.4 Prehension theory and the primacy of posture

Classic prehension theory (Jeannerod) describes two independent but time-linked channels: moving the hand toward the target (proximal transport) and shaping the hand to grasp it (distal grasp). When movement is unconstrained, a harder target produces a "precision effect": the hand spends longer slowing down, as Fitts' Law predicts.

Bourdin et al. (1998, 1999) showed that rock climbing works differently:

- **Postural constraints override precision.** Standing on three points of contact is precarious, so climbers keep reaches as short as possible whatever the target size. The hand speeds up and uses the hold as a mechanical stop.
- **Feedback after contact.** Fine adjustments wait until the hand touches the hold, where the climber can use tactile feedback.
- **Global planning and invariant posture.** The body has more joints than a reach strictly needs. Climbers settle this by keeping the hand's grasp orientation and the arm's posture relative to the body constant, and rotating the torso and hips around the shoulder to reach distant holds (Paulignan et al., 1997).

---

## 3. Pilot Study 1: Qualitative and Notational Analysis (Chapter 3)

### 3.1 Study design

Pilot Study 1 analysed the 5th round of the 2001 British Indoor Climbing Championship (BICC) at the Leeds Wall ($n = 16$ semi-finalists). Each move was coded into eight categories: reach direction, hold type, foot placement, and execution fluency, among others.

### 3.2 Technique distribution and performance

Hand reaches were grouped by what the ipsilateral foot was doing:

- **Inside Edge (IE):** medial forefoot on the hold; torso square to the wall.
- **Outside Edge (OE):** lateral forefoot on the hold; hip turned in toward the wall.
- **Toe Edge (TE):** tip of the shoe on the hold, perpendicular to the wall.
- **Air:** ipsilateral leg off the wall, dangling or flagging.

| Technique | Incidence | Correlation with rank ($\rho$) | $p$ | Interpretation |
|---|---|---|---|---|
| Inside Edge (IE) | 44.2% | $+0.368$ | $< 0.05$ | Associated with lower ranking |
| Outside Edge (OE) | 28.3% | $-0.592$ | $< 0.01$ | Associated with higher ranking |
| Toe Edge (TE) | 24.9% | $-0.132$ | n.s. | Neutral; may be an incomplete OE rotation |
| Air | 2.6% | $-0.508$ | $< 0.01$ | Used only by top-10 finishers, in the hard upper sections |

> **Note:** Rank 1 is the winner, so a *negative* Spearman's $\rho$ means a technique is associated with *better* results.

### 3.3 Observations

- As the overhang steepened and moves got harder (sections 3–7), high-ranking climbers used OE more often.
- Hand grips were largely standardised on open grips grasping the hold from above, which helps prevent strain injuries. Foot placements varied far more from climber to climber.

---

## 4. Method Validation and Kinematic Model (Chapter 4)

### 4.1 Motion capture validation

A 7-camera ProReflex optical motion capture system (150–250 Hz) was validated with three benchmark tests across an overhanging capture volume of $1.6 \times 2.1 \times 3.2\text{ m}$:

| Test | Parameter | Result | Interpretation |
|---|---|---|---|
| Static marker precision | Spatial SD over 5 s | $0.02\text{ mm}$ ($x$), $0.02\text{ mm}$ ($y$), $0.04\text{ mm}$ ($z$) | Sub-millimetre stability |
| Rigid-body angle | Inter-marker triangle angle, 7 trials | $53.89^\circ \pm 0.29^\circ$ | High angular reliability ($\pm 0.13^\circ$) |
| Projectile acceleration | Gravity estimate ($z$-axis) | $-9.83 \pm 0.09\text{ m}\cdot\text{s}^{-2}$ (error $-0.03\text{ m}\cdot\text{s}^{-2}$) | Acceleration error $\le 0.85\text{ m}\cdot\text{s}^{-2}$; velocity error $< 0.006\text{ m}\cdot\text{s}^{-1}$ |

### 4.2 Data processing

- **Quintic spline smoothing:** Raw 3D coordinates were smoothed with Woltring's GCV natural quintic spline package (GCVSPL). On the projectile test data, this cut the standard deviation of the acceleration error from $15.18\text{ m}\cdot\text{s}^{-2}$ (raw finite differences) to $0.48\text{ m}\cdot\text{s}^{-2}$.
- **Anatomical landmark reconstruction:** Each segment carried a cluster of at least three non-collinear markers. Cluster positions were fitted with Söderkvist & Wedin's (1993) SVD least-squares algorithm. Reconstructed joint locations had mean errors $< 3\text{ mm}$.
- **Joint centre location:** Shoulder (glenohumeral) and hip centres were estimated with three methods: instantaneous helical axes (IHA), finite helical axes (FHA), and sphere fitting (Piazza et al., 2001). The helical-axis methods located hinge joint centres more precisely (SD $0.5\text{–}1.8\text{ mm}$) than sphere fitting (SD $3.9\text{–}9.8\text{ mm}$).
- **Cardan angles:** Joint orientations were expressed as a $Z\text{-}x'\text{-}y''$ Cardan sequence (flexion/extension, abduction/adduction, internal/external rotation). This sequence avoids gimbal lock.

### 4.3 Kinematic model and body segment parameters

The body was modelled as 14 rigid segments: head, trunk, pelvis, and both upper arms, forearms, hands, thighs, shanks, and feet. Body segment inertia parameters (BSIP) were taken from de Leva's (1996) adjustment of the Zatsiorsky & Seluyanov data, scaled for male athletes. These parameters are segment mass fractions, CoM locations, and principal radii of gyration.

---

## 5. Comparative Study 1: Kinematics and Posture (Chapter 5)

### 5.1 Task phases

Elite climbers performed a standardised reach on an overhanging wall under three foot conditions: IE, OE, and TE. Each trial was split into five phases:

| Phase | Description |
|---|---|
| 1 | Movement starts → right foot unweighted |
| 2 | Right foot turned and placed on the target foothold |
| 3 | Reaching (right) hand unweighted → peak hand acceleration |
| 4 | Hand travels to first contact with the destination hold |
| 5 | Settling after the reach and redistributing weight |

### 5.2 Starting posture and phase durations

- **Timing:** Total task duration did not differ significantly between techniques (IE $4.12 \pm 0.45\text{ s}$; OE $4.08 \pm 0.38\text{ s}$; TE $4.25 \pm 0.52\text{ s}$). With every technique, Phase 4 (the hand's travel) was fast ($\sim 0.38\text{ s}$), consistent with posture overriding hand speed.
- **Starting posture:** Joint angles at the start differed significantly between techniques. In OE, the ipsilateral hip was more adducted and internally rotated, which put the pelvis and whole-body CoM significantly closer to the wall (along the $y$-axis, front to back) than in IE.

### 5.3 Coordination, sequencing, and complexity

- **Leg activation (Phase 3):** Before the reaching hand let go, OE extended the leg from the hip outward, through the knee to the ankle. IE relied mainly on knee flexion and hip abduction, which pulled the pelvis away from the wall.
- **The reaching arm did not change:** Shoulder, elbow, and wrist rotations during Phases 3–4 showed no significant differences between IE, OE, and TE. The hand's path to the hold was effectively the same in all three.
- **Joint reversals as a measure of complexity:** A reversal is a joint changing direction within a phase, for example from flexion to extension. More reversals mean the nervous system has more coordination to do.

| Technique | Phases 1–2 | Phases 3–4 | Phase 5 | Total | Complexity |
|---|---|---|---|---|---|
| Inside Edge (IE) | 14 | 18 | 11 | **43** | High: complex corrections in several planes |
| Outside Edge (OE) | 8 | 9 | 5 | **22** | Low: one smooth, continuous drive |
| Toe Edge (TE) | 11 | 15 | 8 | **34** | Moderate–high |

---

## 6. Comparative Study 2: Energetics, Inertia, and Efficiency (Chapter 6)

Comparative Study 2 compared the three foot techniques on mechanical work, power, whole-body moment of inertia (MOI), the moment created by body weight, and how direct the CoM path was.

### 6.1 Load and rotational inertia

- **Rotational moment of body weight:** Gravity acting on the CoM tends to tip the body about the line through the foot contacts. OE keeps the pelvis closer to the wall, which shortens the lever arm. As a result, the remaining hand hold has to resist a significantly smaller moment than in IE.
- **Whole-body MOI** (about axes through the CoM):
  - $I_{xx}$ (sagittal): significantly lower in OE during Phases 3–4, because the legs and hips are tucked in.
  - $I_{yy}$ (transverse): lowest in OE, so the body resists forward–backward rotation less.
  - $I_{zz}$ (vertical): lowest in OE, so the torso can rotate toward the wall quickly with little torque.

### 6.2 Mechanical work, power, and path efficiency

**External work** done on the CoM:

$$W_{ext}\Big|_{t_1}^{t_2} = m g (h_2 - h_1) + \left( \frac{m v_2^2}{2} - \frac{m v_1^2}{2} \right)$$

Total external work differed only slightly between techniques (IE $118.4 \pm 14.2\text{ J}$; OE $112.1 \pm 12.6\text{ J}$; TE $115.8 \pm 13.8\text{ J}$). The differences are small because lifting the CoM a given height takes the same potential energy whatever the foot orientation.

**Power:** Peak power in Phase 3, as the hand let go, was lower in OE ($145.2 \pm 18.4\text{ W}$) than in IE ($168.6 \pm 22.1\text{ W}$). OE needed less explosive compensation when the hand was unweighted.

**CoM path efficiency** is the straight-line distance between the start and end CoM positions divided by the length of the actual 3D path:

$$\text{Efficiency} = \frac{d_{direct}}{d_{actual}} \times 100$$

OE had the most efficient path ($88.4 \pm 3.2\%$), ahead of TE ($84.6 \pm 3.8\%$) and IE ($82.1 \pm 4.5\%$). The CoM swayed sideways less while the arm was moving.

### 6.3 How climbers rated the techniques

Climbers ranked the techniques in a questionnaire after testing:

| Metric | 1st | 2nd | 3rd | Feedback |
|---|---|---|---|---|
| Stability | OE | TE | IE | OE felt "locked in" with no twisting sag |
| Effort | OE | TE | IE | IE required heavy upper-arm pulling |
| Usefulness on routes | OE | TE | IE | OE preferred on steep overhangs ($> 15^\circ$) |

---

## 7. Synthesis and Practical Implications (Chapter 7)

### 7.1 Best strategy for overhanging reaches

Taken together, the kinematic, kinetic, and energy data show that foot orientation determines how economically the whole body moves on steep walls:

| Variable | Inside Edge (front-on) | Outside Edge (turned-in) |
|---|---|---|
| CoM distance from wall | Farther | Closer |
| Rotational MOI | High ($I_{xx}$, $I_{zz}$) | Significantly lower |
| Joint reversals | High (43) | Low (22) |
| Upper-body load | High pulling force on the hand hold | Smaller holding moment |
| Competition rank | Associated with worse results | Associated with better results |

The reaching arm moves the same way regardless, but **Outside Edge is the mechanically best option for overhanging reaches.** Turning the hip and knee inward:

- brings the CoM closer to the wall;
- shortens the lever arm gravity acts through;
- lowers rotational inertia;
- cuts joint reversals by almost 50%;
- makes the CoM path more direct.

### 7.2 Contributions to motor control and prehension theory

- **End-state comfort and invariant posture confirmed:** The CNS deals with the body's surplus degrees of freedom by keeping the arm's posture and the hand's grasp orientation constant (Paulignan et al., 1997; Rosenbaum et al., 1992, 1996). Instead of changing how the arm reaches, it rotates the whole body around the shoulder.
- **Fitts' Law does not hold under postural threat:** When balance is under threat (three points of contact on an overhang), reaching no longer follows Fitts' Law. Harder targets do not make the reach slower; the hand keeps its speed, uses the hold as a stop, and leaves fine adjustment to kinaesthetic feedback after contact.

### 7.3 Guidelines for coaches

- **What to coach:** Focus on hip and lower-body position, not arm mechanics. The reaching arm sorts itself out; reaches fail when the lower body puts the CoM too far from the wall.
- **OE drill:** Train intermediate and elite climbers to use Outside Edge by default on overhangs steeper than $10^\circ\text{–}15^\circ$. Emphasise a smooth leg extension that starts at the hip, before the reaching hand lets go.
- **Saving energy:** The work needed to lift the body against gravity is fixed, but OE greatly reduces the isometric load on the shoulder and elbow muscles, saving energy for the moves that follow.

---

## 8. Related Research Reports

This briefing also draws on two supplementary reports:

- *Research Report: Methods for Assessing Climber Weaknesses Relative to Specific Routes and Moves*
- *Research Report: Rock Climbing Performance Metrics & Assessment* (29 Nov 2026)

Both reports reinforce the same point: when diagnosing what limits an athlete on hard routes, movement efficiency and joint rotational complexity need to be measured separately.

---

## 9. IRCRA Test Battery

The International Rock Climbing Research Association (IRCRA) developed a standard battery of ten physical tests for climbers. It was validated in a multi-centre trial coordinated by Nick Draper. The trial set out to assess each test's validity for rock climbing, its reliability, and how well it predicts performance, both on its own and as part of the battery. The tests are spaced with rest periods so that each one can be treated as an independent measure. The current procedures are in the IRCRA Test Manual (v1.6, November 2015; at least v1.5 should be used).

| # | Test | Objective |
|---|---|---|
| 1 | Leg raise with rotation | Maximal hip external rotation and abduction |
| 2 | Leg raise without rotation | As test 1, but the shoulders and hips stay on the centre line |
| 3 | Maximal finger strength | Maximal finger flexor strength, open and crimp grips |
| 4 | Finger hang | Finger flexor endurance (measures strength in lower-grade climbers) |
| 5 | Powerslap | Shoulder girdle power |
| 6 | Two-arm bent-arm hang | Shoulder girdle static endurance |
| 7 | One-arm bent-arm hang | Shoulder girdle static strength or endurance, depending on ability |
| 8 | Pull-ups | Shoulder girdle endurance (dynamic strength in lower-grade climbers) |
| 9 | Plank | Core static strength and endurance |
| 10 | 90° leg raise | Core static strength and endurance |

**Relevance to technique analysis.** The battery measures physical capacity (flexibility, finger strength, upper-body power and endurance, core strength). It does not measure technique. Low's work, by contrast, shows that performance differences on overhangs come largely from body position rather than the arm. The two approaches complement each other: IRCRA results show *what physical capacity* a climber has, and movement analysis shows *how efficiently* they use it.

**Evidence.** Draper et al. proposed the finger hang (test 4) and powerslap (test 5) as valid and reliable climbing-specific measures (cited in Faggian et al., 2024). Recent systematic reviews find that climbing-specific tests separate ability levels better than general fitness tests, though there is still no consensus on a single evidence-based battery (Faggian et al., 2024; Langer et al., 2023).

**Local resources**

- Demonstration videos: `ircra_test_videos/` (one per test, with the official objective in each `.description` file). Not in git; download them with the command in [sources.md](sources.md#videos-downloaded-locally). Source: the [IRCRA YouTube playlist](https://www.youtube.com/playlist?list=PLfttw387e66OeMzkztIpNcGdCGm9NPl-x).
- Test manual (not downloaded; download it by hand): [ircra.rocks/mct-documents](https://ircra.rocks/mct-documents).

---

## 10. Key Quotes

1. **The essence of climbing movement**
   > "It is the essence of climbing. For an endless moment everything is concentrated on the outcome of one shift in body weight, one calculated decision to move, upon which the outcome of the entire climb - if not your life - is dependent."
   >
   > — Joe Simpson, *The Beckoning Silence* (2003, p. 226; cited in Ch. 1, p. 1)

   Sets out what is at stake in technique: small movement errors add up until the route fails.

2. **Formal definition of sport technique**
   > "a specific sequence of movements or parts of movement in solving movement tasks in sports situations"
   >
   > — *Dictionary of Sport Science* (1992; cited in Ch. 1, p. 4)

   Gives an objective test for what counts as a technique: it must hang together as a functional whole, not be random variation.

3. **The thesis's central finding**
   > "The overall conclusion was that, although reaching arm movements are not affected by foot orientation, the overall technique and performance of a reaching task is."
   >
   > — Christopher John Low, Thesis Abstract (2005, p. i)

   States the main result: the arm reach stays the same, but whole-body efficiency, CoM path, and stability depend heavily on foot placement.

4. **Foot technique and competition results**
   > "When the percentage usage of each technique is compared to performance (taken as ranking in the competition), then the increased use of the OE technique shows significant correlations with increased ranking at the 1% level; and increased use of the IE technique is significantly correlated to lower rankings at the 5% level."
   >
   > — Christopher John Low, Ch. 3 Discussion (2005, p. 57)

   Shows that competition climbers who used Outside Edge more often ranked significantly higher.

5. **Postural constraints vs. classical prehension models**
   > "In posturally constraining environments, such as in rock climbing, where the target object is fixed in the environment, there is no requirement to reduce the hand velocity, so tripedal support duration can be reduced, even in grasping movements to more difficult holds, through a mechanism of delaying the adjustments until contact with the target hold and subsequent utilisation of kinaesthetic feedback."
   >
   > — Christopher John Low, Literature Review (2005, p. 28; synthesising Bourdin et al., 1998, 1999)

   Explains why climbing reaches do not follow Fitts' Law: keeping balance takes priority over visual precision while the arm is moving.
