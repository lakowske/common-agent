"""Basic usage examples for the common-agent library.

This file demonstrates how to use the common agent interface with the Claude SDK backend.

Prerequisites:
- Install the package: pip install -e .
- Either have a Claude Max plan OR set ANTHROPIC_API_KEY environment variable
"""

import os
from common_agent import AgentConfig, ClaudeSDKBackend, MessageRole


def example_simple_query():
    """Simple single query example."""
    print("\n" + "=" * 60)
    print("Example 1: Simple Query")
    print("=" * 60)

    # Create configuration
    config = AgentConfig(
        temperature=0.7,
        additional_params={"system_prompt": "You are a helpful assistant. Keep responses brief."},
    )

    # Create agent
    agent = ClaudeSDKBackend(config)

    # Send a query
    response = agent.send_message("What is 2 + 2?")
    print(f"\nResponse: {response.content}")


def example_conversation():
    """Multi-turn conversation example."""
    print("\n" + "=" * 60)
    print("Example 2: Multi-Turn Conversation")
    print("=" * 60)

    config = AgentConfig(
        temperature=0.7,
        additional_params={"system_prompt": "You are a helpful Python tutor. Keep explanations concise."},
    )

    agent = ClaudeSDKBackend(config)

    # First message
    print("\nUser: What are list comprehensions?")
    response1 = agent.send_message("What are list comprehensions in Python?")
    print(f"Agent: {response1.content}")

    # Follow-up message
    print("\nUser: Show me an example")
    response2 = agent.send_message("Show me an example")
    print(f"Agent: {response2.content}")

    # Check conversation history
    print(f"\nConversation has {len(agent.get_history())} messages")


def example_with_tools():
    """Example using tools with permission mode."""
    print("\n" + "=" * 60)
    print("Example 3: Agent with Tools")
    print("=" * 60)

    config = AgentConfig(
        temperature=0.7,
        additional_params={
            "system_prompt": "You are a helpful assistant that can read files.",
            "allowed_tools": ["Read"],
            "permission_mode": "default",
        },
    )

    agent = ClaudeSDKBackend(config)

    print("\nAsking agent about file operations...")
    response = agent.send_message("What tools do you have available?")
    print(f"Agent: {response.content}")


def example_history_management():
    """Example demonstrating history management."""
    print("\n" + "=" * 60)
    print("Example 4: History Management")
    print("=" * 60)

    config = AgentConfig(additional_params={"system_prompt": "You are a helpful assistant."})

    agent = ClaudeSDKBackend(config)

    # Send some messages
    agent.send_message("Remember this: my favorite color is blue")
    agent.send_message("Remember this: I like Python programming")

    print(f"\nHistory has {len(agent.get_history())} messages")

    # View history
    print("\nConversation history:")
    for i, msg in enumerate(agent.get_history(), 1):
        print(f"  {i}. {msg.role.value}: {msg.content[:50]}...")

    # Reset conversation
    agent.reset_conversation()
    print(f"\nAfter reset: {len(agent.get_history())} messages")


def example_error_handling():
    """Example demonstrating error handling."""
    print("\n" + "=" * 60)
    print("Example 5: Error Handling")
    print("=" * 60)

    config = AgentConfig()
    agent = ClaudeSDKBackend(config)

    # Try to send empty message
    try:
        agent.send_message("")
    except ValueError as e:
        print(f"\nCaught expected error: {e}")

    # Try to send whitespace-only message
    try:
        agent.send_message("   ")
    except ValueError as e:
        print(f"Caught expected error: {e}")

    print("\nError handling works correctly!")


def main():
    """Run all examples."""
    # Check for API key (optional if you have Claude Max plan)
    if not os.getenv("ANTHROPIC_API_KEY"):
        print("Note: ANTHROPIC_API_KEY environment variable not set")
        print("If you have a Claude Max plan, this is fine - it will use Claude Code CLI authentication")
        print("Otherwise, set your API key with: export ANTHROPIC_API_KEY='your-key-here'")
        print()

    print("\n" + "=" * 60)
    print("Common Agent - Basic Usage Examples")
    print("=" * 60)

    try:
        # Run examples
        example_simple_query()
        example_conversation()
        example_with_tools()
        example_history_management()
        example_error_handling()

        print("\n" + "=" * 60)
        print("All examples completed successfully!")
        print("=" * 60 + "\n")

    except Exception as e:
        print(f"\nError running examples: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    main()
