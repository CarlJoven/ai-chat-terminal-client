import argparse
import os
import json
import subprocess

from pathlib import Path
from openai import OpenAI
from typing import Any

# Populate the env variable below and will be available until the terminal closes
# Windows
# $env:OPENROUTER_API_KEY = ...
# Linux/Macos
# export OPENROUTER_API_KEY = ...
# To run your program locally, set OPENROUTER_API_KEY to your own OpenRouter key.
API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")

# Set to anthropic/claude-haiku-4.5 by default. However, you can set it to any model.
MODEL = os.getenv("OPENROUTER_MODEL", default="anthropic/claude-haiku-4.5")

MAX_TOKENS = 1000

# The shell that subprocess uses when shell=True
SHELL_NAME = "cmd.exe" if os.name == "nt" else "/bin/sh"

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "Read",
            "description": "Read and return the contents of a file",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "The path to the file to read",
                    }
                },
                "required": ["file_path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "Write",
            "description": "Write content to a file",
            "parameters": {
                "type": "object",
                "required": ["file_path", "content"],
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "The path of the file to write to"
                    },
                    "content": {
                        "type": "string",
                        "description": "The content to write to the file"
                    }
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "Bash",
            "description": f"Execute a command in the system shell ({SHELL_NAME}) and return its output",
            "parameters": {
                "type": "object",
                "required": ["command"],
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "The command to execute"
                    }
                }
            }
        }
    }
] 

def run() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set. Set it to your own OpenRouter API key.")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)
    messages = [{"role": "user", "content": args.p}]

    while True:
        chat = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            max_tokens=MAX_TOKENS,
            # Use for modern standard api calls
            # max_completion_tokens=100
            tools=TOOLS
        )

        if not chat.choices or len(chat.choices) == 0:
            raise RuntimeError("no choices in response")

        response = chat.choices[0].message
        tool_calls = response.tool_calls
        response_dict = {
            "role": response.role,
            "content": response.content,
            "tool_calls": response.tool_calls
        }

        messages.append(response_dict)

        if not tool_calls:
            print(response.content)
            break

        for tool_call in tool_calls:
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": _runTool(tool_call.function.name, tool_call.function.arguments)
            })

def _runTool(name: str, arguments: str) -> str:
    """Run a tool and return its result. Failures are returned as text so the model can recover."""
    try:
        args = json.loads(arguments)

        match name.lower():
            case "read":
                return _readFile(args["file_path"])
            case "write":
                return _writeToFile(args["file_path"], args["content"])
            case "bash":
                return _executeCommand(args["command"])
            case _:
                return f"Error: unknown tool '{name}'"
    except Exception as e:
        return f"Error: {type(e).__name__}: {e}"

def _readFile(file_path: str) -> str:
    return Path(file_path).resolve().read_text(encoding="utf-8")

def _writeToFile(file_path: str, content: str) -> str:
    abs_path = Path(file_path).resolve()

    with open(abs_path, "w", encoding="utf-8") as file:
        file.write(content)

    return f"Successfully wrote to {abs_path}"

def _executeCommand(command: str) -> str:
    result = subprocess.run(
        command,
        shell=True,           # Supports pipes, redirects, quoting and shell built-ins
        capture_output=True,  # Captures stdout and stderr instead of printing to terminal
        text=True,            # Returns output as strings (str) rather than bytes
        errors="replace"      # Undecodable output should not fail the command
    )

    output = result.stdout + result.stderr

    if result.returncode != 0:
        output += f"\n[Command failed with exit code {result.returncode}]"

    return output
