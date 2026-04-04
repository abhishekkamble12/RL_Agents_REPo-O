# 🤖 RL Agents Project - Complete Architecture Guide

## 📋 Quick Overview

This is a **Reinforcement Learning (Q-Learning) system** where:
- An **Agent** learns to reach a target number by trial and error
- An **Environment Server** provides reward feedback
- They communicate via **HTTP API** (OpenEnv protocol)

### The Loop:
```
Agent                            Environment Server
  │                                     │
  ├──── 1. /reset ─────────────────────>│  (Reset environment, pick random target)
  │<──────── observation ─────────────────┤
  │
  ├──── 2. Choose action (e.g., +1) ────>│
  │<──────── observation + reward ───────┤
  │     (new position, distance, reward)
  │
  │ (Repeat step 2 until DONE)
  │
  └──── 3. Update Q-table ────────────────┘  (Agent's brain learns)
```

---

## 🏗️ Project Structure

```
d:\RL_Agents_REPo-O/
├── main.py                          # Entry point (currently minimal)
├── train_q_learning.py              # 🧠 Q-LEARNING TRAINING SCRIPT
├── README.md                        # Project overview
├── pyproject.toml                   # Python dependencies
│
└── kernel_env/                      # Environment package
    ├── models.py                    # 📦 Data schemas (Action/Observation)
    ├── client.py                    # 🔌 HTTP client to talk to server
    ├── openenv.yaml                 # Configuration for OpenEnv
    ├── pyproject.toml               # Package dependencies
    │
    └── server/
        ├── app.py                   # 🚀 FastAPI server entry point
        ├── kernel_env_environment.py # 🌍 ACTUAL ENVIRONMENT LOGIC
        ├── Dockerfile               # 🐳 Containerization
        └── requirements.txt         # Dependencies
```

---

## 🧠 Core Components Explained

### 1. **Agent (train_q_learning.py)**

**Role:** Learns to solve the problem

**Key Variables:**
- `Q-table`: Dictionary storing `(state, action) → Q-value` pairs
  - `Q-value` = "How good is this action in this state?"
- `state`: Distance from target (simplified!)
- `action`: -1 (decrease), 0 (hold), +1 (increase)

**Algorithm: Q-Learning**

```
For each episode:
  1. Reset environment → get initial distance
  2. While not done:
     a. Choose action using ε-greedy (explore vs exploit)
     b. Send action to server
     c. Get back: new_distance, reward, done flag
     d. UPDATE Q-TABLE using Bellman equation:
        Q(s,a) = Q(s,a) + α * [R + γ * max(Q(s',a')) - Q(s,a)]
     e. Move to next state
  3. Decay epsilon (less exploration, more exploitation)
```

**Hyperparameters:**
| Parameter | Value | Meaning |
|-----------|-------|---------|
| `LEARNING_RATE (α)` | 0.1 | How fast agent learns (0-1) |
| `DISCOUNT_FACTOR (γ)` | 0.95 | Value of future rewards (0-1) |
| `EPSILON` | 1.0 → 0.13 | Exploration rate (decays over time) |
| `EPISODES` | 200 | Number of training games |

---

### 2. **Environment Server (kernel_env/server/kernel_env_environment.py)**

**Role:** Manages game state, calculates rewards, determines when agent wins

**State:**
- `Agent_target`: Random number 1-10 that agent must reach
- `Agent_current_position`: Where agent is currently at
- `step_count`: How many actions taken (prevent infinite loops)

**Reward System:**
```
base_reward = 10 - distance
if reached_target:
    reward += 50  # BIG BONUS for winning
total_reward = base_reward

Done when:
  - Agent reaches target (success!)
  - Step count exceeds 50 (prevent infinite loops)
```

**Example:**
```
Episode starts:
  Target = 7, Position = 2, Distance = 5
  Reward = 10 - 5 = 5

Agent takes action +1:
  Position = 3, Distance = 4
  Reward = 10 - 4 = 6

Agent reaches target (Position = 7):
  Distance = 0
  Reward = 10 - 0 + 50 = 60 ✅
```

---

### 3. **Data Models (kernel_env/models.py)**

Using **Pydantic** for strict data validation:

```python
AgentAction:
  - step: int  # What agent sends (-1, 0, +1)

AgentObservation:
  - Agent_current_position: int
  - Agent_distance: int
  - reward: float
  - done: bool
```

---

### 4. **HTTP Communication (kernel_env/client.py)**

Client connects to server and handles serialization/deserialization.

**Flow:**
1. Client calls `env.reset()`
   - Sends HTTP request to `/reset`
   - Server creates new episode
   - Returns `AgentObservation`

2. Client calls `env.step(action)`
   - Sends HTTP request to `/step` with action JSON
   - Server processes action
   - Returns new `AgentObservation` + reward

---

## 📊 Learning Progression

As training progresses, the agent learns better policies:

| Episode | Epsilon | Behavior | Result |
|---------|---------|----------|--------|
| 1 | 1.00 | 100% random exploration | ~5-10 steps, poor reward |
| 50 | 0.60 | 60% random, 40% learned | ~3-5 steps, improving |
| 200 | 0.13 | 87% learned, 13% random | ~2-3 steps, good policy |

---

## 🔄 Full Example: One Episode

```
RESET:
  🎲 Random Target = 8
  🎲 Random Start = 3
  Distance = 5

STEP 1:
  ε = 1.0 → Random action: +1
  Position: 3 → 4, Distance: 5 → 4
  Reward: 10 - 4 = 6
  Update Q-table[distance=5, action=+1] = 6

STEP 2:
  ε = 1.0 → Random action: +1
  Position: 4 → 5, Distance: 4 → 3
  Reward: 10 - 3 = 7
  Update Q-table[distance=4, action=+1]

STEP 3:
  ε = 1.0 → Random action: +1
  Position: 5 → 6, Distance: 3 → 2
  Reward: 10 - 2 = 8

STEP 4:
  ε = 1.0 → Random action: +1
  Position: 6 → 7, Distance: 2 → 1
  Reward: 10 - 1 = 9

STEP 5:
  ε = 1.0 → Random action: +1
  Position: 7 → 8, Distance: 1 → 0
  Reward: 10 - 0 + 50 = 60 ✅ WON!
  Done = True

RESULTS:
  Total Reward: 6 + 7 + 8 + 9 + 60 = 90
  Steps Taken: 5
  Decay epsilon: 1.0 * 0.99 = 0.99

→ Later episodes: Agent uses learned Q-values instead of random actions!
```

---

## 🚀 Running the Project

### Prerequisites
```bash
# Environment must be set up
pip install -r kernel_env/server/requirements.txt
```

### Step 1: Start the Server
```bash
# Terminal 1
python -m kernel_env.server.app --port 8000
```

### Step 2: Train the Agent
```bash
# Terminal 2
python train_q_learning.py
```

**Expected Output:**
```
🚀 Starting Q-Learning Training session on OpenEnv API...
   Hyperparameters: α=0.1, γ=0.95, ε₀=1.0
   Episodes: 200, Actions: [-1, 0, 1]

Episode 10/200 | Total Reward: 47.3 | Final Distance: 0 | Steps: 4 | Epsilon: 0.905
Episode 20/200 | Total Reward: 52.1 | Final Distance: 0 | Steps: 3 | Epsilon: 0.818
...
Episode 200/200 | Total Reward: 59.8 | Final Distance: 0 | Steps: 2 | Epsilon: 0.132

✅ Training complete!
   Q-table has 147 entries
   Final epsilon: 0.1321
```

---

## 🎓 Key Learning Concepts

### **1. Q-Learning (Model-Free RL)**
- Agent learns `Q-values` without knowing environment model
- Q-value = expected reward for taking action in state
- Uses **Bellman equation** to update estimates

### **2. Exploration vs Exploitation**
- **Exploration (ε):** Try random actions → discover new strategies
- **Exploitation (1-ε):** Use best-known actions → get rewards
- Balance via **ε-greedy** strategy

### **3. Reward Shaping**
- Environment gives immediate reward for each step
- Bonus reward for reaching target
- Penalties implicitly through negative rewards

### **4. Discounting (γ)**
- Future rewards worth less than immediate ones
- γ=0: myopic (ignore future)
- γ=0.99: farsighted (plan ahead)

---

## 📈 Performance Metrics

**What to monitor:**
- **Total Reward per Episode:** Should increase over time
- **Steps to Completion:** Should decrease (more efficient)
- **Final Distance:** Should reach 0 (success)
- **Epsilon:** Should decrease (less exploration needed)

---

## 🔧 Customization Ideas

### Make it Harder:
```python
# Larger search space
self.Agent_target = random.randint(1, 100)
self.Agent_current_position = random.randint(1, 100)
```

### Different Reward:
```python
# Exponential punishment for distance
reward = 10.0 * math.exp(-distance)  # Farther = dramatically less reward
```

### Change Action Space:
```python
# Larger steps
ACTIONS = [-2, -1, 0, +1, +2]
```

### Add Obstacles:
```python
# Can't go below 0 or above 100
self.Agent_current_position = max(0, min(100, self.Agent_current_position + step))
```

---

## 🐛 Debugging Tips

| Issue | Cause | Fix |
|-------|-------|-----|
| Agent not learning | ε too high (still exploring) | Increase episodes, check learning rate |
| Agent stuck | Reward too flat | Shape rewards better |
| Server won't start | Port already in use | Try `--port 8001` |
| Slow training | Environment slow, high latency | Run locally, reduce episodes initially |

---

## 📚 Further Reading

- **Q-Learning:** https://en.wikipedia.org/wiki/Q-learning
- **OpenEnv:** Framework for distributed environments
- **Bellman Equation:** Optimal value function recursive relation
- **Markov Decision Process:** Mathematical framework for RL

---

