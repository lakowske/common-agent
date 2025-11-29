"""A common agent interface with multiple backend adapters including Claude Agent SDK."""

__version__ = "0.1.0"
__author__ = "Seth"
__email__ = "seth@example.com"

from .agent_interface import AgentConfig, AgentInterface, AgentResponse, Message, MessageRole
from .backends.claude_sdk_backend import ClaudeSDKBackend

__all__ = [
    "AgentInterface",
    "AgentConfig",
    "AgentResponse",
    "Message",
    "MessageRole",
    "ClaudeSDKBackend",
]
