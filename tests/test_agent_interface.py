"""Tests for the agent interface."""

import pytest
from datetime import datetime

from common_agent.agent_interface import (
    AgentConfig,
    AgentInterface,
    AgentResponse,
    Message,
    MessageRole,
)


class MockAgent(AgentInterface):
    """Mock agent implementation for testing."""

    def send_message(self, content: str, role: MessageRole = MessageRole.USER) -> AgentResponse:
        """Mock send message."""
        # Add to history
        user_msg = Message(role=role, content=content)
        self.add_to_history(user_msg)

        # Create mock response
        response_content = f"Mock response to: {content}"
        response = AgentResponse(content=response_content, role=MessageRole.ASSISTANT)

        # Add response to history
        assistant_msg = Message(role=MessageRole.ASSISTANT, content=response_content)
        self.add_to_history(assistant_msg)

        return response

    def reset_conversation(self) -> None:
        """Reset conversation."""
        self.clear_history()

    def get_backend_name(self) -> str:
        """Get backend name."""
        return "mock"


class TestAgentConfig:
    """Tests for AgentConfig."""

    def test_default_config(self):
        """Test default configuration."""
        config = AgentConfig()
        assert config.model is None
        assert config.temperature == 1.0
        assert config.max_tokens is None
        assert config.timeout == 30.0
        assert config.api_key is None
        assert config.additional_params == {}

    def test_custom_config(self):
        """Test custom configuration."""
        config = AgentConfig(
            model="test-model",
            temperature=0.5,
            max_tokens=1000,
            timeout=60.0,
            api_key="test-key",
            additional_params={"key": "value"},
        )
        assert config.model == "test-model"
        assert config.temperature == 0.5
        assert config.max_tokens == 1000
        assert config.timeout == 60.0
        assert config.api_key == "test-key"
        assert config.additional_params == {"key": "value"}

    def test_invalid_temperature(self):
        """Test invalid temperature raises error."""
        with pytest.raises(ValueError, match="temperature must be between 0 and 2"):
            AgentConfig(temperature=-0.1)

        with pytest.raises(ValueError, match="temperature must be between 0 and 2"):
            AgentConfig(temperature=2.1)

    def test_invalid_timeout(self):
        """Test invalid timeout raises error."""
        with pytest.raises(ValueError, match="timeout must be positive"):
            AgentConfig(timeout=0)

        with pytest.raises(ValueError, match="timeout must be positive"):
            AgentConfig(timeout=-1)


class TestMessage:
    """Tests for Message."""

    def test_message_creation(self):
        """Test creating a message."""
        msg = Message(role=MessageRole.USER, content="Hello")
        assert msg.role == MessageRole.USER
        assert msg.content == "Hello"
        assert isinstance(msg.timestamp, datetime)
        assert msg.metadata == {}

    def test_message_with_metadata(self):
        """Test message with metadata."""
        metadata = {"key": "value", "number": 42}
        msg = Message(role=MessageRole.ASSISTANT, content="Response", metadata=metadata)
        assert msg.role == MessageRole.ASSISTANT
        assert msg.content == "Response"
        assert msg.metadata == metadata


class TestAgentResponse:
    """Tests for AgentResponse."""

    def test_response_creation(self):
        """Test creating a response."""
        response = AgentResponse(content="Test response")
        assert response.content == "Test response"
        assert response.role == MessageRole.ASSISTANT
        assert isinstance(response.timestamp, datetime)
        assert response.metadata == {}
        assert response.model is None
        assert response.usage is None

    def test_response_with_metadata(self):
        """Test response with full metadata."""
        usage = {"input_tokens": 10, "output_tokens": 20}
        metadata = {"key": "value"}

        response = AgentResponse(
            content="Response",
            role=MessageRole.ASSISTANT,
            metadata=metadata,
            model="test-model",
            usage=usage,
        )

        assert response.content == "Response"
        assert response.model == "test-model"
        assert response.usage == usage
        assert response.metadata == metadata


class TestAgentInterface:
    """Tests for AgentInterface."""

    def test_agent_initialization(self):
        """Test agent initialization."""
        config = AgentConfig(model="test-model", temperature=0.7)
        agent = MockAgent(config)

        assert agent.config == config
        assert len(agent.conversation_history) == 0

    def test_send_message(self):
        """Test sending a message."""
        config = AgentConfig()
        agent = MockAgent(config)

        response = agent.send_message("Hello")

        assert response.content == "Mock response to: Hello"
        assert response.role == MessageRole.ASSISTANT
        assert len(agent.conversation_history) == 2  # User message + Assistant response

    def test_conversation_history(self):
        """Test conversation history management."""
        config = AgentConfig()
        agent = MockAgent(config)

        # Send multiple messages
        agent.send_message("First message")
        agent.send_message("Second message")

        history = agent.get_history()
        assert len(history) == 4  # 2 user messages + 2 assistant responses

        # Check order
        assert history[0].role == MessageRole.USER
        assert history[0].content == "First message"
        assert history[1].role == MessageRole.ASSISTANT
        assert history[2].role == MessageRole.USER
        assert history[2].content == "Second message"
        assert history[3].role == MessageRole.ASSISTANT

    def test_clear_history(self):
        """Test clearing conversation history."""
        config = AgentConfig()
        agent = MockAgent(config)

        agent.send_message("Message")
        assert len(agent.conversation_history) > 0

        agent.clear_history()
        assert len(agent.conversation_history) == 0

    def test_reset_conversation(self):
        """Test resetting conversation."""
        config = AgentConfig()
        agent = MockAgent(config)

        agent.send_message("Message")
        assert len(agent.conversation_history) > 0

        agent.reset_conversation()
        assert len(agent.conversation_history) == 0

    def test_get_backend_name(self):
        """Test getting backend name."""
        config = AgentConfig()
        agent = MockAgent(config)

        assert agent.get_backend_name() == "mock"

    def test_repr(self):
        """Test string representation."""
        config = AgentConfig(model="test-model")
        agent = MockAgent(config)

        repr_str = repr(agent)
        assert "MockAgent" in repr_str
        assert "backend=mock" in repr_str
        assert "model=test-model" in repr_str
        assert "messages=0" in repr_str

        # Add messages and check count
        agent.send_message("Test")
        repr_str = repr(agent)
        assert "messages=2" in repr_str

    def test_add_to_history(self):
        """Test manually adding to history."""
        config = AgentConfig()
        agent = MockAgent(config)

        msg = Message(role=MessageRole.SYSTEM, content="System message")
        agent.add_to_history(msg)

        assert len(agent.conversation_history) == 1
        assert agent.conversation_history[0] == msg
