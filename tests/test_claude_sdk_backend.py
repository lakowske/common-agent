"""Tests for the Claude SDK backend.

Note: These are primarily integration tests that require:
1. claude-agent-sdk installed
2. ANTHROPIC_API_KEY environment variable set
3. Claude Code CLI installed

Most tests are skipped if these requirements are not met.
"""

import os

import pytest

from common_agent.agent_interface import AgentConfig, MessageRole

# Try to import the backend
try:
    from common_agent.backends.claude_sdk_backend import ClaudeSDKBackend

    BACKEND_AVAILABLE = True
except ImportError:
    BACKEND_AVAILABLE = False

# Check if API key is available
HAS_API_KEY = "ANTHROPIC_API_KEY" in os.environ

# Mark for skipping tests if requirements not met
requires_backend = pytest.mark.skipif(not BACKEND_AVAILABLE, reason="claude-agent-sdk not installed")
requires_api_key = pytest.mark.skipif(not HAS_API_KEY, reason="ANTHROPIC_API_KEY not set")
requires_full_setup = pytest.mark.skipif(
    not (BACKEND_AVAILABLE and HAS_API_KEY), reason="Backend or API key not available"
)


class TestClaudeSDKBackendConfig:
    """Tests for ClaudeSDKBackend configuration."""

    @requires_backend
    def test_backend_import(self):
        """Test that backend can be imported."""
        from common_agent.backends.claude_sdk_backend import ClaudeSDKBackend

        assert ClaudeSDKBackend is not None

    @requires_backend
    def test_initialization_without_api_key(self):
        """Test initialization fails without API key."""
        # Save and remove API key
        api_key = os.environ.pop("ANTHROPIC_API_KEY", None)

        try:
            config = AgentConfig()
            with pytest.raises(ValueError, match="API key required"):
                ClaudeSDKBackend(config)
        finally:
            # Restore API key if it existed
            if api_key:
                os.environ["ANTHROPIC_API_KEY"] = api_key

    @requires_api_key
    @requires_backend
    def test_initialization_with_env_api_key(self):
        """Test initialization with API key from environment."""
        config = AgentConfig()
        backend = ClaudeSDKBackend(config)

        assert backend.get_backend_name() == "claude-agent-sdk"
        assert len(backend.conversation_history) == 0

    @requires_backend
    def test_initialization_with_config_api_key(self):
        """Test initialization with API key from config."""
        config = AgentConfig(api_key="test-key-from-config")
        backend = ClaudeSDKBackend(config)

        assert backend.get_backend_name() == "claude-agent-sdk"

    @requires_api_key
    @requires_backend
    def test_initialization_with_system_prompt(self):
        """Test initialization with system prompt."""
        config = AgentConfig(additional_params={"system_prompt": "You are a helpful assistant"})
        backend = ClaudeSDKBackend(config)

        assert backend._system_prompt == "You are a helpful assistant"

    @requires_api_key
    @requires_backend
    def test_initialization_with_tools(self):
        """Test initialization with allowed tools."""
        config = AgentConfig(additional_params={"allowed_tools": ["Read", "Write"]})
        backend = ClaudeSDKBackend(config)

        assert backend.config.additional_params["allowed_tools"] == ["Read", "Write"]


@pytest.mark.integration
class TestClaudeSDKBackendIntegration:
    """Integration tests for ClaudeSDKBackend.

    These tests require full setup and actually call the Claude API.
    They should be run sparingly to avoid API costs.
    """

    @requires_full_setup
    def test_simple_query(self):
        """Test a simple query to the backend."""
        config = AgentConfig(
            additional_params={
                "system_prompt": "You are a helpful assistant. Keep responses brief.",
                "permission_mode": "default",
            }
        )
        backend = ClaudeSDKBackend(config)

        # Send a simple math question
        response = backend.send_message("What is 2 + 2? Answer with just the number.")

        # Check response
        assert response is not None
        assert response.content is not None
        assert len(response.content) > 0
        assert "4" in response.content

        # Check history
        assert len(backend.conversation_history) == 2
        assert backend.conversation_history[0].role == MessageRole.USER
        assert backend.conversation_history[1].role == MessageRole.ASSISTANT

    @requires_full_setup
    def test_conversation_history(self):
        """Test conversation history is maintained."""
        config = AgentConfig(additional_params={"system_prompt": "You are a helpful assistant. Keep responses brief."})
        backend = ClaudeSDKBackend(config)

        # First message
        response1 = backend.send_message("Remember this number: 42")
        assert len(backend.conversation_history) == 2

        # Second message referencing first
        response2 = backend.send_message("What number did I tell you to remember?")
        assert len(backend.conversation_history) == 4

        # Response should mention 42
        assert "42" in response2.content

    @requires_full_setup
    def test_reset_conversation(self):
        """Test resetting conversation clears history."""
        config = AgentConfig(additional_params={"system_prompt": "You are a helpful assistant."})
        backend = ClaudeSDKBackend(config)

        # Send message
        backend.send_message("Hello")
        assert len(backend.conversation_history) > 0

        # Reset
        backend.reset_conversation()
        assert len(backend.conversation_history) == 0

    @requires_full_setup
    def test_empty_message_raises_error(self):
        """Test that empty message raises ValueError."""
        config = AgentConfig()
        backend = ClaudeSDKBackend(config)

        with pytest.raises(ValueError, match="Message content cannot be empty"):
            backend.send_message("")

        with pytest.raises(ValueError, match="Message content cannot be empty"):
            backend.send_message("   ")


class TestClaudeSDKBackendUnit:
    """Unit tests for ClaudeSDKBackend that don't require API calls."""

    @requires_backend
    @requires_api_key
    def test_get_backend_name(self):
        """Test getting backend name."""
        config = AgentConfig()
        backend = ClaudeSDKBackend(config)

        assert backend.get_backend_name() == "claude-agent-sdk"

    @requires_backend
    @requires_api_key
    def test_create_options_basic(self):
        """Test creating basic options."""
        config = AgentConfig()
        backend = ClaudeSDKBackend(config)

        options = backend._create_options()
        assert options is not None

    @requires_backend
    @requires_api_key
    def test_create_options_with_system_prompt(self):
        """Test creating options with system prompt."""
        config = AgentConfig(additional_params={"system_prompt": "Test prompt"})
        backend = ClaudeSDKBackend(config)

        # Options creation is tested indirectly
        assert backend._system_prompt == "Test prompt"

    @requires_backend
    @requires_api_key
    def test_create_options_with_permission_mode(self):
        """Test creating options with permission mode."""
        config = AgentConfig(additional_params={"permission_mode": "acceptEdits"})
        backend = ClaudeSDKBackend(config)

        assert backend.config.additional_params["permission_mode"] == "acceptEdits"

    @requires_backend
    @requires_api_key
    def test_create_options_with_allowed_tools(self):
        """Test creating options with allowed tools."""
        tools = ["Read", "Write", "Bash"]
        config = AgentConfig(additional_params={"allowed_tools": tools})
        backend = ClaudeSDKBackend(config)

        assert backend.config.additional_params["allowed_tools"] == tools
