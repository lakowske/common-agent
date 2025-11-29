"""Claude Agent SDK backend implementation."""

import logging
import os
from typing import Optional

import anyio

from common_agent.agent_interface import AgentConfig, AgentInterface, AgentResponse, Message, MessageRole

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s"
)
logger = logging.getLogger(__name__)


class ClaudeSDKBackend(AgentInterface):
    """Backend adapter for Anthropic's Claude Agent SDK.

    This adapter wraps the Claude Agent SDK to provide a common agent interface.
    It handles async operations and maintains conversation history.
    """

    def __init__(self, config: AgentConfig):
        """Initialize the Claude SDK backend.

        Args:
            config: Configuration for the agent backend.

        Raises:
            ImportError: If claude-agent-sdk is not installed.
            ValueError: If API key is not provided or found in environment.
        """
        super().__init__(config)

        # Import claude-agent-sdk
        try:
            from claude_agent_sdk import (
                AssistantMessage,
                CLIConnectionError,
                CLIJSONDecodeError,
                CLINotFoundError,
                ClaudeAgentOptions,
                ClaudeSDKClient,
                ClaudeSDKError,
                ProcessError,
                TextBlock,
            )

            self._ClaudeSDKClient = ClaudeSDKClient
            self._ClaudeAgentOptions = ClaudeAgentOptions
            self._AssistantMessage = AssistantMessage
            self._TextBlock = TextBlock
            self._ClaudeSDKError = ClaudeSDKError
            self._CLINotFoundError = CLINotFoundError
            self._CLIConnectionError = CLIConnectionError
            self._ProcessError = ProcessError
            self._CLIJSONDecodeError = CLIJSONDecodeError

            logger.info("Successfully imported claude-agent-sdk")
        except ImportError as e:
            logger.error(f"Failed to import claude-agent-sdk - error: {str(e)}")
            raise ImportError(
                "claude-agent-sdk is not installed. Install it with: pip install claude-agent-sdk"
            ) from e

        # Note: API key is not required when using Claude Code CLI with a Max plan
        # The CLI handles authentication automatically
        # If you need to use an API key, set it via ANTHROPIC_API_KEY environment variable
        api_key = config.api_key or os.getenv("ANTHROPIC_API_KEY")
        if api_key:
            logger.info("API key provided - will be used if required by the backend")
        else:
            logger.info("No API key set - using Claude Code CLI authentication (requires Claude Max plan)")

        # Store system prompt from additional params
        self._system_prompt = config.additional_params.get("system_prompt") if config.additional_params else None

        logger.info(
            f"Initialized ClaudeSDKBackend - model: {config.model}, temperature: {config.temperature}, "
            f"system_prompt_set: {self._system_prompt is not None}"
        )

    def _create_options(self) -> "ClaudeAgentOptions":
        """Create ClaudeAgentOptions from the agent config.

        Returns:
            ClaudeAgentOptions configured for this backend.
        """
        logger.debug("Creating Claude Agent SDK options from config")

        # Build options dict
        options_dict = {}

        if self._system_prompt:
            options_dict["system_prompt"] = self._system_prompt

        # Add permission mode if specified
        if self.config.additional_params:
            if "permission_mode" in self.config.additional_params:
                options_dict["permission_mode"] = self.config.additional_params["permission_mode"]
            if "allowed_tools" in self.config.additional_params:
                options_dict["allowed_tools"] = self.config.additional_params["allowed_tools"]
            if "max_turns" in self.config.additional_params:
                options_dict["max_turns"] = self.config.additional_params["max_turns"]
            if "cwd" in self.config.additional_params:
                options_dict["cwd"] = self.config.additional_params["cwd"]

        logger.debug(f"Created options with parameters: {list(options_dict.keys())}")
        return self._ClaudeAgentOptions(**options_dict)

    def send_message(self, content: str, role: MessageRole = MessageRole.USER) -> AgentResponse:
        """Send a message to the Claude agent and get a response.

        This method wraps the async SDK operations in a sync interface.

        Args:
            content: The message content to send.
            role: The role of the message sender (default: USER).

        Returns:
            AgentResponse containing the agent's response.

        Raises:
            ValueError: If the content is empty.
            Exception: If the backend communication fails.
        """
        logger.info(f"Sending message - role: {role}, content_length: {len(content)}")

        if not content.strip():
            logger.error("Empty message content provided")
            raise ValueError("Message content cannot be empty")

        # Add user message to history
        user_message = Message(role=role, content=content)
        self.add_to_history(user_message)

        # Run async query in sync context
        try:
            response = anyio.run(self._async_send_message, content)
            logger.info(f"Received response - content_length: {len(response.content)}")

            # Add assistant response to history
            assistant_message = Message(role=MessageRole.ASSISTANT, content=response.content, metadata=response.metadata)
            self.add_to_history(assistant_message)

            return response

        except self._CLINotFoundError as e:
            logger.error(f"Claude CLI not found - error: {str(e)}")
            raise RuntimeError(
                "Claude Code CLI is not installed. Please install it: npm install -g @anthropic-ai/claude-code"
            ) from e

        except self._CLIConnectionError as e:
            logger.error(f"Connection to Claude CLI failed - error: {str(e)}")
            raise RuntimeError(f"Failed to connect to Claude CLI: {str(e)}") from e

        except self._ProcessError as e:
            logger.error(f"Claude CLI process error - exit_code: {e.exit_code}, error: {str(e)}", exc_info=True)
            raise RuntimeError(f"Claude CLI process failed with exit code {e.exit_code}: {str(e)}") from e

        except self._CLIJSONDecodeError as e:
            logger.error(f"Failed to parse Claude response - error: {str(e)}")
            raise RuntimeError(f"Failed to parse Claude response: {str(e)}") from e

        except self._ClaudeSDKError as e:
            logger.error(f"Claude SDK error - error: {str(e)}", exc_info=True)
            raise RuntimeError(f"Claude SDK error: {str(e)}") from e

        except Exception as e:
            logger.error(f"Unexpected error during message send - error: {str(e)}", exc_info=True)
            raise

    async def _async_send_message(self, content: str) -> AgentResponse:
        """Async implementation of send_message.

        Args:
            content: The message content to send.

        Returns:
            AgentResponse containing the agent's response.
        """
        logger.debug("Starting async message send")

        options = self._create_options()
        response_text = ""
        response_metadata = {}

        async with self._ClaudeSDKClient(options=options) as client:
            logger.debug("Claude SDK client created, sending query")
            await client.query(prompt=content)

            logger.debug("Receiving response from Claude")
            async for message in client.receive_response():
                if isinstance(message, self._AssistantMessage):
                    logger.debug(f"Received AssistantMessage - block_count: {len(message.content)}")
                    for block in message.content:
                        if isinstance(block, self._TextBlock):
                            response_text += block.text
                            logger.debug(f"Extracted text block - length: {len(block.text)}")

                    # Store message metadata
                    if hasattr(message, "model"):
                        response_metadata["model"] = message.model
                    if hasattr(message, "usage"):
                        response_metadata["usage"] = message.usage

        logger.debug(f"Async message send complete - response_length: {len(response_text)}")

        return AgentResponse(
            content=response_text,
            role=MessageRole.ASSISTANT,
            metadata=response_metadata,
            model=response_metadata.get("model"),
            usage=response_metadata.get("usage"),
        )

    def reset_conversation(self) -> None:
        """Reset the conversation history.

        Note: This only clears the local history. The Claude SDK maintains
        its own session that cannot be directly reset. To start a fresh
        conversation, create a new backend instance.
        """
        logger.info(f"Resetting conversation - clearing {len(self.conversation_history)} messages")
        self.clear_history()

    def get_backend_name(self) -> str:
        """Get the name of the agent backend.

        Returns:
            Name of the backend implementation.
        """
        return "claude-agent-sdk"
