# 🎓 Visual Learning Guide - RL Agents Project

## 🔄 High-Level Architecture Diagram

```
┌──────────────────────────────────────────────────────────────────────┐
│                     RL AGENT TRAINING SYSTEM                         │
└──────────────────────────────────────────────────────────────────────┘

                          AGENT (Client)
                     train_q_learning.py
                          │
                ┌─────────┴──────────┐
                │                    │
         HTTP Request          HTTP Response
         (Action)              (Observation)
                │                    │
                ▼                    ▼
           ┌─────────────────────────────┐
           │    FastAPI Server            │
           │    server/app.py            │
           │    (OpenEnv Framework)      │
           └──────────┬──────────────────┘
                      │
                      │ Instantiates
                      ▼
           ┌─────────────────────────────┐
           │  AgentEnvironment           │
           │  kernel_env_environment.py  │
           │  (Game Logic)               │
           └──────────┬──────────────────┘
                      │
                      │ Manages
                      ▼
           ┌─────────────────────────────┐
           │   Game State                 │
           ├─────────────────────────────┤
           │ target = 7                   │
           │ position = 2                 │
           │ distance = 5                 │
           │ reward = 0.0                 │
           │ done = False                 │
           └─────────────────────────────┘
```

---

## 📊 One Complete Episode Flow

```
START EPISODE
│
├─ RESET (1)
│  │
│  ├─ Client: env.reset()
│  │
│  ├─ HTTP POST /reset
│  │          ↓
│  ├─ Server: Create new AgentEnvironment
│  │          Pick target = 7
│  │          Pick start = 2
│  │          distance = 5
│  │
│  └─ Response: AgentObservation
│              {position=2, distance=5, reward=0, done=False}
│
│
├─ LOOP: While not done
│  │
│  ├─ CHOOSE ACTION (2)
│  │  │
│  │  ├─ Look at current state (distance=5)
│  │  │
│  │  ├─ Epsilon-greedy selection:
│  │  │      if random() < ε(0.99):
│  │  │          action = random from [-1, 0, +1]  # EXPLORE
│  │  │      else:
│  │  │          action = arg max Q(distance=5, a)  # EXPLOIT
│  │  │
│  │  └─ Chosen action = +1
│  │
│  ├─ TAKE ACTION (3)
│  │  │
│  │  ├─ Client: env.step(AgentAction(step=+1))
│  │  │
│  │  ├─ HTTP POST /step with body {"step": 1}
│  │  │          ↓
│  │  ├─ Server: UPDATE STATE
│  │  │          position = 2 + 1 = 3
│  │  │          distance = |7 - 3| = 4
│  │  │          reward = 10 - 4 = 6
│  │  │          done = False (not at 7 yet)
│  │  │
│  │  └─ Response: AgentObservation
│  │              {position=3, distance=4, reward=6, done=False}
│  │
│  ├─ UPDATE Q-TABLE (4) [LEARNING HAPPENS HERE!]
│  │  │
│  │  ├─ Extract: next_distance=4, reward=6
│  │  │
│  │  ├─ Find best future Q value:
│  │  │      best_next_Q = max(Q(distance=4, -1),
│  │  │                         Q(distance=4, 0),
│  │  │                         Q(distance=4, +1))
│  │  │      = max(0, 0, 0) = 0 (haven't visited yet)
│  │  │
│  │  ├─ Apply Bellman equation:
│  │  │      target = reward + γ * best_next_Q
│  │  │      target = 6 + 0.95 * 0 = 6
│  │  │      
│  │  │      error = target - Q_old
│  │  │      error = 6 - 0 = 6
│  │  │      
│  │  │      Q_new = Q_old + α * error
│  │  │      Q_new = 0 + 0.1 * 6 = 0.6
│  │  │
│  │  └─ Q(distance=5, action=+1) ← 0.6 ✓ UPDATED!
│  │
│  └─ REPEAT if not done
│     (Continue steps 2-4 until agent reaches target)
│
│
└─ DECAY EPSILON
   ε_new = ε_old * 0.99 = 0.99 * 0.99 = 0.9801
   → Next episode will explore slightly less


END EPISODE
│
├─ Print: Episode 1/200 | Reward: 90 | Distance: 0 | Steps: 5
│
└─ Continue to Episode 2 (with new random target/start)
```

---

## 🎯 State and Action Space

```
STATE (What agent observes)
════════════════════════════
  Agent_distance = |target - position|
  Range: 0 to 9 (depending on start/target)
  
  Examples:
  ├─ distance=0 → At target (goal!)
  ├─ distance=1 → Very close
  ├─ distance=5 → Medium distance
  └─ distance=9 → Very far

ACTION (What agent can do)
════════════════════════════
  Action ∈ {-1, 0, +1}
  
  ├─ -1: Move LEFT (decrease position by 1)
  │   Example: position 5 → 4
  │
  ├─  0: STAY (no change)
  │   Example: position 5 → 5 (usually not optimal!)
  │
  └─ +1: Move RIGHT (increase position by 1)
      Example: position 5 → 6

REWARD (Feedback to agent)
════════════════════════════
  Most cases: reward = 10 - distance
  
  ├─ distance=0 → 10 - 0 = 10 ✓ Good!
  ├─ distance=5 → 10 - 5 = 5
  ├─ distance=9 → 10 - 9 = 1 ✗ Bad
  
  Bonus: If distance=0 (target reached)
  └─ reward += 50 → Total 60 ✓✓ Excellent!
```

---

## 📈 Q-Table Growth Over Training

```
EPISODE 1 (ε=1.0, 100% random exploration)
═══════════════════════════════════════════

Q-Table after episode:
  (distance=5, action=+1) → 6.0    ← Found by random action
  (distance=4, action=+1) → 7.0
  (distance=3, action=+1) → 8.0
  (distance=2, action=+1) → 9.0
  (distance=1, action=+1) → 60.0   ← Reached target!
  
  Size: 5 entries (only visited 5 states)
  Learning: Luck! Found working path by chance


EPISODE 50 (ε=0.60, 60% random, 40% learned)
══════════════════════════════════════════════

Q-Table after episode:
  (distance=1, action=-1) → -12.5   ← Bad action (moving away)
  (distance=1, action= 0) → -8.0    ← Bad action (staying)
  (distance=1, action=+1) → 68.0    ← Good action (reach target!)
  ...
  (distance=5, action=-1) → -25.0   ← Bad (moving away)
  (distance=5, action= 0) → 3.5     ← Okay (staying)
  (distance=5, action=+1) → 24.5    ← Good (moving closer)
  ...
  
  Size: 47 entries (explored more states)
  Learning: Distinguishes good vs bad actions


EPISODE 200 (ε=0.13, 87% learned, 13% random)
═══════════════════════════════════════════════

Q-Table after episode:
  (distance=0, action=-1) → -50.0   ← Very bad (move away from goal)
  (distance=0, action= 0) → 10.0    ← Okay
  (distance=0, action=+1) → -50.0   ← Very bad
  
  (distance=1, action=-1) → -20.5   ← Bad
  (distance=1, action= 0) → 3.5     ← Okay
  (distance=1, action=+1) → 68.0    ← BEST! (reach target)
  
  (distance=2, action=-1) → -15.3   ← Bad
  (distance=2, action= 0) → 2.1     ← Okay
  (distance=2, action=+1) → 45.2    ← Good (get closer)
  
  (distance=3, action=-1) → -10.1   ← Bad
  (distance=3, action= 0) → 1.0     ← Okay
  (distance=3, action=+1) → 38.4    ← Good
  
  (distance=4, action=-1) → -5.2    ← Bad
  (distance=4, action= 0) → 0.5     ← Okay
  (distance=4, action=+1) → 31.6    ← Good
  
  (distance=5, action=-1) → -2.8    ← Bad
  (distance=5, action= 0) → 0.2     ← Okay
  (distance=5, action=+1) → 28.1    ← BEST! (move closer)
  ...
  
  Size: 147 entries (well-explored state space)
  Learning: Optimal policy learned!
            "Always move toward target when far"
            "Always move closer when close"
```

---

## 🧠 Bellman Equation Visualization

```
THE UPDATE EQUATION
═══════════════════════════════════════════════════════════════════

Q(s, a) = Q(s, a) + α * [R + γ * max(Q(s', a')) - Q(s, a)]
  │        │        │   │ │ │   │          │    │
  │        │        │   │ │ │   └── Future value
  │        │        │   │ │ └────────────────────────
  │        │        │   │ └─ Discount factor (0.95)
  │        │        │   └─ Immediate reward
  │        │        │
  │        │        └────── Learning rate (0.1)
  │        │                (How much to change?)
  │        │
  │        └───────────── Old Q-value estimate
  │
  └─────────────────────── New Q-value


STEP-BY-STEP EXAMPLE
═══════════════════════════════════════════════════════════════════

Situation:
  └─ Agent at distance=5, chooses action=+1

Before action:
  └─ Q(distance=5, action=+1) = 10.0 (old estimate)

After action:
  ├─ New distance = 4 (got closer!)
  ├─ Reward = 10 - 4 = 6.0 (positive feedback!)
  └─ Best future value = max(Q(distance=4, ...)) = 8.0

Bellman Update:
  ├─ target = 6.0 + 0.95 * 8.0 = 6.0 + 7.6 = 13.6
  ├─ error = 13.6 - 10.0 = 3.6 (we were underestimating!)
  ├─ adjustment = 0.1 * 3.6 = 0.36 (scaled by learning rate)
  └─ Q_new = 10.0 + 0.36 = 10.36

After update:
  └─ Q(distance=5, action=+1) = 10.36 ✓ (slightly higher)

Intuition:
  "We thought this action was worth 10.0, but it turned out
   to be worth about 13.6. We shouldn't change our estimate
   completely (might be luck), so we move 10% of the way
   toward 13.6."


WHAT IF WE MOVE AWAY?
═══════════════════════════════════════════════════════════════════

Situation:
  └─ Agent at distance=5, chooses (bad) action=-1

After action:
  ├─ New distance = 6 (got farther!)
  ├─ Reward = 10 - 6 = 4.0 (worse feedback)
  └─ Best future value = max(Q(distance=6, ...)) = 5.0

Bellman Update:
  ├─ target = 4.0 + 0.95 * 5.0 = 4.0 + 4.75 = 8.75
  ├─ error = 8.75 - 10.0 = -1.25 (we were overestimating!)
  ├─ adjustment = 0.1 * (-1.25) = -0.125 (negative change)
  └─ Q_new = 10.0 - 0.125 = 9.875

After update:
  └─ Q(distance=5, action=-1) = 9.875 ✓ (slightly lower)

Intuition:
  "We thought moving away was worth 10.0, but it only gave
   8.75. It's not as good as we thought. Reduce the value."
```

---

## 🔗 Communication Protocol

```
CLIENT (train_q_learning.py)          SERVER (app.py + environment)
═════════════════════════════════════════════════════════════════════════

1. RESET REQUEST
  │
  ├─ Create: KernelEnv(base_url="http://localhost:8000")
  │
  ├─ Call: client.reset()
  │           │
  └──→ HTTP POST /reset
           │
           ├─ Server receives: empty body
           │
           ├─ Creates: AgentEnvironment()
           │
           ├─ Calls: env.reset()
           │        ├─ Pick target = 7
           │        ├─ Pick position = 2
           │        └─ distance = 5
           │
           ├─ Creates response: {
           │     "observation": {
           │       "Agent_current_position": 2,
           │       "Agent_distance": 5
           │     },
           │     "reward": 0.0,
           │     "done": false
           │   }
           │
  ←────────────────────────────————
  │
  ├─ Receives JSON
  │
  ├─ Client._parse_result() deserializes:
  │     AgentObservation(
  │       Agent_current_position=2,
  │       Agent_distance=5,
  │       reward=0.0,
  │       done=False
  │     )
  │
  ├─ Training code accesses:
  │   result.observation.Agent_distance  ← 5
  │
  └─ Agent is ready!


2. STEP REQUEST (repeat in loop)
  │
  ├─ Agent decides: action = +1 (move right)
  │
  ├─ Create: AgentAction(step=1)
  │
  ├─ Call: client.step(action)
  │           │
  │           ├─ Client._step_payload() serializes:
  │           │    {"step": 1}
  │           │
  └─────────→ HTTP POST /step with body {"step": 1}
               │
               ├─ Server receives: {"step": 1}
               │
               ├─ Deserialize: AgentAction(step=1)
               │
               ├─ Calls: env.step(action)
               │        ├─ position = 2 + 1 = 3
               │        ├─ distance = |7 - 3| = 4
               │        ├─ reward = 10 - 4 = 6
               │        └─ done = false
               │
               ├─ Creates response: {
               │     "observation": {
               │       "Agent_current_position": 3,
               │       "Agent_distance": 4
               │     },
               │     "reward": 6.0,
               │     "done": false
               │   }
               │
  ←────────────────────────────────
  │
  ├─ Receives JSON
  │
  ├─ Client._parse_result() deserializes
  │
  ├─ Training code:
  │   ├─ Reads: result.observation.Agent_distance  ← 4
  │   ├─ Reads: result.reward  ← 6.0
  │   ├─ Reads: result.done  ← False
  │   │
  │   └─ Updates Q-table:
  │       Q(distance=5, action=+1) = 0.6
  │
  └─ Loop continues (goto 2.1 if not done)
```

---

## 🎲 Epsilon Decay Curve

```
Exploration Rate Over Time
════════════════════════════════════════════════════════════════════

Epsilon (ε)
1.0 │ ****
    │ *   **
0.9 │      ***
    │         ***
0.8 │            ****
    │                 ****
0.7 │                     ****
    │                         ****
0.6 │                             ****
    │                                 ****
0.5 │                                     ****
    │                                         ****
0.4 │                                             ****
    │                                                 ***
0.3 │                                                    ***
    │                                                       ***
0.2 │                                                          ***
    │                                                             **
0.1 │                                                               ****
    │                                                                   ****
0.0     │____│____│____│____│____│____│____│____│____│____│____│____│
    Episode:  0   20   40   60   80  100  120  140  160  180  200

Formula: ε = max(MIN_EPSILON, ε * EPSILON_DECAY)
         ε = max(0.01, ε * 0.99)

Key Points:
  ├─ Episode 1: ε=1.00 → 100% random exploration
  ├─ Episode 50: ε=0.60 → 60% random, 40% learned
  ├─ Episode 100: ε=0.37 → 37% random, 63% learned
  ├─ Episode 150: ε=0.22 → 22% random, 78% learned
  └─ Episode 200: ε=0.13 → 13% random, 87% learned

Interpretation:
  ├─ Early episodes: Explore broad search space
  ├─ Mid episodes: Learning improves, explore less
  └─ Late episodes: Exploit good policies, rare exploration
```

---

## 🏆 Performance Metrics Evolution

```
METRIC 1: Total Reward Per Episode
═══════════════════════════════════════════════════════════════════

Reward
  80 │                                               ✓
  70 │                                          ✓   ✓
  60 │                                    ✓    ✓    ✓
  50 │                              ✓    ✓   ✓
  40 │                        ✓    ✓            
  30 │                  ✓    ✓  
  20 │            ✓    ✓
  10 │      ✓   ✓
   0 └─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬
     0  20  40  60  80  100 120 140 160 180 200
     Episode

     Trend: ↗ (upward) - Learning improving!

METRIC 2: Steps to Completion
═══════════════════════════════════════════════════════════════════

Steps
  10 │ ✓
   9 │ ✓ ✓
   8 │   ✓ ✓
   7 │     ✓
   6 │       ✓ ✓
   5 │         ✓ ✓
   4 │           ✓   ✓ ✓
   3 │              ✓ ✓ ✓ ✓
   2 │                  ✓ ✓ ✓
   1 │                      ✓
   0 └─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─
     0  20  40  60  80  100 120 140 160 180 200
     Episode

     Trend: ↘ (downward) - Solving faster!

METRIC 3: Success Rate (Distance = 0)
═══════════════════════════════════════════════════════════════════

Success %
  100 │                                      ✓ ✓ ✓
       │                                   ✓ ✓ ✓ ✓
   90 │                                ✓ ✓ ✓
       │                              ✓
   80 │                         ✓ ✓ ✓
       │                      ✓ ✓
   70 │                    ✓ ✓
       │                ✓ ✓
   60 │              ✓
       │           ✓ ✓
   50 │        ✓ ✓
       │      ✓
   40 │    ✓ ✓
       │   ✓
   30 │ ✓ ✓
       │                           
   20 │✓
    0 └─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─
     0  20  40  60  80  100 120 140 160 180 200
     Episode

     Trend: ↗ (upward) - Success rate increasing!
```

---

Happy Learning! 🚀

