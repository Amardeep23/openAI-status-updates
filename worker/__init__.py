"""Worker: pop from queue, handle per source. Add specific handlers (openai, claude, etc.) in this folder."""

from base import BaseWorker
from openai import OpenAIWorker
from claude import ClaudeWorker
from console import ConsoleWorker

REGISTRY = {
    "openai": OpenAIWorker,
    "claude": ClaudeWorker,
    "console": ConsoleWorker,
}

__all__ = ["BaseWorker", "OpenAIWorker", "ClaudeWorker", "ConsoleWorker", "REGISTRY"]
