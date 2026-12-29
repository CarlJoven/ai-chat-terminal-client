# AI Chat Terminal Client

A small command-line client for sending prompts to AI models through [OpenRouter](https://openrouter.ai). The model can read files, write files and run commands on your machine to complete a request.

> [!WARNING]
> Tool calls run immediately, with your user permissions and no confirmation prompt or sandbox. The model can overwrite files and run programs anywhere your account can. Use it in a directory, container or VM where that is acceptable.

## Requirements

- Python 3.15 or later
- [uv](https://docs.astral.sh/uv/)
- An [OpenRouter API key](https://openrouter.ai/keys)

## Setup

From the project root, install the dependencies:

```sh
uv sync
```

Then set your API key for the current terminal session.

PowerShell:

```powershell
$env:OPENROUTER_API_KEY = "your-key"
```

Linux/macOS:

```sh
export OPENROUTER_API_KEY="your-key"
```

## Usage

Pass a prompt with `-p`:

```sh
uv run ai-chat-terminal-client -p "Summarize what pyproject.toml configures"
```

The final answer is printed to standard output. Each run handles one prompt; conversation history is not kept between runs.

## Configuration

Settings are read from environment variables. `.env` files are not loaded automatically.

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `OPENROUTER_API_KEY` | Yes | None | Your OpenRouter API key |
| `OPENROUTER_MODEL` | No | `anthropic/claude-haiku-4.5` | OpenRouter model ID; the model must support tool calling |
| `OPENROUTER_BASE_URL` | No | `https://openrouter.ai/api/v1` | API base URL |

Each model response is limited to 1,000 tokens, set by `MAX_TOKENS` in [app.py](src/ai_chat_terminal_client/app.py).

## How it works

The client sends your prompt along with the tool definitions below. When the model requests tools, the client runs them, adds the results to the conversation and calls the model again. This repeats until the model replies without requesting a tool. If a tool fails, the error is sent back to the model so it can try something else.

| Tool | Action |
| --- | --- |
| `Read` | Returns the contents of a UTF-8 text file |
| `Write` | Creates a file or overwrites an existing one; the parent directory must exist |
| `Bash` | Runs a command in the system shell (`cmd.exe` on Windows, `/bin/sh` elsewhere) and returns its standard output and standard error |

## Limitations

- Commands have no timeout, so one that never exits blocks the client.
- There is no limit on the number of model calls per prompt, so a long tool loop can use up API credits.

## Project structure

```text
src/ai_chat_terminal_client/
├── __init__.py   # Entry point for the ai-chat-terminal-client command
└── app.py        # CLI arguments, tool definitions and the chat loop
```
