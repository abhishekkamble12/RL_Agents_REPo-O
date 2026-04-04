# Copyright (c) Meta Platforms, Inc. and affiliates.
# All rights reserved.
#
# This source code is licensed under the BSD-style license found in the
# LICENSE file in the root directory of this source tree.

"""
╔════════════════════════════════════════════════════════════════════════════╗
║                         AGENT ENVIRONMENT CLIENT                           ║
║                                                                            ║
║  This module provides the CLIENT-SIDE connector for the agent.            ║
║  It lets your training code talk to the environment server over HTTP.     ║
╚════════════════════════════════════════════════════════════════════════════╝

WHAT IS A CLIENT?
═══════════════════════════════════════════════════════════════════════════

A client is a "remote control" or "connection" to a distant service.

In our architecture:

                    Agent Code (train_q_learning.py)
                            │
                            │ Uses
                            ▼
                    KernelEnv Client ← THIS FILE
                            │
                    ┌───────┴───────┐
                    │               │
                Sends HTTP       Receives JSON
                Requests     Responses from Server
                    │               │
                    └───────┬───────┘
                            ▼
                    FastAPI Server (app.py)
                            │
                            │ Manages
                            ▼
                    AgentEnvironment (kernel_env_environment.py)

COMMUNICATION FLOW
═══════════════════════════════════════════════════════════════════════════

Agent Code                    HTTP Requests                FastAPI Server
(Client)                       (Network)                     (Server)

client.reset()  ────────────────────────────────→  POST /reset
                                                    │
                                                    ├─ Create AgentEnvironment()
                                                    ├─ Call env.reset()
                                                    └─ Serialize AgentObservation
                
observation     ←────────────────────────────────  JSON response
                                                    {position: 3, distance: 5, ...}

client.step()   ────────────────────────────────→  POST /step with body
action=+1                                           {action: {"step": 1}}
                                                    │
                                                    ├─ Deserialize action
                                                    ├─ Call env.step(action)
                                                    ├─ Calculate new state
                                                    └─ Serialize AgentObservation

observation     ←────────────────────────────────  JSON response
                                                    {position: 4, distance: 4, reward: 8.0}


PERSISTENCE
═══════════════════════════════════════════════════════════════════════════

The KernelEnv client maintains a PERSISTENT WebSocket connection to the server.

Why WebSocket? Two reasons:
1. Lower latency: Persistent connection (vs creating new HTTP connection each time)
2. Session tracking: Server can maintain state across multiple requests

Example:
  with KernelEnv(...) as client:
      client.reset()      ← Uses same WebSocket connection
      client.step(...)    ← Uses same WebSocket connection
      client.step(...)    ← Uses same WebSocket connection
      # WebSocket closes here when exiting 'with' block

This is more efficient than HTTP because:
- HTTP: Establish → Send → Receive → Close... repeat for each action
- WebSocket: Establish once, reuse for many actions

"""

from typing import Dict

from openenv.core import EnvClient
from openenv.core.client_types import StepResult
from openenv.core.env_server.types import State

# Import the Agent-specific data models (Action = input, Observation = output)
from .models import AgentAction, AgentObservation


class KernelEnv(
    EnvClient[AgentAction, AgentObservation, State]
):
    """
    ╔════════════════════════════════════════════════════════════════════════╗
    ║                   CLIENT FOR THE AGENT ENVIRONMENT                     ║
    ║                                                                        ║
    ║  The "remote control" that lets your training code interact with the ║
    ║  environment server. Handles all networking and serialization.       ║
    ╚════════════════════════════════════════════════════════════════════════╝

    This client maintains a persistent WebSocket connection to the environment
    server, enabling efficient multi-step interactions with lower latency.
    
    Each client instance creates its own dedicated environment session on the
    server, so multiple clients can run different games simultaneously.

    GENERIC TYPES
    ═════════════════════════════════════════════════════════════────════════
    
    The generic type parameters tell OpenEnv what data model this client uses:

    KernelEnv[
        AgentAction,        ← What we SEND (the agent's chosen action)
        AgentObservation,   ← What we RECEIVE (state, reward, done)
        State               ← Internal state tracking (episode_id, step_count)
    ]

    BASIC USAGE
    ═════════════════════════════════════════════════════════════════════════

    >>> # Connect to a running server
    >>> with KernelEnv(base_url="http://localhost:8000") as client:
    ...     # Reset the environment and get initial observation
    ...     result = client.reset()
    ...     print(result.observation.Agent_current_position)  # e.g., 3
    ...     print(result.observation.Agent_distance)  # e.g., 5
    ...
    ...     # Take an action and get feedback
    ...     result = client.step(AgentAction(step=1))  # Move right (+1)
    ...     print(result.observation.Agent_current_position)  # e.g., 4
    ...     print(result.observation.Agent_distance)  # e.g., 4
    ...     print(result.reward)  # e.g., 6.0 (reward for getting closer)

    DOCKER USAGE
    ═════════════════════════════════════════════════════════════════════════

    >>> # Automatically start a Docker container and connect to it
    >>> client = KernelEnv.from_docker_image("kernel_env-env:latest")
    >>> try:
    ...     result = client.reset()
    ...     result = client.step(AgentAction(step=-1))  # Move left (-1)
    ... finally:
    ...     client.close()

    ATTRIBUTES (from parent OpenEnv classes)
    ═════════════════════════════════════════════════════════════════════════

    The client inherits from OpenEnv's EnvClient which provides:

    - base_url: URL of the environment server (e.g., "http://localhost:8000")
    - reset(): Reset the environment, get initial observation
    - step(action): Take action, get (observation, reward, done)
    - close(): Close the WebSocket connection

    IMPORTANT IMPLEMENTATION METHODS
    ═════════════════════════════════════════════════════════════════════════

    This class must implement two methods to tell OpenEnv how to serialize/
    deserialize our custom data types:

    - _step_payload(): Convert AgentAction object → JSON dictionary
    - _parse_result(): Convert JSON response → StepResult[AgentObservation]
    - _parse_state(): Convert JSON state response → State object

    These are called automatically by the parent class.
    """

    def _step_payload(self, action: AgentAction) -> Dict:
        """
        ╔════════════════════════════════════════════════════════════════════╗
        ║        SERIALIZE: Convert AgentAction → JSON Dictionary            ║
        ║                                                                    ║
        ║  This is called by EnvClient.step() to convert our action object ║
        ║  into JSON that can be sent over the network.                   ║
        ╚════════════════════════════════════════════════════════════════════╝

        FLOW:
        ┌─────────────────────────────────────────────┐
        │ Agent creates: AgentAction(step=1)          │
        │                                              │
        │ EnvClient calls: _step_payload(action)      │
        │                        │ (THIS METHOD)      │
        │ Returns: {"step": 1}   ▼                    │
        │                                              │
        │ OpenEnv serializes to JSON: {"step": 1}    │
        │                                              │
        │ Sends over HTTP: POST /step                 │
        │                          {"step": 1}        │
        └─────────────────────────────────────────────┘

        Args:
            action (AgentAction): The action object from the training script
                ├─ action.step: Integer (-1, 0, or +1)
                └─ Example: AgentAction(step=1)

        Returns:
            Dict: JSON-serializable dictionary
                └─ Example: {"step": 1}

        WHY THIS CONVERSION?
        ───────────────────────────────────────────────────────────
        
        Python objects can't be sent over HTTP directly. We need to convert
        them to JSON (plain dictionaries). This method does that conversion.

        Example:
            Python object: AgentAction(step=1)
                    ↓ (THIS METHOD)
            JSON dict: {"step": 1}
                    ↓ (JSON encoding)
            JSON text: '{"step": 1}'
                    ↓ (HTTP transmission)
            Server receives and reverses the process
        """
        return {
            "step": action.step,  # Extract the step value (-1, 0, or +1)
        }

    def _parse_result(self, payload: Dict) -> StepResult[AgentObservation]:
        """
        ╔════════════════════════════════════════════════════════════════════╗
        ║      DESERIALIZE: Convert JSON → StepResult[AgentObservation]      ║
        ║                                                                    ║
        ║  This is called by EnvClient after the server responds to our    ║
        ║  step() request. It converts raw JSON into typed Python objects. ║
        ╚════════════════════════════════════════════════════════════════════╝

        FLOW:
        ┌─────────────────────────────────────────────┐
        │ Server responds with JSON:                  │
        │ {                                            │
        │     "observation": {                        │
        │         "Agent_current_position": 4,       │
        │         "Agent_distance": 4                │
        │     },                                       │
        │     "reward": 8.0,                         │
        │     "done": false                          │
        │ }                                            │
        │                        ▼                    │
        │ OpenEnv calls: _parse_result(payload)      │
        │      (THIS METHOD) ←─────────────────      │
        │                        │                    │
        │ Returns typed object:                       │
        │ StepResult(                                │
        │     observation=AgentObservation(...),     │
        │     reward=8.0,                            │
        │     done=False                             │
        │ )                                            │
        │                        │                    │
        │ Training script: result.reward ← 8.0      │
        └─────────────────────────────────────────────┘

        Args:
            payload (Dict): Raw JSON response as a Python dictionary
                └─ Example: {
                     "observation": {
                         "Agent_current_position": 4,
                         "Agent_distance": 3,
                     },
                     "reward": 7.0,
                     "done": false
                   }

        Returns:
            StepResult[AgentObservation]: Strongly-typed result object
                ├─ observation: AgentObservation (parsed from JSON)
                ├─ reward: float (immediate reward)
                └─ done: bool (episode finished?)

        WHY THIS PARSING?
        ───────────────────────────────────────────────────────────
        
        The server sends raw JSON. We need to:
        1. Extract nested fields (observation from payload["observation"])
        2. Convert to typed Python objects (AgentObservation)
        3. Wrap in StepResult for the training code to use
        
        This gives our training code type safety and IDE autocomplete!
        """
        
        # 1. EXTRACT the nested observation data from the response
        #
        #    Server sends:
        #    {
        #        "observation": {              ← nested object
        #            "Agent_current_position": 4,
        #            "Agent_distance": 3
        #        },
        #        "reward": 7.0,
        #        "done": false
        #    }
        #
        #    We extract: {"Agent_current_position": 4, "Agent_distance": 3}
        #
        obs_data = payload.get("observation", {})

        # 2. BUILD a typed AgentObservation from the raw dictionary
        #
        #    Before: obs_data = {"Agent_current_position": 4, "Agent_distance": 3}
        #    After:  observation = AgentObservation(Agent_current_position=4, ...)
        #
        #    Pydantic handles:
        #    ├─ Type conversion (string "4" → int 4 if needed)
        #    ├─ Validation (ensure Agent_distance is not negative)
        #    └─ Default values (if a field is missing, use default)
        #
        observation = AgentObservation(
            Agent_current_position=obs_data.get("Agent_current_position", 0),
            Agent_distance=obs_data.get("Agent_distance", 0),
            done=payload.get("done", False),
            reward=payload.get("reward", 0.0),
        )

        # 3. WRAP in StepResult which is what EnvClient expects as return type
        #
        #    OpenEnv's training framework expects a StepResult object that has:
        #    ├─ observation: What the agent sees
        #    ├─ reward: The reward it got
        #    └─ done: Is the episode finished?
        #
        #    This gives our training code a consistent interface to work with.
        #
        return StepResult(
            observation=observation,
            reward=payload.get("reward", 0.0),
            done=payload.get("done", False),
        )

    def _parse_state(self, payload: Dict) -> State:
        """
        ╔════════════════════════════════════════════════════════════════════╗
        ║           DESERIALIZE: Convert JSON → State object                 ║
        ║                                                                    ║
        ║  Parses the environment's internal state metadata.                ║
        ║  Called less frequently than _parse_result().                     ║
        ╚════════════════════════════════════════════════════════════════════╝

        State tracks METADATA about the episode (session), not the actual
        game state. Example fields:

        - episode_id: Unique identifier for this game session
          └─ Changes if you call reset()
          └─ Used for tracking/logging
        - step_count: How many actions have been taken
          └─ Increments with each step()
          └─ Used to detect infinite loops

        This is separate from AgentObservation which is what the agent sees.

        WHAT YOU MIGHT USE THIS FOR:
        ───────────────────────────────────────────────────────────
        
        Advanced usage:
        >>> result = client.step(action)
        >>> print(result.observation.Agent_distance)  # What agent sees
        >>> state = client.get_state()               # Episode metadata
        >>> print(state.episode_id)                  # Unique game identifier
        >>> print(state.step_count)                  # How many actions so far

        Args:
            payload (Dict): JSON response containing state metadata
                └─ Example: {"episode_id": "abc123", "step_count": 5}

        Returns:
            State: OpenEnv State object with episode tracking info
                ├─ episode_id: Session identifier
                └─ step_count: Number of steps taken
        """
        return State(
            episode_id=payload.get("episode_id"),
            step_count=payload.get("step_count", 0),
        )
