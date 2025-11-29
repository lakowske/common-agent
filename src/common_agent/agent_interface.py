"""Common agent interface for multiple AI agent backends."""

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s"
)
logger = logging.getLogger(__name__)


class MessageRole(str, Enum):
    """Role of a message in the conversation."""

    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class Message(BaseModel):
    """A message in the agent conversation."""

    role: MessageRole = Field(..., description="Role of the message sender")
    content: str = Field(..., description="Content of the message")
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc), description="Message creation timestamp"
    )
    metadata: dict[str, Any] = Field(default_factory=dict, description="Additional message metadata")


class AgentResponse(BaseModel):
    """Response from an agent execution."""

    content: str = Field(..., description="The response content from the agent")
    role: MessageRole = Field(default=MessageRole.ASSISTANT, description="Role of the responder")
    metadata: dict[str, Any] = Field(default_factory=dict, description="Additional response metadata")
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc), description="Response creation timestamp"
    )
    model: Optional[str] = Field(None, description="Model used for the response")
    usage: Optional[dict[str, int]] = Field(None, description="Token usage information")


@dataclass
class AgentConfig:
    """Configuration for an agent backend."""

    model: Optional[str] = None
    temperature: float = 1.0
    max_tokens: Optional[int] = None
    timeout: float = 30.0
    api_key: Optional[str] = None
    additional_params: Optional[dict[str, Any]] = None

    def __post_init__(self) -> None:
        """Validate configuration after initialization."""
        if self.additional_params is None:
            self.additional_params = {}
        if self.temperature < 0 or self.temperature > 2:
            raise ValueError("temperature must be between 0 and 2")
        if self.timeout <= 0:
            raise ValueError("timeout must be positive")


class AgentInterface(ABC):
    """Abstract base class for agent backends.

    This interface provides a common API for interacting with different AI agent backends.
    Implementations should handle the specifics of each backend while maintaining a consistent
    interface for the client code.
    """

    def __init__(self, config: AgentConfig):
        """Initialize the agent with configuration.

        Args:
            config: Configuration for the agent backend.
        """
        self.config = config
        self.conversation_history: list[Message] = []
        logger.info(
            f"Initializing agent - model: {config.model}, temperature: {config.temperature}, "
            f"max_tokens: {config.max_tokens}"
        )

    @abstractmethod
    def send_message(self, content: str, role: MessageRole = MessageRole.USER) -> AgentResponse:
        """Send a message to the agent and get a response.

        Args:
            content: The message content to send.
            role: The role of the message sender (default: USER).

        Returns:
            AgentResponse containing the agent's response.

        Raises:
            ValueError: If the content is empty.
            Exception: If the backend communication fails.
        """
        pass

    @abstractmethod
    def reset_conversation(self) -> None:
        """Reset the conversation history."""
        pass

    def add_to_history(self, message: Message) -> None:
        """Add a message to the conversation history.

        Args:
            message: Message to add to history.
        """
        logger.debug(f"Adding message to history - role: {message.role}, content_length: {len(message.content)}")
        self.conversation_history.append(message)

    def get_history(self) -> list[Message]:
        """Get the conversation history.

        Returns:
            List of messages in the conversation.
        """
        logger.debug(f"Retrieving conversation history - message_count: {len(self.conversation_history)}")
        return self.conversation_history.copy()

    def clear_history(self) -> None:
        """Clear the conversation history."""
        logger.info(f"Clearing conversation history - previous_count: {len(self.conversation_history)}")
        self.conversation_history.clear()

    @abstractmethod
    def get_backend_name(self) -> str:
        """Get the name of the agent backend.

        Returns:
            Name of the backend implementation.
        """
        pass

    def __repr__(self) -> str:
        """String representation of the agent."""
        return (
            f"{self.__class__.__name__}(backend={self.get_backend_name()}, "
            f"model={self.config.model}, messages={len(self.conversation_history)})"
        )
