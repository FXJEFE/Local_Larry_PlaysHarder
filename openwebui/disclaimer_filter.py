"""
title: Disclaimer
author: local
version: 0.2
description: Appends a disclaimer to the end of every finished reply.
"""

from pydantic import BaseModel, Field


class Filter:
    class Valves(BaseModel):
        disclaimer: str = Field(
            default="\n\n---\n*Local model. Verify before acting.*",
            description="Text appended to the finished reply.",
        )

    def __init__(self):
        # No self.toggle here: a toggleable filter only runs in chats where the
        # user has switched it on, and this one should always run.
        self.valves = self.Valves()

    def _append(self, text: str) -> str:
        note = self.valves.disclaimer
        return text if text.endswith(note) else text + note

    async def outlet(self, body: dict) -> dict:
        # Only the newest reply; earlier ones were handled when they finished.
        for message in reversed(body.get("messages") or []):
            if message.get("role") == "assistant":
                break
        else:
            return body

        content = message.get("content")
        if isinstance(content, str) and content:
            message["content"] = self._append(content)

        # The chat renders from `output`, so edit it too. A reply that used
        # tools has several text parts; only the last one gets the note.
        parts = [
            part
            for item in message.get("output") or []
            if item.get("type") == "message"
            for part in item.get("content") or []
            if part.get("type") == "output_text" and part.get("text")
        ]
        if parts:
            parts[-1]["text"] = self._append(parts[-1]["text"])

        return body
