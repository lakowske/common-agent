"""CLI frontend for the common agent interface."""

import argparse
import logging
import os
import sys
from pathlib import Path
from typing import Optional

from common_agent import AgentConfig, ClaudeSDKBackend, MessageRole

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s"
)
logger = logging.getLogger(__name__)


def create_agent(
    backend: str = "claude-sdk",
    model: Optional[str] = None,
    temperature: float = 1.0,
    max_tokens: Optional[int] = None,
    system_prompt: Optional[str] = None,
    permission_mode: str = "default",
    allowed_tools: Optional[list[str]] = None,
) -> ClaudeSDKBackend:
    """Create an agent backend instance.

    Args:
        backend: Backend to use (currently only 'claude-sdk' supported).
        model: Model to use for the backend.
        temperature: Temperature for generation (0.0 - 2.0).
        max_tokens: Maximum tokens for response.
        system_prompt: System prompt to set agent behavior.
        permission_mode: Permission mode ('default', 'acceptEdits', 'bypassPermissions').
        allowed_tools: List of allowed tools for the agent.

    Returns:
        Configured agent backend instance.

    Raises:
        ValueError: If an unsupported backend is specified.
    """
    logger.info(
        f"Creating agent - backend: {backend}, model: {model}, temperature: {temperature}, "
        f"permission_mode: {permission_mode}"
    )

    # Build additional params
    additional_params = {"permission_mode": permission_mode}

    if system_prompt:
        additional_params["system_prompt"] = system_prompt

    if allowed_tools:
        additional_params["allowed_tools"] = allowed_tools

    # Create config
    config = AgentConfig(
        model=model, temperature=temperature, max_tokens=max_tokens, additional_params=additional_params
    )

    # Create backend
    if backend == "claude-sdk":
        logger.debug("Creating ClaudeSDKBackend instance")
        return ClaudeSDKBackend(config)
    else:
        logger.error(f"Unsupported backend requested - backend: {backend}")
        raise ValueError(f"Unsupported backend: {backend}. Currently only 'claude-sdk' is supported.")


def interactive_mode(agent: ClaudeSDKBackend, verbose: bool = False) -> None:
    """Run the agent in interactive chat mode.

    Args:
        agent: The agent backend to use.
        verbose: Whether to show verbose output including metadata.
    """
    logger.info("Starting interactive mode")
    print(f"\n{'='*60}")
    print(f"Common Agent CLI - Interactive Mode")
    print(f"Backend: {agent.get_backend_name()}")
    print(f"{'='*60}")
    print("Type 'exit' or 'quit' to end the conversation")
    print("Type 'reset' to clear conversation history")
    print("Type 'history' to view conversation history")
    print(f"{'='*60}\n")

    while True:
        try:
            # Get user input
            user_input = input("You: ").strip()

            if not user_input:
                continue

            # Handle special commands
            if user_input.lower() in ["exit", "quit"]:
                logger.info("User requested exit")
                print("\nGoodbye!")
                break

            elif user_input.lower() == "reset":
                logger.info("User requested conversation reset")
                agent.reset_conversation()
                print("\n[Conversation history cleared]\n")
                continue

            elif user_input.lower() == "history":
                logger.info("User requested conversation history")
                history = agent.get_history()
                print(f"\n{'='*60}")
                print(f"Conversation History ({len(history)} messages)")
                print(f"{'='*60}")
                for i, msg in enumerate(history, 1):
                    print(f"\n[{i}] {msg.role.value.upper()}: {msg.content[:100]}...")
                    if verbose and msg.metadata:
                        print(f"    Metadata: {msg.metadata}")
                print(f"{'='*60}\n")
                continue

            # Send message to agent
            logger.info(f"Sending user message - length: {len(user_input)}")
            try:
                response = agent.send_message(user_input)

                # Display response
                print(f"\n{agent.get_backend_name().title()}: {response.content}\n")

                # Show metadata if verbose
                if verbose:
                    if response.model:
                        print(f"[Model: {response.model}]")
                    if response.usage:
                        print(f"[Usage: {response.usage}]")
                    print()

            except Exception as e:
                logger.error(f"Error during message send - error: {str(e)}", exc_info=True)
                print(f"\n[Error: {str(e)}]\n")

        except KeyboardInterrupt:
            logger.info("Received keyboard interrupt")
            print("\n\nGoodbye!")
            break
        except EOFError:
            logger.info("Received EOF")
            print("\n\nGoodbye!")
            break


def single_query_mode(agent: ClaudeSDKBackend, query: str, verbose: bool = False) -> None:
    """Run a single query and exit.

    Args:
        agent: The agent backend to use.
        query: The query to send.
        verbose: Whether to show verbose output including metadata.
    """
    logger.info(f"Single query mode - query_length: {len(query)}")

    try:
        response = agent.send_message(query)
        print(response.content)

        if verbose:
            print(f"\n{'='*60}")
            print("Response Metadata:")
            if response.model:
                print(f"  Model: {response.model}")
            if response.usage:
                print(f"  Usage: {response.usage}")
            print(f"  Timestamp: {response.timestamp}")
            print(f"{'='*60}")

    except Exception as e:
        logger.error(f"Error during query - error: {str(e)}", exc_info=True)
        print(f"Error: {str(e)}", file=sys.stderr)
        sys.exit(1)


def main() -> None:
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Common Agent CLI - A unified interface for AI agent backends",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Interactive mode with Claude SDK backend
  common-agent

  # Single query
  common-agent --query "What is the capital of France?"

  # With system prompt
  common-agent --system-prompt "You are a Python expert" --query "Explain decorators"

  # With tools enabled
  common-agent --tools Read Write Bash

  # With different permission mode
  common-agent --permission-mode acceptEdits
        """,
    )

    # Backend selection
    parser.add_argument("--backend", default="claude-sdk", help="Backend to use (default: claude-sdk)")

    # Model configuration
    parser.add_argument("--model", help="Model to use (backend-specific)")
    parser.add_argument("--temperature", type=float, default=1.0, help="Temperature (0.0-2.0, default: 1.0)")
    parser.add_argument("--max-tokens", type=int, help="Maximum tokens for response")

    # Agent configuration
    parser.add_argument("--system-prompt", help="System prompt to set agent behavior")
    parser.add_argument(
        "--permission-mode",
        choices=["default", "acceptEdits", "bypassPermissions"],
        default="default",
        help="Permission mode for tool usage",
    )
    parser.add_argument("--tools", nargs="*", help="Allowed tools for the agent")

    # Query modes
    parser.add_argument("--query", help="Single query to run (non-interactive)")
    parser.add_argument("-i", "--interactive", action="store_true", help="Force interactive mode")

    # Output options
    parser.add_argument("-v", "--verbose", action="store_true", help="Show verbose output including metadata")
    parser.add_argument("--debug", action="store_true", help="Enable debug logging")

    args = parser.parse_args()

    # Set logging level
    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)
        logger.debug("Debug logging enabled")

    # Create agent
    try:
        agent = create_agent(
            backend=args.backend,
            model=args.model,
            temperature=args.temperature,
            max_tokens=args.max_tokens,
            system_prompt=args.system_prompt,
            permission_mode=args.permission_mode,
            allowed_tools=args.tools,
        )
        logger.info("Agent created successfully")
    except Exception as e:
        logger.error(f"Failed to create agent - error: {str(e)}", exc_info=True)
        print(f"Error creating agent: {str(e)}", file=sys.stderr)
        sys.exit(1)

    # Run in appropriate mode
    if args.query:
        logger.info("Running in single query mode")
        single_query_mode(agent, args.query, verbose=args.verbose)
    else:
        logger.info("Running in interactive mode")
        interactive_mode(agent, verbose=args.verbose)


if __name__ == "__main__":
    main()
