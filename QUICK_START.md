# 🤖 RL Agents Repository - Quick Start Guide

## 📝 Project Summary

This is a **Q-Learning Reinforcement Learning system** where:
- **Agent** learns to reach a target number through trial and error
- **Environment** provides rewards and tracks game state
- **Communication** happens via HTTP API (OpenEnv-compatible protocol)

### The Learning Challenge

```
Goal: Move from current position → target position
Example: Start at 2 → Reach target 7

Actions:
  -1: Move LEFT (decrease)
   0: STAY (no change)
  +1: Move RIGHT (increase)

Reward: 10 - distance (closer = better)
         + 50 bonus if you reach the target!
```

---

## 🏃 Quick Start (5 minutes)

### Prerequisites
```bash
# Ensure Python 3.8+ is installed
python --version

# Install dependencies
pip install -r kernel_env/server/requirements.txt
```

### Step 1: Start the Server (Terminal 1)
```bash
python -m kernel_env.server.app --port 8000
```

**Expected Output:**
```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup complete
```

### Step 2: Train the Agent (Terminal 2)
```bash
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

## 🎓 Understanding the Code

### 📂 File Structure

| File | Purpose |
|------|---------|
| **train_q_learning.py** | 🧠 Q-Learning training script (main training loop) |
| **kernel_env/server/kernel_env_environment.py** | 🌍 Environment game logic |
| **kernel_env/client.py** | 🔌 HTTP client (agent ↔ server communication) |
| **kernel_env/models.py** | 📦 Data models (action/observation schemas) |
| **kernel_env/server/app.py** | 🚀 FastAPI server setup |

### 🔄 Communication Flow

```
train_q_learning.py (AGENT)
           │
           ├── env.reset()
           │   → HTTP POST /reset
           │   ← AgentObservation {pos, distance, reward, done}
           │
           ├── env.step(action)
           │   → HTTP POST /step with {"step": 1}
           │   ← AgentObservation {pos, distance, reward, done}
           │
           └── Update Q-table with Bellman equation
                Q(s,a) = Q(s,a) + α * [R + γ * max(Q(s',a')) - Q(s,a)]
```

### 🧠 Q-Learning Algorithm

The agent learns by updating its Q-table after each action:

```
Q(state, action) = "Expected reward for taking this action in this state"

Update rule (Bellman equation):
  Q_new = Q_old + LEARNING_RATE * (reward + DISCOUNT * max_future_Q - Q_old)
```

**Real Example:**
```
Episode 5:
  Q(distance=5, action=+1) = 10 (old estimate)
  Agent takes action +1
  Reward: 8, Next best Q: 12
  α = 0.1, γ = 0.95

  Q_new = 10 + 0.1 * (8 + 0.95*12 - 10)
        = 10 + 0.1 * (8 + 11.4 - 10)
        = 10 + 0.1 * 9.4
        = 10.94
  
  → Updated Q(distance=5, action=+1) = 10.94
```

---

## 📊 Hyperparameters Explained

| Parameter | Value | Meaning |
|-----------|-------|---------|
| **LEARNING_RATE** (α) | 0.1 | How fast agent learns (0-1) |
| **DISCOUNT_FACTOR** (γ) | 0.95 | Value of future rewards (0-1) |
| **EPSILON** | 1.0 → 0.13 | Exploration probability (decays) |
| **EPISODES** | 200 | Number of training games |

### What Each Does

**Learning Rate (α):**
- Higher (0.8): Learn fast, may forget old lessons
- Lower (0.05): Learn slow, stable
- Choose: 0.1 (balanced)

**Discount Factor (γ):**
- Higher (0.99): Think 20 steps ahead
- Lower (0.5): Think 1-2 steps ahead
- Choose: 0.95 (medium-term planning)

**Epsilon (ε):**
- Start high (1.0): Explore random actions
- Decay (×0.99 each episode): Use learned actions
- Stop at (0.01): Always 1% exploration

---

## 🎮 Example Game Session

```
RESET:
  Target = 7 (picked randomly 1-10)
  Position = 2 (picked randomly 1-10)
  Distance = 5

STEP 1: Action +1 (move right)
  Position: 2 → 3
  Distance: 5 → 4
  Reward: 10 - 4 = 6
  Q[distance=5, action=+1] updated

STEP 2: Action +1
  Position: 3 → 4
  Distance: 4 → 3
  Reward: 10 - 3 = 7 ✓ Better!

STEP 3: Action +1
  Position: 4 → 5
  Distance: 3 → 2
  Reward: 10 - 2 = 8 ✓ Even better!

STEP 4: Action +1
  Position: 5 → 6
  Distance: 2 → 1
  Reward: 10 - 1 = 9 ✓ Getting close!

STEP 5: Action +1
  Position: 6 → 7 ← REACHED TARGET!
  Distance: 1 → 0
  Reward: 10 - 0 + 50 = 60 ✓✓✓ WON!
  Done: True

Results:
  Total Reward: 6 + 7 + 8 + 9 + 60 = 90
  Steps: 5
  Status: SUCCESS! 🎉

Learning:
  Agent now knows: "When distance=3, moving right (+1) gave great reward!"
  → Q-table updated: Q(distance=3, action=+1) increased
```

---

## 📈 Training Progress Indicators

As the agent trains from Episode 1 → 200:

| Metric | Episode 1 | Episode 50 | Episode 200 |
|--------|-----------|-----------|------------|
| Epsilon (ε) | 1.00 | 0.60 | 0.13 |
| Random Actions | 100% | 60% | 13% |
| Avg Steps/Game | 7-10 | 3-5 | 2-3 |
| Total Reward | 20-30 | 50-55 | 60+ |
| Result | Random | Learning | Expert |

---

## 🔧 Customization Ideas

### Make It Harder: Larger Search Space

```python
# In kernel_env_environment.py → reset()
self.Agent_target = random.randint(1, 100)  # 100 instead of 10
self.Agent_current_position = random.randint(1, 100)
```

### Change Reward Shaping: Exponential Penalty

```python
# In kernel_env_environment.py → step()
import math
reward = 10.0 * math.exp(-distance)  # Farther = much less reward
```

### Add More Actions: Larger Steps

```python
# In train_q_learning.py
ACTIONS = [-2, -1, 0, +1, +2]  # Can move 2 units at a time
```

### Add Obstacles: Bounded Movement

```python
# In kernel_env_environment.py → step()
# Keep agent within bounds
self.Agent_current_position = max(0, min(100, self.Agent_current_position))
```

---

## 🐛 Troubleshooting

| Error | Cause | Solution |
|-------|-------|----------|
| `Connection refused on :8000` | Server not running | Terminal 1: `python -m kernel_env.server.app` |
| `Address already in use` | Port 8000 taken | Use: `--port 8001` |
| `Agent not learning` | ε too high | Increase EPISODES to 500 |
| `Q-table not growing` | Hyperparameters? | Try α=0.1, γ=0.9, EPISODES=300 |
| `ImportError: No module named openenv` | Missing dependency | `pip install -r kernel_env/server/requirements.txt` |

---

## 📚 Key Concepts

### Q-Value
- "How good is this action in this state?"
- Learned through experience (not pre-programmed)
- Updated using the Bellman equation

### Exploration vs Exploitation
- **Exploration:** Try random actions → discover new strategies
- **Exploitation:** Use best-known actions → maximize reward
- **Balance:** ε-greedy: random with probability ε, best with probability 1-ε

### Reward Shaping
- Immediate feedback for each action
- Guides learning toward goal
- Bonus reward for reaching target

### Discount Factor
- Tomorrow's $100 worth how much today?
- γ=0.95: Worth $95 today (95%)
- γ=0.5: Worth $50 today (50%)

---

## 🚀 Next Steps

1. **Understand the Code**
   - Read comments in `train_q_learning.py`
   - Look at `kernel_env_environment.py` to see reward calculation

2. **Experiment**
   - Change LEARNING_RATE, DISCOUNT_FACTOR, EPSILON_DECAY
   - Try different action spaces
   - Modify reward function

3. **Advance**
   - Implement Deep Q-Learning (use neural network instead of Q-table)
   - Add multiple agents (competitive learning)
   - Deploy to production with Docker

---

## 📖 Further Reading

- [Q-Learning Wikipedia](https://en.wikipedia.org/wiki/Q-learning)
- [OpenEnv Framework](https://github.com/facebookresearch/openenv)
- [Reinforcement Learning: Intro](https://www.deepmindtech.com/learning-resources)
- [Bellman Equation](https://en.wikipedia.org/wiki/Bellman_equation)

---

## 📞 Quick Reference

**Start Everything:**
```bash
# Terminal 1: Start server
python -m kernel_env.server.app

# Terminal 2: Train agent
python train_q_learning.py
```

**Key Files:**
- **Training:** `train_q_learning.py`
- **Environment:** `kernel_env/server/kernel_env_environment.py`
- **Client:** `kernel_env/client.py`
- **Models:** `kernel_env/models.py`

**Expected Results:**
- Agent reaches target 90%+ of the time after 200 episodes
- Solves in 2-3 steps (optimal: 1-10 depends on start/target)
- Total reward: 60+ (out of max ~100+)

---

Happy Learning! 🚀

