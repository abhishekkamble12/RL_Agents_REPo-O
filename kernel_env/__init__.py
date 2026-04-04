# Copyright (c) Meta Platforms, Inc. and affiliates.
# All rights reserved.
#
# This source code is licensed under the BSD-style license found in the
# LICENSE file in the root directory of this source tree.

"""Agent Environment Package.

This package provides both the client (KernelEnv) for connecting to the 
environment server and the data models (AgentAction, AgentObservation) 
used to communicate with it.
"""

from .client import KernelEnv
from .models import AgentAction, AgentObservation

# Also export the old names for backward compatibility
from .models import KernelAction, KernelObservation

__all__ = [
    "AgentAction",
    "AgentObservation",
    "KernelEnv",
    # Backward-compatible aliases
    "KernelAction",
    "KernelObservation",
]
