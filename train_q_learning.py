"""
╔════════════════════════════════════════════════════════════════════════════╗
║                   Q-LEARNING AGENT TRAINING SCRIPT                         ║
║                                                                            ║
║ This script trains a Reinforcement Learning agent to reach a target number ║
║ by learning from interactions with a remote server (OpenEnv protocol).     ║
╚════════════════════════════════════════════════════════════════════════════╝

📚 THEORY: What is Q-Learning?
═══════════════════════════════════════════════════════════════════════════

Q-Learning is a MODEL-FREE reinforcement learning algorithm. The agent learns by
trial and error, without needing to understand the environment's internal rules.

CORE CONCEPT: Q-Value
  Q(state, action) represents: "If I'm in this state and take this action,
  what total reward can I expect to get?"

  Example:
    Q(distance=5, action=+1) = 15.3  ← "Moving forward when 5 away gives 15.3 reward"
    Q(distance=5, action=-1) = 8.2   ← "Moving backward when 5 away gives only 8.2 reward"
  
  → Agent should take the action with highest Q-value!

LEARNING: Bellman Equation
  The Q-value gets updated after each action using this formula:
  
    Q(s, a) ← Q(s, a) + α * [R + γ * max(Q(s', a')) - Q(s, a)]
  
  In English:
    new Q-value = old Q-value + learning_rate * (temporal difference error)
    
  Where:
    - Q(s, a)      = old estimate (what we thought before)
    - R            = immediate reward we just received
    - γ * max(...) = discounted future reward (best we can do from next state)
    - [R + γ*...] = our new estimate (better informed)
    - error        = (new estimate - old estimate) — how wrong were we?
    - α            = learning_rate — how much do we trust this error?


🎮 THE TRAINING LOOP (Simplified)
═══════════════════════════════════════════════════════════════════════════

Episode 1:
  │
  ├─ RESET: Server picks random target, agent picks random start
  │
  ├─ Step 1: See state → Choose action (mostly random, since ε=1.0)
  │          → Send to server → Get reward + new state
  │          → Update Q-table using Bellman equation
  │
  ├─ Step 2: See new state → Choose action → Get reward → Update Q-table
  │
  └─ ...repeat until agent reaches target OR max steps exceeded

Episode 2:
  │
  ├─ RESET: New random target and start
  │
  └─ Steps: Same as above, but ε slightly lower
             → Less random, more exploitation
             → Uses Q-values learned in Episode 1

...

Episode 200:
  └─ Steps: Agent mostly uses learned Q-values (ε ≈ 0.13)
             Finds solution quickly (few steps!)


📊 WHAT IMPROVES OVER TIME?
═══════════════════════════════════════════════════════════════════════════

Episodes 1-50:   Exploration phase (lots of random actions)
                 ├─ Q-table gets populated with values
                 └─ Total reward: ~20-40 (poor performance)

Episodes 50-150: Learning phase (more exploitation, still some exploration)
                 ├─ Q-values refine, agent finds patterns
                 └─ Total reward: ~50-60 (good performance)

Episodes 150-200: Exploitation phase (mostly using learned policy)
                  ├─ Agent rarely needs random exploration
                  └─ Total reward: ~60 (excellent, consistent performance)

📈 Expected progression:
   Reward: 20 → 45 → 55 → 60
   Steps:  5-10 → 3-5 → 2-3 → 1-2

"""

import time
import random
import numpy as np
from collections import defaultdict

# Import the client class that connects to the environment server
from kernel_env.client import KernelEnv

# Import the action model — this is what we send to the server
from kernel_env.models import AgentAction

# ╔════════════════════════════════════════════════════════════════════════════╗
# ║                        HYPERPARAMETERS                                     ║
# ║                   (These control how the agent learns)                     ║
# ╚════════════════════════════════════════════════════════════════════════════╝

# ► LEARNING_RATE (α) — Controls how fast the agent learns
#   ┌─────────────────────────────────────────────────────────┐
#   │ Q(s,a) ← Q(s,a) + LEARNING_RATE * (error)              │
#   └─────────────────────────────────────────────────────────┘
#   
#   - Higher (0.5-1.0): Learns quickly BUT may be unstable/forget old lessons
#   - Lower (0.01-0.1): Learns slowly BUT more stable and consistent
#   - Typical: 0.1 (slow but steady learning)
#
#   💡 Intuition: "How much do you trust each new experience?"
LEARNING_RATE = 0.1

# ► DISCOUNT_FACTOR (γ) — How much the agent values future vs immediate rewards
#   ┌─────────────────────────────────────────────────────────┐
#   │ reward = immediate + DISCOUNT_FACTOR * future_reward    │
#   └─────────────────────────────────────────────────────────┘
#
#   - High (0.95-0.99): "Future rewards matter a lot"
#     → Agent plans ahead, willing to sacrifice now for bigger payoff later
#     → Good for long-horizon problems
#   
#   - Low (0.1-0.3): "Only immediate rewards matter"
#     → Agent is greedy, optimizes only next step
#     → Good for short-horizon problems
#   
#   - Typical: 0.95 (medium-term planning)
#
#   💡 Intuition: "How much do you care about your future?"
#   
#   Example:
#     γ = 0.95 → Future 10 steps later worth 95%^10 ≈ 59% of original value
#     γ = 0.99 → Future 10 steps later worth 99%^10 ≈ 90% of original value
DISCOUNT_FACTOR = 0.95

# ► EPSILON (ε) — The exploration rate (probability of random action)
#   ┌─────────────────────────────────────────────────────────┐
#   │ Exploration vs Exploitation Dilemma:                    │
#   │ - Random (explore):     Try new things, discover surprise│
#   │ - Best known (exploit): Use what you've learned already  │
#   └─────────────────────────────────────────────────────────┘
#
#   With ε-GREEDY strategy:
#     if random() < epsilon:
#         action = random choice      ← EXPLORE (probability = ε)
#     else:
#         action = best Q-value       ← EXPLOIT (probability = 1-ε)
#
#   - Episode 1:   ε = 1.00 → 100% random exploration, 0% exploitation
#   - Episode 100: ε = 0.37 → 37% random, 63% best-known
#   - Episode 200: ε = 0.13 → 13% random, 87% best-known
#
#   💡 Why start high? Prevents agent from getting stuck in local optima!
EPSILON = 1.0        # ← Start: Pure exploration

# ► EPSILON_DECAY — How much to reduce epsilon after each episode
#   ε_new = ε_old * EPSILON_DECAY
#
#   - High decay (0.95): Quickly rely on learned policy
#   - Low decay (0.999): Slowly increase exploitation
#   - Typical: 0.99 (smooth transition)
#
#   💡 We want to explore early (try everything), then exploit later (use best)
EPSILON_DECAY = 0.99 # ← Decay: Gradually shift to exploitation

# ► MIN_EPSILON — Never reduce epsilon below this (always keep exploring a bit)
#   Why? Prevents agent from getting stuck if environment changes or if it
#   found only a local optimum (not global optimum).
MIN_EPSILON = 0.01   # ← Floor: Always 1% random exploration

# ► EPISODES — How many games (reset → done) we play during training
#   More episodes = potentially better learning, but slower training.
#   - 50: Quick training, decent results
#   - 200: Good results, balanced
#   - 500+: Excellent results, longer time
EPISODES = 200

# ► ACTION_SPACE — All possible actions the agent can take
#   Our environment supports 3 discrete actions:
#   - -1: Move LEFT (decrease position)  ← Try to reach target from above
#   -  0: STAY (no change)               ← Conservative action
#   -  1: Move RIGHT (increase position) ← Try to reach target from below
#
#   The agent's goal: Learn which action is best in each situation!
ACTIONS = [-1, 0, 1]


def choose_action(state, q_table, epsilon):
    """
    ╔════════════════════════════════════════════════════════════════════════╗
    ║            EPSILON-GREEDY ACTION SELECTION STRATEGY                    ║
    ║        (The core of the exploration vs exploitation tradeoff)          ║
    ╚════════════════════════════════════════════════════════════════════════╝

    This function implements the fundamental RL tradeoff:
    
    EXPLORATION: "Let me try random actions to discover new strategies!"
      ├─ Helps agent find solutions it haven't tried yet
      └─ Risk: May waste time on bad actions
    
    EXPLOITATION: "Let me use actions I know are good!"
      ├─ Maximizes immediate reward
      └─ Risk: May miss even better actions the agent hasn't discovered

    ε-GREEDY STRATEGY (Epsilon-Greedy):
    ┌──────────────────────────────────────────────────────────────┐
    │ if random() < epsilon:                                       │
    │     return random_action()  ← EXPLORE (probability = ε)      │
    │ else:                                                        │
    │     return best_known_action()  ← EXPLOIT (probability = 1-ε)│
    └──────────────────────────────────────────────────────────────┘

    EXAMPLE PROGRESSION:
      Episode 1:   ε = 1.00 → 100% random, 0% best-known
                   Agent flails around randomly (pure exploration)
      
      Episode 50:  ε = 0.60 → 60% random, 40% best-known
                   Agent starts using learned knowledge, still explores
      
      Episode 100: ε = 0.37 → 37% random, 63% best-known
                   Agent mostly trusts its learning, occasional exploration
      
      Episode 200: ε = 0.13 → 13% random, 87% best-known
                   Agent mostly exploits learned policy, rare exploration

    WHY THIS WORKS:
    ├─ Early episodes: Explore broadly to populate Q-table
    ├─ Middle: Transition to using learned values
    └─ Late episodes: Mostly use learned policy (fewer random actions)

    Args:
        state (int): Current observed state (distance from target)
        q_table (dict): Q-value lookup table: (state, action) → Q-value (float)
        epsilon (float): Current exploration rate (0.0 to 1.0)
            0.0 = pure exploitation (always use best known action)
            1.0 = pure exploration (always random)
            0.5 = 50-50 mix

    Returns:
        int: The chosen action (-1, 0, or +1)
    """
    
    # ────────────────────────────────────────────────────────────────────────
    # EXPLORATION: With probability epsilon, take a random action
    # ────────────────────────────────────────────────────────────────────────
    if random.uniform(0, 1) < epsilon:
        # 🎲 Pick a random action from the action space
        # This lets the agent discover strategies it hasn't tried yet
        return random.choice(ACTIONS)
    
    # ────────────────────────────────────────────────────────────────────────
    # EXPLOITATION: Otherwise, take the best known action
    # ────────────────────────────────────────────────────────────────────────
    else:
        # Look up Q-values for ALL possible actions in the current state
        # If an action hasn't been tried yet, its Q-value is 0.0 (default)
        q_values = [q_table[(state, a)] for a in ACTIONS]
        
        # Find the maximum Q-value
        max_q = max(q_values)
        
        # IMPORTANT: If multiple actions have the same Q-value (tie),
        # randomly pick among them. This prevents the agent from always
        # picking the same action when multiple are equally good!
        best_actions = [i for i, q in enumerate(q_values) if q == max_q]
        best_action_index = random.choice(best_actions)
        
        return ACTIONS[best_action_index]


def train_agent():
    """
    ╔════════════════════════════════════════════════════════════════════════╗
    ║               MAIN TRAINING LOOP FOR Q-LEARNING AGENT                  ║
    ║                  (This is where the learning happens!)                 ║
    ╚════════════════════════════════════════════════════════════════════════╝

    High-Level Structure:
      
      For each episode:
        1. Reset environment → get initial state
        2. While not done:
           a. Choose action using ε-greedy
           b. Send action to server
           c. Get back: (new_state, reward, done)
           d. Update Q-table using Bellman equation
           e. Move to next state
        3. Decay epsilon (reduce randomness)
        4. Print progress

    The core learning equation (Bellman update):
      Q(s,a) ← Q(s,a) + α * [R + γ * max(Q(s',a')) - Q(s,a)]
      │        │        │   │  │ │ │   │         │
      │        │        │   │  │ │ │   └─ Best future value
      │        │        │   │  │ │ └───── Discount factor
      │        │        │   │  │ └─ 0 if terminal state
      │        │        │   │  └─── Immediate reward
      │        │        │   └────── "Target" (what Q should be)
      │        │        └────────── "Error" (how wrong were we?)
      │        └────────────────── Old Q-value
      └─ New Q-value (updated!)

    ⚠️  IMPORTANT: Server must be running before calling this function!
        Terminal 1: python -m kernel_env.server.app --port 8000
        Terminal 2: python train_q_learning.py
    """
    
    print("🚀 Starting Q-Learning Training session on OpenEnv API...")
    print(f"   Hyperparameters: α={LEARNING_RATE}, γ={DISCOUNT_FACTOR}, ε₀={EPSILON}")
    print(f"   Episodes: {EPISODES}, Actions: {ACTIONS}")
    print()

    # ════════════════════════════════════════════════════════════════════════
    # THE BRAIN: Q-TABLE
    # ════════════════════════════════════════════════════════════════════════
    #
    # The Q-table is a lookup dictionary storing learned values:
    #   Key: (state, action) tuple
    #   Value: Q-value (float)
    #
    # Example entries:
    #   q_table[(distance=5, action=+1)] = 15.3  ← good to move forward
    #   q_table[(distance=5, action=-1)] = -7.2  ← bad to move backward
    #   q_table[(distance=1, action=+1)] = 8.5   ← less favorable when close
    #
    # We use defaultdict(float) so unvisited states return 0.0 by default.
    # This is called "optimistic initialization" — we assume unknown actions
    # might be good, so we explore them!
    #
    q_table = defaultdict(float)

    epsilon = EPSILON

    # ════════════════════════════════════════════════════════════════════════
    # CONNECT TO ENVIRONMENT SERVER
    # ════════════════════════════════════════════════════════════════════════
    #
    # The `with` statement is a Python context manager. It ensures:
    #   1. Connection opens when entering the block
    #   2. Connection closes automatically when exiting (even if error!)
    #
    # This is good practice for resource management.
    #
    # ⚠️  ERROR: "Connection refused"?
    #     → Server not running! Start it in another terminal:
    #        python -m kernel_env.server.app --port 8000
    #
    with KernelEnv(base_url="http://localhost:8000") as env:
        for episode in range(EPISODES):

            # ══════════════════════════════════════════════════════════════
            # STEP 1: RESET — Start new episode
            # ══════════════════════════════════════════════════════════════
            
            # Send HTTP request to server: POST /reset
            # Server creates a fresh environment:
            #   - Picks random target (1-10)
            #   - Picks random starting position (1-10)
            #   - Resets step counter
            #
            # We get back an AgentObservation with current state
            result = env.reset()
            current_distance = result.observation.Agent_distance
            done = False
            total_reward = 0
            steps = 0

            # ══════════════════════════════════════════════════════════════
            # EPISODE LOOP — Repeat until done or max steps
            # ══════════════════════════════════════════════════════════════
            while not done:

                # ──────────────────────────────────────────────────────────
                # STEP 2: CHOOSE ACTION (Exploration vs Exploitation)
                # ──────────────────────────────────────────────────────────
                
                # Call choose_action() which returns -1, 0, or +1 based on:
                #   - Current QI-table values (exploitation)
                #   - Random choice with probability epsilon (exploration)
                action_value = choose_action(current_distance, q_table, epsilon)
                action = AgentAction(step=action_value)

                # ──────────────────────────────────────────────────────────
                # STEP 3: TAKE ACTION — Send to server & get feedback
                # ──────────────────────────────────────────────────────────
                
                # Send HTTP request: POST /step with {"step": action_value}
                # Server processes the action:
                #   1. Updates position: position += action
                #   2. Calculates new distance
                #   3. Calculates reward: 10 - distance (higher if closer)
                #   4. Checks if done: distance == 0?
                #
                # We get back a StepResult containing:
                #   - observation: New AgentObservation
                #   - reward: Immediate reward for this action
                #   - done: Whether episode is finished
                #
                step_result = env.step(action)
                next_distance = step_result.observation.Agent_distance
                reward = step_result.reward
                done = step_result.done

                # ──────────────────────────────────────────────────────────
                # STEP 4: UPDATE Q-TABLE (LEARNING!)
                # ──────────────────────────────────────────────────────────
                
                # This is the core of Q-Learning: the Bellman equation.
                # It updates our Q-value estimate based on new experience.
                #
                # THE MATH:
                #   Q(s,a) ← Q(s,a) + α * [R + γ * max(Q(s',a')) - Q(s,a)]
                #
                # THE INTUITION:
                #   "We thought taking action a in state s was worth Q(s,a).
                #    But now we see it actually gives reward R and leads to
                #    a state with max value max(Q(s',a')).
                #    So we adjust our estimate!"
                #
                # EXAMPLE:
                #   Old Q: Q(distance=5, action=+1) = 10
                #   Reward: 8
                #   Best next Q: max(Q(distance=4, ...)) = 12
                #   α (learning rate): 0.1
                #   γ (discount): 0.95
                #
                #   Target = R + γ * max(Q(s',a'))
                #          = 8 + 0.95 * 12
                #          = 8 + 11.4
                #          = 19.4
                #
                #   Error = 19.4 - 10 = 9.4
                #   Update = α * Error = 0.1 * 9.4 = 0.94
                #   New Q = 10 + 0.94 = 10.94
                #
                #   → We were too pessimistic! Revise upward.

                # Find the best Q-value achievable from the NEXT state
                # This is: max(Q(s',a')) where s' is the next state
                # and a' ranges over all possible actions
                best_next_q = max([q_table[(next_distance, a)] for a in ACTIONS])

                # Current Q-value for the action we just took
                old_q = q_table[(current_distance, action_value)]

                # Apply the Bellman equation: compute the new Q-value
                # target = R + γ * max(Q(s',a'))
                # error = target - old_q
                # new_q = old_q + α * error
                new_q = old_q + LEARNING_RATE * (reward + DISCOUNT_FACTOR * best_next_q - old_q)

                # Store the updated Q-value back in the table
                # This is how the agent "learns" — by updating its value estimates
                q_table[(current_distance, action_value)] = new_q

                # ──────────────────────────────────────────────────────────
                # STEP 5: MOVE TO NEXT STATE
                # ──────────────────────────────────────────────────────────
                
                current_distance = next_distance
                total_reward += reward
                steps += 1

                # Safety check: Break if episode is taking too long
                # (Indicates agent is stuck in a loop)
                if steps > 100:
                    break

            # ══════════════════════════════════════════════════════════════
            # EPSILON DECAY — Transition from exploration to exploitation
            # ══════════════════════════════════════════════════════════════
            
            # After each episode, reduce epsilon so the agent relies more on
            # its learned Q-values and less on random exploration.
            #
            # Formula: ε_new = max(ε_min, ε_old * decay_rate)
            #
            # The max() ensures we never go below MIN_EPSILON, so the agent
            # always explores a little bit!
            #
            # DECAY SCHEDULE:
            #   Episode 1:   ε = 1.0 * 0.99^0 = 1.00    (100% random)
            #   Episode 50:  ε = 1.0 * 0.99^49 = 0.60   (60% random)
            #   Episode 100: ε = 1.0 * 0.99^99 = 0.37   (37% random)
            #   Episode 200: ε = 1.0 * 0.99^199 = 0.13  (13% random)
            #
            epsilon = max(MIN_EPSILON, epsilon * EPSILON_DECAY)

            # ══════════════════════════════════════════════════════════════
            # LOGGING — Print progress updates
            # ══════════════════════════════════════════════════════════════
            
            # Print every 10 episodes to avoid too much output
            if (episode + 1) % 10 == 0:
                print(
                    f"Episode {episode + 1}/{EPISODES} | "
                    f"Total Reward: {total_reward:.1f} | "   # Sum of all rewards this episode
                    f"Final Distance: {current_distance} | "  # 0 = won, >0 = still away
                    f"Steps: {steps} | "                      # How many actions taken
                    f"Epsilon: {epsilon:.3f}"                 # Current exploration rate
                )

    print("\n✅ Training complete!")
    print(f"   Q-table has {len(q_table)} entries")
    print(f"   Final epsilon: {epsilon:.4f}")
    print("\n💡 Q-table entry examples:")
    for (state, action), q_val in list(q_table.items())[:5]:
        print(f"   Q(distance={state}, action={action:+d}) = {q_val:.2f}")
if __name__ == "__main__":
    train_agent()
