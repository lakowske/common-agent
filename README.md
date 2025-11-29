# Common Agent

A unified interface for AI agent backends with comprehensive logging, testing, and CLI support.

## Overview

Common Agent provides a clean, abstract interface for working with different AI agent backends. Currently, it supports Anthropic's Claude Agent SDK, with the ability to easily add more backends in the future.

### Key Features

- **Unified Interface**: Work with different AI agent backends through a common API
- **Claude Agent SDK Integration**: Full support for Anthropic's Claude Agent SDK
- **CLI Frontend**: Interactive and single-query modes for easy interaction
- **Comprehensive Logging**: Detailed logging at service boundaries with severity levels, file locations, and variable tracking
- **Type Safety**: Full type hints and Pydantic models for data validation
- **Async Support**: Native async/await support via anyio
- **Conversation History**: Automatic tracking and management of conversation context
- **Configurable**: Flexible configuration for models, temperature, tools, and permissions
- **Well-Tested**: Comprehensive test suite with unit and integration tests

## Installation

### Prerequisites

- Python 3.10 or higher
- Node.js 18+ (for Claude Code CLI)
- Either:
  - Claude Max plan (uses Claude Code CLI authentication automatically), OR
  - Anthropic API key

### Install from Source

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/common-agent.git
cd common-agent

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install with development dependencies
make install
# Or: pip install -e ".[dev]"

# Install pre-commit hooks
pre-commit install
```

### Environment Setup

**Option 1: Using Claude Max Plan (Recommended)**

If you have a Claude Max plan, the SDK will automatically use your Claude Code CLI authentication. No additional setup required!

**Option 2: Using Anthropic API Key**

If you don't have a Claude Max plan, set your Anthropic API key:

```bash
export ANTHROPIC_API_KEY="your-api-key-here"
```

Or create a `.env` file in your project directory.

## Quick Start

### Interactive Mode

```bash
# Start an interactive chat session
common-agent

# With custom system prompt
common-agent --system-prompt "You are a Python expert"

# With tools enabled
common-agent --tools Read Write Bash

# With auto-accept edits
common-agent --permission-mode acceptEdits
```

### Single Query Mode

```bash
# Run a single query
common-agent --query "What is the capital of France?"

# With verbose output
common-agent --query "Explain Python decorators" --verbose

# With specific temperature
common-agent --temperature 0.5 --query "Write a haiku about coding"
```

### Programmatic Usage

```python
from common_agent import AgentConfig, ClaudeSDKBackend

# Create configuration
config = AgentConfig(
    temperature=0.7,
    additional_params={
        "system_prompt": "You are a helpful coding assistant",
        "permission_mode": "acceptEdits",
        "allowed_tools": ["Read", "Write"]
    }
)

# Create backend
agent = ClaudeSDKBackend(config)

# Send messages
response = agent.send_message("Explain list comprehensions in Python")
print(response.content)

# Conversation history is maintained
response = agent.send_message("Show me an example")
print(response.content)

# View history
for msg in agent.get_history():
    print(f"{msg.role}: {msg.content}")

# Reset when needed
agent.reset_conversation()
```

## Architecture

### Agent Interface

The `AgentInterface` abstract base class defines the common API:

```python
class AgentInterface(ABC):
    def send_message(self, content: str, role: MessageRole) -> AgentResponse:
        """Send a message and get a response."""
        pass

    def reset_conversation(self) -> None:
        """Reset conversation history."""
        pass

    def get_backend_name(self) -> str:
        """Get the backend name."""
        pass

    def get_history(self) -> list[Message]:
        """Get conversation history."""
        pass
```

### Configuration

The `AgentConfig` dataclass provides flexible configuration:

```python
@dataclass
class AgentConfig:
    model: Optional[str] = None
    temperature: float = 1.0
    max_tokens: Optional[int] = None
    timeout: float = 30.0
    api_key: Optional[str] = None
    additional_params: Optional[dict[str, Any]] = None
```

### Backend Implementation

Currently supported backends:

#### Claude Agent SDK Backend

Wraps Anthropic's Claude Agent SDK with:

- Full async support via anyio
- Conversation history management
- Tool permission control
- Comprehensive error handling
- Detailed logging

Additional parameters:

- `system_prompt`: Custom system instructions
- `permission_mode`: `"default"`, `"acceptEdits"`, or `"bypassPermissions"`
- `allowed_tools`: List of tools (e.g., `["Read", "Write", "Bash"]`)
- `max_turns`: Limit conversation length
- `cwd`: Working directory for file operations

## CLI Reference

### Commands

```bash
common-agent [OPTIONS]
```

### Options

**Backend Configuration:**

- `--backend`: Backend to use (default: `claude-sdk`)
- `--model`: Model to use (backend-specific)
- `--temperature`: Temperature 0.0-2.0 (default: 1.0)
- `--max-tokens`: Maximum tokens for response

**Agent Configuration:**

- `--system-prompt`: System prompt to set agent behavior
- `--permission-mode`: Permission mode (`default`, `acceptEdits`, `bypassPermissions`)
- `--tools`: Allowed tools (e.g., `--tools Read Write Bash`)

**Query Modes:**

- `--query`: Single query to run (non-interactive)
- `-i, --interactive`: Force interactive mode

**Output Options:**

- `-v, --verbose`: Show verbose output including metadata
- `--debug`: Enable debug logging

### Interactive Mode Commands

While in interactive mode:

- `exit` or `quit`: End the session
- `reset`: Clear conversation history
- `history`: View conversation history

## Development

### Project Structure

```
common-agent/
├── src/
│   └── common_agent/
│       ├── __init__.py           # Package exports
│       ├── agent_interface.py     # Abstract interface
│       ├── cli.py                 # CLI frontend
│       └── backends/
│           ├── __init__.py
│           └── claude_sdk_backend.py  # Claude SDK implementation
├── tests/
│   ├── test_agent_interface.py    # Interface tests
│   └── test_claude_sdk_backend.py # Backend tests
├── pyproject.toml                 # Project configuration
└── README.md                      # This file
```

### Running Tests

```bash
# Using Make (recommended)
make test

# Or run pytest directly
pytest

# Run with coverage
pytest --cov=common_agent --cov-report=html

# Run only unit tests (skip integration)
pytest -m "not integration"

# Run with verbose output
pytest -v

# Run specific test file
pytest tests/test_agent_interface.py
```

### Code Quality

```bash
# Using Make (recommended)
make format      # Format code
make lint        # Lint code
make type-check  # Type checking
make all         # Run all checks

# Or run tools directly
ruff format .
ruff check .
ruff check --fix .
mypy src/
pre-commit run --all-files
```

### Adding a New Backend

To add a new backend:

1. Create a new file in `src/common_agent/backends/`
2. Implement the `AgentInterface` abstract class
3. Add comprehensive logging
4. Add tests in `tests/test_your_backend.py`
5. Update `src/common_agent/backends/__init__.py`
6. Update documentation

Example:

```python
from common_agent.agent_interface import AgentInterface, AgentConfig, AgentResponse, MessageRole

class MyCustomBackend(AgentInterface):
    def __init__(self, config: AgentConfig):
        super().__init__(config)
        # Initialize your backend

    def send_message(self, content: str, role: MessageRole = MessageRole.USER) -> AgentResponse:
        # Implement message sending
        pass

    def reset_conversation(self) -> None:
        # Implement conversation reset
        self.clear_history()

    def get_backend_name(self) -> str:
        return "my-custom-backend"
```

## Logging

All components use comprehensive logging following these standards:

- **Time**: ISO format timestamps
- **Severity**: DEBUG, INFO, WARNING, ERROR, CRITICAL
- **File Location**: Filename and line number
- **Context**: Operation descriptions
- **Variables**: Key variable names and values

Example log output:

```
2025-01-15 10:30:45 - common_agent.cli - INFO - [cli.py:42] - Creating agent - backend: claude-sdk, model: None, temperature: 1.0, permission_mode: default
2025-01-15 10:30:45 - common_agent.backends.claude_sdk_backend - INFO - [claude_sdk_backend.py:56] - Initialized ClaudeSDKBackend - model: None, temperature: 1.0, system_prompt_set: False
2025-01-15 10:30:50 - common_agent.backends.claude_sdk_backend - INFO - [claude_sdk_backend.py:125] - Sending message - role: USER, content_length: 23
```

## Error Handling

The SDK provides specific exception handling for common errors:

```python
from common_agent import ClaudeSDKBackend, AgentConfig

config = AgentConfig()

try:
    agent = ClaudeSDKBackend(config)
    response = agent.send_message("Hello")
except ValueError as e:
    print(f"Configuration error: {e}")
except RuntimeError as e:
    print(f"Backend error: {e}")
except Exception as e:
    print(f"Unexpected error: {e}")
```

Common errors:

- `ValueError`: Invalid configuration or empty message
- `RuntimeError`: CLI not found, connection errors, process errors
- `ImportError`: claude-agent-sdk not installed

## Examples

### Code Review Assistant

```python
from common_agent import AgentConfig, ClaudeSDKBackend

config = AgentConfig(
    additional_params={
        "system_prompt": "You are a senior software engineer reviewing code",
        "allowed_tools": ["Read"],
        "permission_mode": "acceptEdits",
        "cwd": "/path/to/project"
    }
)

agent = ClaudeSDKBackend(config)
response = agent.send_message("Review the main.py file for best practices")
print(response.content)
```

### Python Tutor

```bash
common-agent \
    --system-prompt "You are a Python tutor. Explain concepts clearly with examples." \
    --temperature 0.7 \
    --query "Explain Python generators"
```

### Interactive Debugging Session

```bash
common-agent \
    --system-prompt "You are a debugging assistant" \
    --tools Read Write Bash \
    --permission-mode acceptEdits
```

## Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Make your changes with tests
4. Ensure all quality checks pass (`make all` or `pre-commit run --all-files`)
5. Submit a pull request

## License

MIT License - see LICENSE file for details

## Author

Seth (<seth@example.com>)

## Acknowledgments

- Built with [Anthropic's Claude Agent SDK](https://github.com/anthropics/claude-agent-sdk-python)
- Template from [clean-python](https://github.com/lakowske/clean-python)
