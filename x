from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable, Sequence

from ollama import Client

from agent.classifier.classifier_model import Classification, LEVEL_TO_TEMP


@dataclass
class AgentSession:
    """Mutable per-conversation state."""
    messages: list[dict[str, Any]] = field(default_factory=list)
    # Manual override via /think. If False, the classifier decides per message.
    thinking_mode: bool = False
    max_turns: int = 10
    total_prompt_tokens: int = 0
    total_output_tokens: int = 0


@dataclass
class Agent:
    client: Client
    classifier: Any              # task_classifier_model config
    classifier_prompt: str
    translator: Any              # translator_model config
    translator_prompt: str
    main_model: Any              # agent_model config
    main_prompt: str
    tools: Sequence[Callable[..., Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        self._tool_registry = {fn.__name__: fn for fn in self.tools}

    # ---------- internal helpers ----------

    def _classify(self, text: str) -> Classification:
        resp = self.client.chat(
            model=self.classifier.model_name,
            messages=[
                {"role": "system", "content": self.classifier_prompt},
                {"role": "user", "content": text},
            ],
            format=self.classifier.response_format,
            options=self.classifier.options,
            keep_alive=self.classifier.keep_alive,
        )
        try:
            return Classification.model_validate_json(resp.message.content or "")
        except Exception:
            # Classifier produced something unparseable — safe fallback.
            return Classification(
                reason="fallback: classifier output invalid",
                mode="normal",
                level="balanced",
            )

    def _translate(self, text: str) -> str:
        if not text or not text.strip():
            return ""
        resp = self.client.chat(
            model=self.translator.model_name,
            messages=[
                {"role": "system", "content": self.translator_prompt},
                {"role": "user", "content": text},
            ],
            options=self.translator.options,
            keep_alive=self.translator.keep_alive,
        )
        return (resp.message.content or "").strip()

    def _execute_tool(self, name: str, args: dict[str, Any]) -> str:
        fn = self._tool_registry.get(name)
        if fn is None:
            return f"ERROR: unknown tool {name!r}"
        try:
            return str(fn(**args))
        except Exception as exc:
            return f"ERROR: {type(exc).__name__}: {exc}"

    # ---------- public API ----------

    def run(self, user_input: str, session: AgentSession) -> str:
        # 1. Classify: mode (normal/thinking) + creativity level
        classification = self._classify(user_input)

        # /think forces thinking; otherwise the classifier decides.
        use_thinking = session.thinking_mode or classification.mode == "thinking"

        # 2. Translate input to English only when thinking
        text = user_input
        if use_thinking:
            text = self._translate(user_input)

        # 3. Temperature comes from the creativity level
        temperature = LEVEL_TO_TEMP[classification.level]

        # 4. Seed the system prompt once per session
        if not session.messages:
            session.messages.append(
                {"role": "system", "content": self.main_prompt}
            )
        session.messages.append({"role": "user", "content": text})

        # 5. Main model loop (tools run here when you add them)
        for _ in range(session.max_turns):
            call_options = {**self.main_model.options, "temperature": temperature}

            resp = self.client.chat(
                model=self.main_model.model_name,
                messages=session.messages,
                tools=list(self.tools) or None,
                options=call_options,
                keep_alive=self.main_model.keep_alive,
            )

            session.total_prompt_tokens += resp.prompt_eval_count or 0
            session.total_output_tokens += resp.eval_count or 0

            msg = resp.message
            session.messages.append(msg.model_dump())

            if not msg.tool_calls:
                return msg.content or ""

            for call in msg.tool_calls:
                args = call.function.arguments
                if isinstance(args, str):
                    args = json.loads(args)
                result = self._execute_tool(call.function.name, args)
                session.messages.append({
                    "role": "tool",
                    "tool_name": call.function.name,
                    "content": result[:4000],
                })

        return "[agent] hit max_turns without a final answer"