# Copyright (c) Meta Platforms, Inc. and affiliates.
# All rights reserved.
#
# This source code is licensed under the BSD-style license found in the
# LICENSE file in the root directory of this source tree.

"""
╔════════════════════════════════════════════════════════════════════════════╗
║                      DATA MODELS FOR AGENT ENVIRONMENT                     ║
║                                                                            ║
║  These Pydantic models define the DATA CONTRACTS between client & server. ║
║  They enforce strict typing and validation.                               ║
╚════════════════════════════════════════════════════════════════════════════╝

WHY PYDANTIC MODELS?
═══════════════════════════════════════════════════════════════════════════

When client and server communicate:

  Client (Agent)          Network          Server (Environment)
      │                     │                       │
      ├─ Creates          JSON              ┌─────┘
      │  AgentAction  ──────────────→       │
      │  step=+1             │  step=1      ├─ Receives JSON
      │                      ▼              │  Parses as AgentAction
      │                   Serialized        │
      │                                     ├─ Validates
      │                                     │  type: integer ✓
      │≤──────────────────────────────────┤  range: -1 to +1 ✓
      │ Receives JSON      JSON            
      │ AgentObservation       ▲           
      │ {position: 4, distance: 3, ...}   ├─ Deserializes
      │                      │             │  Sends response
      └─ Parses & validates  │             ↓

Pydantic benefits:
  ✓ Type safety: Catch errors at deserialization, not later
  ✓ Auto documentation: Model shows exactly what fields exist
  ✓ Validation: Ensure data is valid before processing
  ✓ Serialization: Automatic JSON ↔ Python conversion


MODEL INHERITANCE DIAGRAM
═══════════════════════════════════════════════════════════════════════════

                        Pydantic BaseModel
                            │
          ┌─────────────────┼─────────────────┐
          │                 │                 │
      Action         Observation          State
      (OpenEnv)       (OpenEnv)          (OpenEnv)
          │                 │                 │
          ▼                 ▼                 ▼
     AgentAction      AgentObservation    AgentState
     (Our custom)     (Our custom)      (Our custom)
     
     ├─ step: int     ├─ Agent_current_position: int
                      ├─ Agent_distance: int
                      ├─ reward: float
                      └─ done: bool
                      
COMMUNICATION FLOW
═══════════════════════════════════════════════════════════════════════════

1. AGENT SENDS ACTION:

   Python (Agent)           JSON (Network)         Python (Server)
   ┌──────────────────┐    ┌──────────────────┐   ┌──────────────────┐
   │ AgentAction      │    │                  │   │ AgentAction      │
   │ (step=+1)        │ ──→│ {"step": 1}      │ ──→│ (step=+1) parsed │
   │ Serialization    │    │                  │   │ Validation ✓     │
   └──────────────────┘    └──────────────────┘   └──────────────────┘

2. SERVER RETURNS OBSERVATION:

   Python (Server)          JSON (Network)        Python (Agent)
   ┌──────────────────┐    ┌──────────────────┐   ┌──────────────────┐
   │ AgentObservation │ ──→│ {               │ ──→│ AgentObservation │
   │ (position=4,     │    │   "position": 4,│    │ (position=4,     │
   │  distance=3,     │    │   "distance": 3,│    │  distance=3,     │
   │  reward=7.0,     │    │   "reward": 7.0,│    │  reward=7.0,     │
   │  done=False)     │    │   "done": false │    │  done=False)     │
   │ Serialization    │    │ }              │    │ Parsed & safe    │
   └──────────────────┘    └──────────────────┘   └──────────────────┘

"""

from openenv.core.env_server.types import Action, Observation, State
from pydantic import Field
from typing import List, Optional, Dict

# ╔════════════════════════════════════════════════════════════════════════════╗
# ║                          AGENT ACTION MODEL                                ║
# ║                                                                            ║
# ║  What the agent SENDS to the server when it wants to take an action.      ║
# ╚════════════════════════════════════════════════════════════════════════════╝

class AgentAction(Action):
    """
    Action input for the Agent Environment.
    
    This model defines what information the AGENT sends to the ENVIRONMENT
    when it wants to perform an action.
    
    Since this inherits from OpenEnv's `Action` base class, the framework
    automatically knows this is the input type for the step() method.
    
    WHAT HAPPENS:
    ├─ Agent creates: AgentAction(step=+1)
    ├─ Serialized to: {"step": 1}
    ├─ Sent via HTTP: POST /step
    ├─ Server receives: {"step": 1}
    ├─ Deserialized to: AgentAction(step=1)
    └─ Passed to: environment.step(action)
    
    FIELDS:
    ├─ step: Integer action value
    │   ├─ Range: -1, 0, +1
    │   ├─ -1: Move LEFT (decrease position)
    │   ├─  0: STAY (no change)
    │   └─ +1: Move RIGHT (increase position)
    """
    
    # Field definition with validation:
    # - "..." (Ellipsis) means: REQUIRED (no default value)
    # - description: Human-readable explanation for documentation
    step: int = Field(..., description="Action step to take: -1 (left), 0 (stay), or +1 (right)")


# ╔════════════════════════════════════════════════════════════════════════════╗
# ║                      AGENT OBSERVATION MODEL                               ║
# ║                                                                            ║
# ║  What the server RETURNS to the agent after taking an action.            ║
# ╚════════════════════════════════════════════════════════════════════════════╝

class AgentObservation(Observation):
    """
    Observation output from the Agent Environment.
    
    This model defines what information the ENVIRONMENT returns to the AGENT
    after processing an action.
    
    The agent uses this information to:
    1. See the new state of the world
    2. Understand the reward (was the action good or bad?)
    3. Check if the episode is finished
    
    Inheriting from OpenEnv's `Observation` AUTOMATICALLY INCLUDES:
    ├─ reward: float (How good was the last action?)
    └─ done: bool (Is the episode over?)
    
    WHAT HAPPENS:
    ├─ Server creates: AgentObservation(position=4, distance=3, reward=7.0, done=False)
    ├─ Serialized to: {"position": 4, "distance": 3, "reward": 7.0, "done": false}
    ├─ Sent via HTTP: Response to /step request
    ├─ Client receives: JSON response
    ├─ Deserialized to: AgentObservation(position=4, ...)
    └─ Agent reads: observation.Agent_distance (now 3)
    
    FIELDS:
    
    ├─ Agent_current_position: int
    │   ├─ The agent's current position in the environment
    │   ├─ Example: 5 (agent is at position 5)
    │   ├─ Used by: Agent to track where it is
    │   └─ Updated by: step() action
    │
    ├─ Agent_distance: int
    │   ├─ Distance from current position to target
    │   ├─ Formula: abs(target - position)
    │   ├─ Example: 3 (target is 3 units away)
    │   ├─ Used by: Agent for Q-learning (state representation)
    │   ├─ Special: 0 means TARGET REACHED! 🎯
    │   └─ Updated by: step() calculation
    │
    ├─ reward: float (inherited from Observation)
    │   ├─ How good was the last action?
    │   ├─ Formula: (10 - distance) OR (60 if reached target)
    │   ├─ Example: 7.0 (moving 1 step closer earned 7.0 reward)
    │   ├─ Used by: Agent's Q-learning algorithm
    │   ├─ Higher = better action
    │   └─ Signal: Teaches agent what actions are good/bad
    │
    └─ done: bool (inherited from Observation)
        ├─ Is the episode finished?
        ├─ True when: Agent reaches target OR step_count > 50
        ├─ False when: Still trying to reach target
        ├─ Used by: Agent to know when to reset
        └─ Signal: Episode complete, time for next game
    
    EXAMPLE 1: Moving closer to target
    ────────────────────────────────────
    Input action: step=+1 (move right)
    Before: position=3, target=7, distance=4
    After:  position=4, target=7, distance=3
    
    AgentObservation(
        Agent_current_position=4,    # Moved from 3 to 4
        Agent_distance=3,             # 4 units away from target
        reward=7.0,                   # 10 - 3 = 7.0 (good move!)
        done=False                     # Not at target yet
    )
    
    EXAMPLE 2: Reaching the target! 🎯
    ────────────────────────────────
    Input action: step=+1
    Before: position=6, target=7, distance=1
    After:  position=7, target=7, distance=0
    
    AgentObservation(
        Agent_current_position=7,     # Reached the target!
        Agent_distance=0,              # At the target
        reward=60.0,                   # 10 - 0 + 50 = 60 (BIG BONUS!)
        done=True                      # Episode complete, SUCCESS! ✓
    )
    
    EXAMPLE 3: Moving away from target (bad move)
    ──────────────────────────────────────────
    Input action: step=-1 (move left)
    Before: position=6, target=7, distance=1
    After:  position=5, target=7, distance=2
    
    AgentObservation(
        Agent_current_position=5,     # Moved away
        Agent_distance=2,              # Now 2 units away (farther!)
        reward=-8.0,                   # 10 - 2 = 8.0 (less reward than before)
        done=False                     # Not done yet
    )
    → Agent learns: Moving away gets worse rewards!
    """
    
    # Custom fields specific to our environment:
    # (The reward and done fields come from the parent Observation class)
    
    Agent_current_position: int = Field(
        default=0,
        description="The current position of the agent (will be updated by step())"
    )
    
    Agent_distance: int = Field(
        default=0,
        description="Distance from agent to target (this is our STATE representation)"
    )
    
    # Redefining 'done' is optional but harmless - adds clarity
    done: bool = Field(
        default=False,
        description="Is the episode finished? (agent reached target or max steps)"
    )


# ╔════════════════════════════════════════════════════════════════════════════╗
# ║                      AGENT STATE MODEL                                     ║
# ║                                                                            ║
# ║  Internal state of the environment (server-side only).                    ║
# ╚════════════════════════════════════════════════════════════════════════════╝

class AgentState(State):
    """
    Internal state for the Agent Environment.
    
    While AgentObservation is what we SHOW the agent, AgentState is the FULL
    internal state of the environment (kept on the server).
    
    The agent doesn't need to know everything about the internal state — just
    the observation. But the server needs to track:
    
    Inherits from OpenEnv's `State`:
    ├─ episode_id: Unique identifier for this session
    └─ step_count: Number of steps taken so far
    
    We add custom fields:
    ├─ Agent_target: What position does the agent need to reach?
    └─ Agent_current_position: Where is the agent right now?
    
    WHY SEPARATE STATE AND OBSERVATION?
    ────────────────────────────────────────────────────────────────────
    
    AgentState (full internal state):
    ├─ Agent_target = 7            ← Server knows the target
    ├─ Agent_current_position = 5  ← Server knows exact position
    ├─ episode_id = "abc123"
    └─ step_count = 3
    
    AgentObservation (what agent sees):
    ├─ Agent_distance = 2           ← Agent only sees distance (simplified!)
    ├─ Agent_current_position = 5   ← We show position too (helps agent debug)
    ├─ reward = 8.0
    └─ done = False
    
    WHY? PARTIAL OBSERVABILITY is more realistic and challenging:
    - Real-world agents often don't see the full state
    - By hiding the target, agent must learn to infer it from rewards
    - Makes the learning problem more interesting
    
    FOR NOW: We also send position, so the agent can reconstruct the target
    if needed. A more advanced version could hide the target entirely!
    """
    
    Agent_target: int = Field(
        default=0,
        description="SERVER-SIDE ONLY: The target position (hidden from agent)"
    )
    
    Agent_current_position: int = Field(
        default=0,
        description="SERVER-SIDE ONLY: The exact current position"
    )


# ════════════════════════════════════════════════════════════════════════════
# BACKWARD COMPATIBILITY ALIASES
# ════════════════════════════════════════════════════════════════════════════
#
# For code that uses old names "Kernel" instead of "Agent":
# (These let old code still work without breaking)
#
KernelAction = AgentAction        # Old name → New name
KernelObservation = AgentObservation  # Old name → New name