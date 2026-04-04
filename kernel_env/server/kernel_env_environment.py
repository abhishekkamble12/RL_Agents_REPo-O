# Copyright (c) Meta Platforms, Inc. and affiliates.
# All rights reserved.
#
# This source code is licensed under the BSD-style license found in the
# LICENSE file in the root directory of this source tree.

"""
╔════════════════════════════════════════════════════════════════════════════╗
║                    KERNEL ENVIRONMENT IMPLEMENTATION                       ║
║                                                                            ║
║  This is the game world where the Reinforcement Learning agent learns!    ║
║  It manages all game state and provides feedback to the agent.            ║
╚════════════════════════════════════════════════════════════════════════════╝

WHAT DOES THIS FILE DO?
═══════════════════════════════════════════════════════════════════════════

This implements the "Environment" — the game board that:

  1. HOLDS STATE
     ├─ Agent_target: Target position the agent wants to reach (1-10)
     ├─ Agent_current_position: Where the agent currently is (1-10)
     └─ step_count: How many actions have been taken (prevents infinite loops)

  2. EXECUTES ACTIONS
     ├─ Read action from agent (e.g., +1)
     ├─ Update agent position (position += action)
     └─ Calculate rewards based on new state

  3. PROVIDES FEEDBACK
     ├─ Observation: New position and distance
     ├─ Reward: How well the agent did (+/-)
     └─ Done flag: Is the episode finished?

ARCHITECTURAL ROLE
═══════════════════════════════════════════════════════════════════════════

         Agent (client/agent.py)
              │
              │ HTTP Request
              ▼
      FastAPI Server (server/app.py)
              │
              │ Instantiates
              ▼
   AgentEnvironment (THIS FILE)
              │
              │ Manages
              ▼
         Game State
     ┌────────────────────┐
     │ Target = 7         │
     │ Position = 2       │
     │ StepCount = 0      │
     └────────────────────┘

EXAMPLE GAME SESSION
═══════════════════════════════════════════════════════════════════════════

1. RESET:
   ├─ target = random(1-10) = 7
   ├─ position = random(1-10) = 2
   └─ observation = Observation(position=2, distance=5, reward=0, done=False)

2. STEP +1:
   ├─ position += 1 = 3
   ├─ distance = |7-3| = 4
   ├─ reward = 10-4 = 6
   └─ observation = Observation(position=3, distance=4, reward=6, done=False)

3. STEP +1:
   ├─ position += 1 = 4
   ├─ distance = |7-4| = 3
   ├─ reward = 10-3 = 7
   └─ observation = Observation(position=4, distance=3, reward=7, done=False)

4. STEP +1:
   ├─ position += 1 = 5
   ├─ distance = |7-5| = 2
   ├─ reward = 10-2 = 8
   └─ observation = Observation(position=5, distance=2, reward=8, done=False)

5. STEP +1:
   ├─ position += 1 = 6
   ├─ distance = |7-6| = 1
   ├─ reward = 10-1 = 9
   └─ observation = Observation(position=6, distance=1, reward=9, done=False)

6. STEP +1:
   ├─ position += 1 = 7  ← REACHED TARGET!
   ├─ distance = |7-7| = 0
   ├─ reward = 10-0 + 50 = 60  ← BIG BONUS!
   └─ observation = Observation(position=7, distance=0, reward=60, done=True)

   Agent succeeded! Total reward = 6+7+8+9+9+60 = 99

"""

from uuid import uuid4
from openenv.core.env_server.interfaces import Environment
from openenv.core.env_server.types import State

try:
    from ..models import AgentObservation, AgentAction
except ImportError:
    from models import AgentAction, AgentObservation

import random


class AgentEnvironment(Environment):
    """
    ╔════════════════════════════════════════════════════════════════════════╗
    ║                    AGENT ENVIRONMENT CLASS                             ║
    ║                                                                        ║
    ║  This class manages a single game session where an agent tries to      ║
    ║  reach a target number by sending actions and receiving rewards.      ║
    ╚════════════════════════════════════════════════════════════════════════╝

    The environment is stateful — each instance represents one game session
    with its own target and current position. The FastAPI server creates a
    new instance for each client connection.

    Key Methods:
    ├─ reset(): Start a new episode (pick new target/start)
    └─ step(action): Execute one action, return new state
    """

    def __init__(self):
        '''
        ╔════════════════════════════════════════════════════════════════════╗
        ║                  INITIALIZATION / CONSTRUCTOR                      ║
        ║                                                                    ║
        ║  Runs once when the environment is first created (per client).    ║
        ║  Sets up the initial state before the game begins.               ║
        ╚════════════════════════════════════════════════════════════════════╝

        This initializes OpenEnv tracking variables and game state.
        '''
        
        # ────────────────────────────────────────────────────────────────
        # 1. OPENENV STATE TRACKING
        # ────────────────────────────────────────────────────────────────
        #
        # OpenEnv uses these standard fields for monitoring:
        #
        # _state.episode_id: Unique identifier for this session
        #   ├─ Changes on each reset()
        #   └─ Used for logging and tracking
        #
        # _state.step_count: How many actions have been taken
        #   ├─ Increments on each step()
        #   └─ Used to prevent infinite loops (cap at 50)
        #
        self._state = State(episode_id=str(uuid4()), step_count=0)
        self._reset_count = 0  # Just for statistics
        
        # ────────────────────────────────────────────────────────────────
        # 2. GAME STATE
        # ────────────────────────────────────────────────────────────────
        #
        # Agent_target: What position does the agent need to reach?
        #   ├─ Range: 1-10
        #   ├─ Created randomly on init and reset()
        #   └─ Never changes during a game (until reset)
        #
        self.Agent_target = 10
        
        # Agent_current_position: Where is the agent right now?
        #   ├─ Range: 1-10 initially (but can move outside this range!)
        #   ├─ Updated by step() action
        #   └─ Compared to target to calculate distance
        #
        self.Agent_current_position = random.randint(1, 10)

    def reset(self) -> AgentObservation:
        '''
        ╔════════════════════════════════════════════════════════════════════╗
        ║                     RESET / START NEW EPISODE                      ║
        ║                                                                    ║
        ║  Called at the beginning of each new game.                        ║
        ║  Clears all state and sets up a fresh challenge.                 ║
        ╚════════════════════════════════════════════════════════════════════╝

        The agent calls this when it wants to start a new game:
          client.reset() → HTTP POST /reset → server.reset() → THIS METHOD

        Returns:
            AgentObservation: A snapshot of the initial state for the agent
                ├─ position: Starting position
                ├─ distance: Distance from target
                ├─ reward: 0 (no action taken yet)
                └─ done: False (game just started)
        '''
        
        # ────────────────────────────────────────────────────────────────
        # 1. RESET OPENENV TRACKING
        # ────────────────────────────────────────────────────────────────
        
        # Generate a new episode_id (unique identifier for THIS episode)
        # Changes every time we reset, so the server can track episodes
        self._state = State(episode_id=str(uuid4()), step_count=0)
        self._reset_count += 1
        
        # ────────────────────────────────────────────────────────────────
        # 2. GENERATE NEW CHALLENGE
        # ────────────────────────────────────────────────────────────────
        
        # Pick a target number (1-10)
        # The agent's goal: reach this number!
        # Example: Agent must reach 7
        self.Agent_target = random.randint(1, 10)
        
        # Pick a starting position (1-10)
        # This could be the same as target (agent already won!) or far away
        # Example: Agent starts at 2 (must move 5 steps to reach 7)
        self.Agent_current_position = random.randint(1, 10)

        # ────────────────────────────────────────────────────────────────
        # 3. CALCULATE INITIAL OBSERVATION
        # ────────────────────────────────────────────────────────────────
        
        # How far is the agent from the target?
        # Example: |7 - 2| = 5
        distance = abs(self.Agent_target - self.Agent_current_position)

        # ────────────────────────────────────────────────────────────────
        # 4. RETURN INITIAL STATE
        # ────────────────────────────────────────────────────────────────
        
        # Send back the initial observation so the agent can see:
        # "You start at position X, the target is distance D away"
        return AgentObservation(
            Agent_current_position=self.Agent_current_position,
            Agent_distance=distance,
            done=False,            # Game just started, not done yet
            reward=0.0,            # No action taken yet, so no reward
        )
    
    def step(self, action: AgentAction) -> AgentObservation:
        '''
        ╔════════════════════════════════════════════════════════════════════╗
        ║                  STEP / EXECUTE ONE ACTION                         ║
        ║                                                                    ║
        ║  Called every time the agent takes an action during a game.       ║
        ║  Updates the world state and calculates reward feedback.          ║
        ╚════════════════════════════════════════════════════════════════════╝

        The agent sends an action and we process it:
          client.step(action) → HTTP POST /step → THIS METHOD

        Flow:
          1. Read the action (e.g., +1 = move right)
          2. Update position (position += action)
          3. Calculate distance to target
          4. Calculate reward (closer = higher reward)
          5. Check if agent reached target (done?)
          6. Return the new observation

        Args:
            action (AgentAction): The action chosen by the agent
                ├─ action.step = -1 (move left/decrease position)
                ├─ action.step = 0 (stay, no change)
                └─ action.step = +1 (move right/increase position)
            
        Returns:
            AgentObservation: The new state after processing the action
                ├─ position: New position after move
                ├─ distance: New distance from target
                ├─ reward: How good was this action? (feedback for learning)
                └─ done: Did we reach the target?

        EXAMPLE:
            Input:  action.step = +1
            State before: position=3, target=7
            State after:  position=4, target=7, distance=3
            Reward: 10 - 3 = 7
            Done: False (not at 7 yet)
            Result: AgentObservation(position=4, distance=3, reward=7, done=False)
        '''
        
        # ────────────────────────────────────────────────────────────────
        # 1. TRACK STEP COUNT
        # ────────────────────────────────────────────────────────────────
        
        # Increment the step counter for this episode
        # Used for:
        #   - Monitoring how long episodes take
        #   - Preventing infinite loops (stop if > 50 steps)
        self._state.step_count += 1

        # ────────────────────────────────────────────────────────────────
        # 2. PROCESS ACTION
        # ────────────────────────────────────────────────────────────────
        
        # Read the action value from the AgentAction object
        # It should be -1, 0, or +1
        step_taken = action.step
        
        # ────────────────────────────────────────────────────────────────
        # 3. UPDATE WORLD STATE
        # ────────────────────────────────────────────────────────────────
        
        # Move the agent: position += step_taken
        # Example:
        #   Before: position = 3
        #   Action: +1
        #   After:  position = 4
        #
        # Note: Position is NOT bounded! It can go negative or above 10.
        # This is intentional — we want the agent to learn the bounds.
        #
        self.Agent_current_position += step_taken
        
        # ────────────────────────────────────────────────────────────────
        # 4. CALCULATE METRICS
        # ────────────────────────────────────────────────────────────────
        
        # How far is the agent from the target now?
        # distance = |position - target|
        # Example:
        #   position = 4, target = 7 → distance = 3
        #   position = 7, target = 7 → distance = 0 (SUCCESS!)
        #
        distance = abs(self.Agent_target - self.Agent_current_position)
        
        # ────────────────────────────────────────────────────────────────
        # 5. CALCULATE REWARD (Core Learning Signal)
        # ────────────────────────────────────────────────────────────────
        
        # REWARD DESIGN is crucial for RL agent to learn efficiently!
        # We want to reward the agent for:
        #   ✓ Getting closer to the target
        #   ✗ Moving away from the target
        #
        # REWARD FORMULA: The closer, the better
        #   reward = 10 - distance
        #
        # EXAMPLES:
        #   distance=0 → reward=10 (very close!)
        #   distance=5 → reward=5 (medium)
        #   distance=10 → reward=0 (very far)
        #
        # The agent will learn: "Actions that reduce distance are good!"
        #
        reward = 10.0 - distance
        
        # ────────────────────────────────────────────────────────────────
        # 6. CHECK TERMINATION CONDITIONS
        # ────────────────────────────────────────────────────────────────
        
        # Is the episode done? Two ways:
        done = False
        
        # CONDITION 1: Agent reached the target!
        if self.Agent_current_position == self.Agent_target:
            done = True
            # BIG BONUS REWARD for winning!
            # This tells the agent: "Great job! Reaching the target is the goal!"
            reward += 50.0
        
        # CONDITION 2: Episode took too long (prevent infinite loops)
        # If step_count exceeds 50, we force the episode to end
        # This prevents the agent from getting stuck trying the same bad action
        if self._state.step_count > 50:
            done = True
            # Note: We don't add penalty, just end elegantly
            # The agent learns from low rewards that it wasn't efficient
        
        # ────────────────────────────────────────────────────────────────
        # 7. RETURN OBSERVATION
        # ────────────────────────────────────────────────────────────────
        
        # Return the complete observation so the agent sees:
        # "You moved to position X, you're now distance D from target,
        #  I'm giving you reward R, and the episode is done={done}"
        #
        # The agent will use this to:
        #   1. Update its Q-table (learning step)
        #   2. Decide next action (based on new distance)
        #   3. Check if it won or lost
        #
        return AgentObservation(
            Agent_current_position=self.Agent_current_position,
            Agent_distance=distance,
            done=done,
            reward=reward,
        )
    
    @property
    def state(self) -> State:
        """
        Get the current environment state.
        
        This is a "read-only" property that returns the current episode metadata.
        Used by the OpenEnv server for monitoring.

        Returns:
            Current State with episode_id and step_count
            ├─ episode_id: Unique ID for this game session
            └─ step_count: How many actions have been taken so far
        """
        return self._state
