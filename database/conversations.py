
"""Database operations for AI Assistant conversations."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from .connection import Database


@dataclass
class Conversation:
    id: int
    title: str
    created_at: datetime
    updated_at: datetime


@dataclass
class ChatMessage:
    id: int
    conversation_id: int
    role: str
    content: str
    created_at: datetime


class ConversationRepository:
    """Stores and retrieves AI conversations and their messages."""

    def __init__(self, database: Database) -> None:
        self.database = database

    # ---------------------------------------------------------- conversations

    def create(self, title: str = "New Chat") -> int:
        title = self._clean_title(title)

        with self.database.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO ai_conversations (title)
                VALUES (%s)
                """,
                (title,),
            )

            return int(cursor.lastrowid)

    def list_all(self) -> list[Conversation]:
        with self.database.cursor(dictionary=True) as cursor:
            cursor.execute(
                """
                SELECT id, title, created_at, updated_at
                FROM ai_conversations
                ORDER BY updated_at DESC, id DESC
                """
            )

            rows = cursor.fetchall()

        return [
            Conversation(**row)
            for row in rows
        ]

    def get(
        self,
        conversation_id: int,
    ) -> Conversation | None:

        with self.database.cursor(dictionary=True) as cursor:
            cursor.execute(
                """
                SELECT id, title, created_at, updated_at
                FROM ai_conversations
                WHERE id = %s
                """,
                (conversation_id,),
            )

            row = cursor.fetchone()

        return Conversation(**row) if row else None

    def exists(
        self,
        conversation_id: int,
    ) -> bool:

        with self.database.cursor() as cursor:
            cursor.execute(
                """
                SELECT 1
                FROM ai_conversations
                WHERE id = %s
                LIMIT 1
                """,
                (conversation_id,),
            )

            return cursor.fetchone() is not None

    def update_title(
        self,
        conversation_id: int,
        title: str,
    ) -> None:

        title = self._clean_title(title)

        with self.database.cursor() as cursor:
            cursor.execute(
                """
                UPDATE ai_conversations
                SET title = %s
                WHERE id = %s
                """,
                (title, conversation_id),
            )

    def delete(
        self,
        conversation_id: int,
    ) -> None:

        with self.database.cursor() as cursor:
            cursor.execute(
                """
                DELETE FROM ai_conversations
                WHERE id = %s
                """,
                (conversation_id,),
            )

    # --------------------------------------------------------------- messages

    def add_message(
        self,
        conversation_id: int,
        role: str,
        content: str,
    ) -> int:

        if role not in ("user", "assistant"):
            raise ValueError(
                "Role must be 'user' or 'assistant'."
            )

        if not isinstance(content, str) or not content.strip():
            raise ValueError(
                "Message content cannot be empty."
            )

        with self.database.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO ai_messages (
                    conversation_id,
                    role,
                    content
                )
                VALUES (%s, %s, %s)
                """,
                (
                    conversation_id,
                    role,
                    content.strip(),
                ),
            )

            return int(cursor.lastrowid)

    def get_messages(
        self,
        conversation_id: int,
    ) -> list[ChatMessage]:

        with self.database.cursor(dictionary=True) as cursor:
            cursor.execute(
                """
                SELECT
                    id,
                    conversation_id,
                    role,
                    content,
                    created_at
                FROM ai_messages
                WHERE conversation_id = %s
                ORDER BY id ASC
                """,
                (conversation_id,),
            )

            rows = cursor.fetchall()

        return [
            ChatMessage(**row)
            for row in rows
        ]

    # --------------------------------------------------------------- helpers

    @staticmethod
    def _clean_title(title: str) -> str:

        if not isinstance(title, str):
            return "New Chat"

        cleaned = " ".join(title.strip().split())

        if not cleaned:
            return "New Chat"

        return cleaned[:200]
