
"""Right panel: AI Mathematical Assistant and persistent conversations."""

from __future__ import annotations

import logging
import queue
import re
import threading
from tkinter import messagebox
from typing import Callable, Optional

import customtkinter as ctk

from ai import AIExplainer, AIServiceError, CalculationContext
from ai.prompts import KIND_LABELS
from calculator.scientific import FUNCTION_NAMES
from database.connection import DatabaseError
from database.history import HistoryRepository
from database.conversations import ConversationRepository

from . import theme

logger = logging.getLogger(__name__)

ACTIONS = [
    ("Beginner", "beginner"),
    ("Detailed", "detailed"),
    ("Functions", "functions"),
    ("Formulas", "formulas"),
    ("Alternative", "alternative"),
    ("Practice", "practice"),
]

ALL_FUNCTIONS = "All functions"


def functions_in(expression: str) -> list[str]:
    found = {
        name
        for name in re.findall(r"[a-z_]+(?=\s*\()", expression.lower())
        if name in FUNCTION_NAMES
    }

    if "!" in expression:
        found.add("factorial")

    if "\u221a" in expression:
        found.add("sqrt")

    return sorted(found)


def make_title(question: str) -> str:
    """Create a short conversation title from its first question."""

    title = " ".join(question.strip().split())

    if len(title) > 48:
        title = title[:45].rstrip() + "..."

    return title or "New Chat"


class AIPanel(ctk.CTkFrame):

    def __init__(
        self,
        master,
        explainer: AIExplainer,
        repository: HistoryRepository,
        conversations: ConversationRepository,
        notify: Callable[[str, str], None],
        chat_sidebar: Optional[ctk.CTkFrame] = None,
    ) -> None:

        super().__init__(
            master,
            fg_color=theme.PANEL,
            corner_radius=16,
        )

        self.explainer = explainer
        self.repository = repository
        self.conversations = conversations
        self._notify = notify

        self._context: Optional[CalculationContext] = None
        self._calculation_id: Optional[int] = None

        self._active_conversation_id: Optional[int] = None
        self._active_conversation_title: Optional[str] = None

        self._busy = False
        self._queue: queue.Queue = queue.Queue()
        self._action_buttons: list[ctk.CTkButton] = []

        self.chat_sidebar = chat_sidebar
        self.chat_list = None
        self.new_chat_button = None
        self._chat_buttons: list[ctk.CTkButton] = []

        self._build()

        if self.chat_sidebar is not None:
            self._build_chat_sidebar()
            self.refresh_conversations()

    # ----------------------------------------------------------------- build

    def _build(self) -> None:

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(4, weight=1)

        header = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )

        header.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=18,
            pady=(18, 4),
        )

        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text="AI Math Assistant",
            font=theme.font(19, "bold"),
            text_color=theme.TEXT,
        ).grid(
            row=0,
            column=0,
            sticky="w",
        )

        ctk.CTkLabel(
            header,
            text="Your personal mathematical learning assistant",
            font=theme.font(11),
            text_color=theme.TEXT_MUTED,
        ).grid(
            row=1,
            column=0,
            sticky="w",
            pady=(3, 0),
        )

        context_frame = ctk.CTkFrame(
            self,
            fg_color=theme.ENTRY_BG,
            corner_radius=12,
            border_width=1,
            border_color=theme.BORDER,
        )

        context_frame.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=18,
            pady=(8, 10),
        )

        context_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            context_frame,
            text="CURRENT CONTEXT",
            font=theme.font(10, "bold"),
            text_color=theme.TEXT_MUTED,
        ).grid(
            row=0,
            column=0,
            sticky="w",
            padx=12,
            pady=(9, 2),
        )

        self.target_label = ctk.CTkLabel(
            context_frame,
            text="Calculate something, or press Explain on a history entry.",
            font=theme.font(12),
            text_color=theme.TEXT,
            anchor="w",
            justify="left",
            wraplength=320,
        )

        self.target_label.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=12,
            pady=(0, 10),
        )

        # Explanation actions
        actions_frame = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )

        actions_frame.grid(
            row=2,
            column=0,
            sticky="ew",
            padx=15,
            pady=(0, 5),
        )

        actions_frame.grid_columnconfigure(
            (0, 1, 2),
            weight=1,
            uniform="ai",
        )

        for index, (label, kind) in enumerate(ACTIONS):

            button = ctk.CTkButton(
                actions_frame,
                text=label,
                height=34,
                fg_color=theme.FUNCTION,
                hover_color=theme.ACCENT_HOVER,
                text_color=theme.TEXT,
                corner_radius=10,
                font=theme.font(12, "bold"),
                command=lambda k=kind: self.request(k),
            )

            button.grid(
                row=index // 3,
                column=index % 3,
                padx=3,
                pady=3,
                sticky="ew",
            )

            self._action_buttons.append(button)

        # Function filter and saved explanations
        options = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )

        options.grid(
            row=3,
            column=0,
            sticky="ew",
            padx=18,
            pady=(3, 7),
        )

        options.grid_columnconfigure(0, weight=1)

        self.function_var = ctk.StringVar(
            value=ALL_FUNCTIONS,
        )

        self.function_menu = ctk.CTkOptionMenu(
            options,
            values=[ALL_FUNCTIONS],
            variable=self.function_var,
            height=34,
            fg_color=theme.BUTTON,
            button_color=theme.BUTTON_HOVER,
            button_hover_color=theme.ACCENT_HOVER,
            text_color=theme.TEXT,
            font=theme.font(12),
            corner_radius=10,
        )

        self.function_menu.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=(0, 8),
        )

        self.saved_button = ctk.CTkButton(
            options,
            text="Saved",
            width=76,
            height=34,
            fg_color=theme.BUTTON,
            hover_color=theme.BUTTON_HOVER,
            text_color=theme.TEXT,
            font=theme.font(12, "bold"),
            corner_radius=10,
            command=self.show_saved,
        )

        self.saved_button.grid(
            row=0,
            column=1,
        )

        # AI response and conversation area
        self.output = ctk.CTkTextbox(
            self,
            wrap="word",
            font=theme.font(13),
            fg_color=theme.ENTRY_BG,
            text_color=theme.TEXT,
            border_width=1,
            border_color=theme.BORDER,
            corner_radius=14,
        )

        self.output.grid(
            row=4,
            column=0,
            sticky="nsew",
            padx=18,
            pady=(0, 8),
        )

        self._set_text(
            "Welcome to CalcX AI Assistant!\n\n"
            "I can help you understand mathematical calculations, "
            "functions, formulas and concepts.\n\n"
            "Calculate something or ask me a question to get started.\n"
        )

        # AI processing indicator
        self.progress = ctk.CTkProgressBar(
            self,
            mode="indeterminate",
            height=6,
            progress_color=theme.ACCENT,
        )

        self.progress.grid(
            row=5,
            column=0,
            sticky="ew",
            padx=18,
            pady=(0, 4),
        )

        self.progress.grid_remove()

        # Follow-up message input
        follow = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )

        follow.grid(
            row=6,
            column=0,
            sticky="ew",
            padx=18,
            pady=(5, 18),
        )

        follow.grid_columnconfigure(0, weight=1)

        self.followup_entry = ctk.CTkEntry(
            follow,
            placeholder_text="Ask a follow-up question...",
            height=42,
            font=theme.font(13),
            fg_color=theme.ENTRY_BG,
            border_color=theme.BORDER,
            text_color=theme.TEXT,
            corner_radius=12,
        )

        self.followup_entry.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=(0, 8),
        )

        self.followup_entry.bind(
            "<Return>",
            lambda _e: self.send_followup(),
        )

        self.send_button = ctk.CTkButton(
            follow,
            text="Send",
            width=76,
            height=42,
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_HOVER,
            text_color="#FFFFFF",
            corner_radius=12,
            font=theme.font(12, "bold"),
            command=self.send_followup,
        )

        self.send_button.grid(
            row=0,
            column=1,
        )

    # ------------------------------------------------------- chat sidebar

    def _build_chat_sidebar(self) -> None:

        """Build the separate conversation-history sidebar."""

        for widget in self.chat_sidebar.winfo_children():
            widget.destroy()

        self.chat_sidebar.grid_columnconfigure(0, weight=1)
        self.chat_sidebar.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(
            self.chat_sidebar,
            text="Chat History",
            font=theme.font(18, "bold"),
            text_color=theme.TEXT,
        ).grid(
            row=0,
            column=0,
            sticky="w",
            padx=14,
            pady=(16, 10),
        )

        self.new_chat_button = ctk.CTkButton(
            self.chat_sidebar,
            text="+ New Chat",
            height=36,
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_HOVER,
            text_color="#FFFFFF",
            corner_radius=9,
            command=self.new_chat,
        )

        self.new_chat_button.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=12,
            pady=(0, 10),
        )

        self.chat_list = ctk.CTkScrollableFrame(
            self.chat_sidebar,
            fg_color="transparent",
            corner_radius=8,
        )

        self.chat_list.grid(
            row=2,
            column=0,
            sticky="nsew",
            padx=8,
            pady=(0, 10),
        )

        self.chat_list.grid_columnconfigure(0, weight=1)

    def refresh_conversations(self) -> None:

        if self.chat_list is None:
            return

        for widget in self.chat_list.winfo_children():
            widget.destroy()

        self._chat_buttons.clear()

        try:
            conversations = self.conversations.list_all()

        except DatabaseError as exc:
            self._notify(
                f"Could not load conversations: {exc}",
                "error",
            )
            return

        if not conversations:
            ctk.CTkLabel(
                self.chat_list,
                text="No conversations yet.",
                font=theme.font(12),
                text_color=theme.TEXT_MUTED,
                wraplength=180,
            ).grid(
                row=0,
                column=0,
                sticky="w",
                padx=8,
                pady=12,
            )
            return

        for index, conversation in enumerate(conversations):

            row = ctk.CTkFrame(
                self.chat_list,
                fg_color="transparent",
            )

            row.grid(
                row=index,
                column=0,
                sticky="ew",
                padx=2,
                pady=3,
            )

            row.grid_columnconfigure(0, weight=1)

            selected = (
                conversation.id == self._active_conversation_id
            )

            title_button = ctk.CTkButton(
                row,
                text=conversation.title,
                anchor="w",
                height=34,
                fg_color=theme.BUTTON if selected else "transparent",
                hover_color=theme.BUTTON_HOVER,
                text_color=theme.TEXT,
                corner_radius=8,
                font=theme.font(12),
                command=lambda cid=conversation.id: self.open_conversation(cid),
            )

            title_button.grid(
                row=0,
                column=0,
                sticky="ew",
                padx=(0, 4),
            )

            delete_button = ctk.CTkButton(
                row,
                text="×",
                width=30,
                height=30,
                fg_color="transparent",
                hover_color=theme.BUTTON_HOVER,
                text_color=theme.TEXT_MUTED,
                corner_radius=8,
                font=theme.font(16),
                command=lambda cid=conversation.id: self.delete_conversation(cid),
            )

            delete_button.grid(
                row=0,
                column=1,
            )

            self._chat_buttons.extend(
                [title_button, delete_button]
            )

    # ------------------------------------------------------------- new chat

    def new_chat(self) -> None:

        if self._busy:
            self._notify(
                "Please wait for the current AI response to finish.",
                "info",
            )
            return

        try:
            conversation_id = self.conversations.create()

            conversation = self.conversations.get(conversation_id)

            if conversation is None:
                raise DatabaseError(
                    "The new conversation could not be retrieved."
                )

        except DatabaseError as exc:
            self._notify(
                f"Could not create a new chat: {exc}",
                "error",
            )
            return

        self._active_conversation_id = conversation_id
        self._active_conversation_title = conversation.title

        self._context = None
        self._calculation_id = None

        self.explainer.reset()

        self.target_label.configure(
            text="New conversation",
        )

        self.function_menu.configure(
            values=[ALL_FUNCTIONS],
        )

        self.function_var.set(ALL_FUNCTIONS)

        self._set_text(
            "New Chat\n"
            "Ask me a question to get started.\n"
        )

        self.refresh_conversations()

        self._notify(
            "New chat created.",
            "success",
        )

    # ---------------------------------------------------------- open chat

    def open_conversation(self, conversation_id: int) -> None:

        if self._busy:
            self._notify(
                "Please wait for the current AI response to finish.",
                "info",
            )
            return

        try:
            conversation = self.conversations.get(conversation_id)

            if conversation is None:
                self._notify(
                    "This conversation could not be found.",
                    "error",
                )
                self.refresh_conversations()
                return

            messages = self.conversations.get_messages(
                conversation_id,
            )

        except DatabaseError as exc:
            self._notify(
                f"Could not open conversation: {exc}",
                "error",
            )
            return

        self._active_conversation_id = conversation.id
        self._active_conversation_title = conversation.title

        self._context = None
        self._calculation_id = None

        self.explainer.load_history(
            [
                {
                    "role": message.role,
                    "content": message.content,
                }
                for message in messages
            ]
        )

        self.target_label.configure(
            text=f"Conversation: {conversation.title}",
        )

        self.function_menu.configure(
            values=[ALL_FUNCTIONS],
        )

        self.function_var.set(ALL_FUNCTIONS)

        if not messages:
            self._set_text(
                f"{conversation.title}\n"
                "Ask me a question to continue this conversation.\n"
            )

        else:
            parts = []

            for message in messages:
                speaker = (
                    "You"
                    if message.role == "user"
                    else "Assistant"
                )

                parts.append(
                    f"{speaker}:\n{message.content}\n"
                )

            self._set_text(
                "\n".join(parts)
            )

        self.refresh_conversations()

        self._notify(
            "Conversation loaded.",
            "success",
        )

    # --------------------------------------------------------- delete chat

    def delete_conversation(self, conversation_id: int) -> None:

        if self._busy:
            self._notify(
                "Please wait for the current AI response to finish.",
                "info",
            )
            return

        confirmed = messagebox.askyesno(
            "Delete conversation",
            "Are you sure you want to permanently delete this conversation?",
            parent=self.winfo_toplevel(),
        )

        if not confirmed:
            return

        try:
            self.conversations.delete(conversation_id)

        except DatabaseError as exc:
            self._notify(
                f"Could not delete conversation: {exc}",
                "error",
            )
            return

        if conversation_id == self._active_conversation_id:

            self._active_conversation_id = None
            self._active_conversation_title = None

            self._context = None
            self._calculation_id = None

            self.explainer.reset()

            self.target_label.configure(
                text="Start a new conversation or select a calculation.",
            )

            self._set_text(
                "This conversation was deleted.\n"
                "Start a new chat to continue.\n"
            )

        self.refresh_conversations()

        self._notify(
            "Conversation deleted.",
            "success",
        )

    # ------------------------------------------------------- save messages

    def _ensure_conversation(self, question: str) -> int:

        """Create a conversation if necessary and save the user's message."""

        title = make_title(question)

        if self._active_conversation_id is None:

            conversation_id = self.conversations.create(
                title=title,
            )

            conversation = self.conversations.get(conversation_id)

            if conversation is None:
                raise DatabaseError(
                    "The new conversation could not be retrieved."
                )

            self._active_conversation_id = conversation_id
            self._active_conversation_title = conversation.title

        elif self._active_conversation_title == "New Chat":

            self.conversations.update_title(
                self._active_conversation_id,
                title,
            )

            self._active_conversation_title = title

        self.conversations.add_message(
            self._active_conversation_id,
            "user",
            question,
        )

        self.refresh_conversations()

        self.target_label.configure(
            text=f"Conversation: {self._active_conversation_title}",
        )

        return self._active_conversation_id

    def _save_chat_reply(
        self,
        conversation_id: int,
        text: str,
    ) -> None:

        try:
            self.conversations.add_message(
                conversation_id,
                "assistant",
                text,
            )

        except DatabaseError as exc:
            self._notify(
                f"AI reply could not be saved: {exc}",
                "error",
            )

        self._append(
            f"\nAssistant:\n{text}\n"
        )

    # ------------------------------------------------------------ text output

    def _set_text(self, text: str) -> None:

        self.output.configure(state="normal")

        self.output.delete(
            "1.0",
            "end",
        )

        self.output.insert(
            "1.0",
            text,
        )

        self.output.configure(state="disabled")

    def _append(self, text: str) -> None:

        self.output.configure(state="normal")

        self.output.insert(
            "end",
            text,
        )

        self.output.configure(state="disabled")
        self.output.see("end")

    # ----------------------------------------------------------------- target

    def set_target(
        self,
        context: CalculationContext,
        calculation_id: Optional[int],
    ) -> None:

        self._context = context
        self._calculation_id = calculation_id

        self.explainer.reset()

        if self._active_conversation_id is not None:
            try:
                messages = self.conversations.get_messages(
                    self._active_conversation_id,
                )

                self.explainer.load_history(
                    [
                        {
                            "role": message.role,
                            "content": message.content,
                        }
                        for message in messages
                    ]
                )

            except DatabaseError as exc:
                self._notify(
                    f"Could not restore chat context: {exc}",
                    "error",
                )

        if context.error:
            summary = (
                f"Error in: {context.expression}\n"
                f"{context.error}"
            )
        else:
            summary = (
                f"{context.expression} = {context.result}   "
                f"({context.angle_mode})"
            )

        self.target_label.configure(
            text=summary,
        )

        names = functions_in(context.expression)

        self.function_menu.configure(
            values=[ALL_FUNCTIONS, *names],
        )

        self.function_var.set(ALL_FUNCTIONS)

        self._set_text(
            "Choose an explanation type above, or ask a question below.\n"
        )

    # --------------------------------------------------------------- requests

    def request(self, kind: str) -> None:

        if not self._ready():
            return

        context = self._context
        calculation_id = self._calculation_id

        function_name = (
            None
            if self.function_var.get() == ALL_FUNCTIONS
            else self.function_var.get()
        )

        effective_kind = "error" if context.error else kind
        label = KIND_LABELS[effective_kind]

        # Save the explanation request in the active conversation.
        if context.error:
            question = (
                f"Explain this calculation error using {label} style: "
                f"{context.expression}. Error: {context.error}"
            )
        else:
            question = (
                f"Explain this calculation using {label} style: "
                f"{context.expression} = {context.result} "
                f"({context.angle_mode} mode)."
            )

        if function_name:
            question += f" Focus on the {function_name} function."

        try:
            conversation_id = self._ensure_conversation(question)

        except DatabaseError as exc:
            self._notify(
                f"Could not save explanation request: {exc}",
                "error",
            )
            return

        self._set_text(
            f"You:\n{question}\n\n"
            f"{label}\n{'-' * 28}\n"
        )

        self._run_async(
            lambda: self.explainer.explain(
                context,
                effective_kind,
                function_name,
            ),
            lambda text: self._show_explanation(
                text,
                context,
                calculation_id,
                effective_kind,
                conversation_id,
            ),
        )

    # ---------------------------------------------------------- follow-ups

    def send_followup(self) -> None:

        question = self.followup_entry.get().strip()

        if not question or self._busy:
            return

        context = self._context

        try:
            conversation_id = self._ensure_conversation(
                question,
            )

        except DatabaseError as exc:
            self._notify(
                f"Could not save your message: {exc}",
                "error",
            )
            return

        self.followup_entry.delete(
            0,
            "end",
        )

        self._append(
            f"\nYou:\n{question}\n"
        )

        if context is None:

            self._run_async(
                lambda: self.explainer.ask_general(question),
                lambda text: self._save_chat_reply(
                    conversation_id,
                    text,
                ),
            )

        else:

            self._run_async(
                lambda: self.explainer.ask_followup(
                    context,
                    question,
                ),
                lambda text: self._save_chat_reply(
                    conversation_id,
                    text,
                ),
            )

    def _ready(self) -> bool:

        if self._busy:
            return False

        if self._context is None:
            self._notify(
                "Calculate something or choose a history entry first.",
                "info",
            )
            return False

        return True

    # ------------------------------------------------------ show explanation

    def _show_explanation(
        self,
        text: str,
        context: CalculationContext,
        calculation_id: Optional[int],
        kind: str,
        conversation_id: int,
    ) -> None:

        # Save the AI explanation as an assistant chat message.
        self._save_chat_reply(
            conversation_id,
            text,
        )

        # Preserve the existing calculation explanation storage.
        if calculation_id is not None:

            try:
                self.repository.add_explanation(
                    calculation_id,
                    text,
                    kind,
                )

            except DatabaseError as exc:
                self._notify(
                    f"Explanation not saved: {exc}",
                    "error",
                )

        if context.result is not None:
            self._append(
                f"\n\u2714 Verified by CalcX engine: {context.result}\n"
            )

    # ---------------------------------------------------------- saved items

    def show_saved(self) -> None:

        if self._calculation_id is None:
            self._notify(
                "No saved calculation selected.",
                "info",
            )
            return

        try:
            items = self.repository.get_explanations(
                self._calculation_id,
            )

        except DatabaseError as exc:
            self._notify(
                f"Could not load explanations: {exc}",
                "error",
            )
            return

        if not items:
            self._set_text(
                "No saved explanations for this calculation yet.\n"
            )
            return

        parts = []

        for item in items:

            label = KIND_LABELS.get(
                item.explanation_type,
                item.explanation_type,
            )

            parts.append(
                f"{label} ({item.created_at:%d %b %Y %H:%M})\n"
                f"{'-' * 28}\n"
                f"{item.explanation}\n"
            )

        self._set_text(
            "\n".join(parts)
        )

    # ------------------------------------------------------- background work

    def _set_busy(self, busy: bool) -> None:

        self._busy = busy

        state = "disabled" if busy else "normal"

        for button in (
            *self._action_buttons,
            self.send_button,
        ):
            button.configure(
                state=state,
            )

        if self.new_chat_button is not None:
            self.new_chat_button.configure(
                state=state,
            )

        for button in self._chat_buttons:
            button.configure(
                state=state,
            )

        if busy:
            self.progress.grid()
            self.progress.start()

        else:
            self.progress.stop()
            self.progress.grid_remove()

    def _run_async(
        self,
        work: Callable[[], str],
        on_success: Callable[[str], None],
    ) -> None:

        """Run the slow AI call in a thread; update UI on the main thread."""

        self._set_busy(True)

        def runner() -> None:

            try:
                result = work()

            except AIServiceError as exc:
                self._queue.put(
                    (False, str(exc), None)
                )

            except Exception:  # noqa: BLE001
                logger.exception(
                    "Unexpected AI error"
                )

                self._queue.put(
                    (False, "Unexpected AI error. Please try again.", None)
                )

            else:
                self._queue.put(
                    (True, result, on_success)
                )

        threading.Thread(
            target=runner,
            daemon=True,
        ).start()

        self.after(
            100,
            self._poll,
        )

    def _poll(self) -> None:

        try:
            ok, payload, handler = self._queue.get_nowait()

        except queue.Empty:
            self.after(
                100,
                self._poll,
            )
            return

        self._set_busy(False)

        if ok:
            handler(payload)

        else:
            self._append(
                f"\n\u26a0 {payload}\n"
            )

            self._notify(
                payload,
                "error",
            )
