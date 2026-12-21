from agent.classifier.classifier_model import Classification, LEVEL_TO_TEMP
from agent.summarizer.summarizer import SessionSummary
from datetime import datetime
from typing import Literal
from ollama import Client
from pathlib import Path
import json


class Agent_data:
    def __init__(self, Classifier_model, Translator_model,
                 Agent_model, max_turns, client, tool_list,
                 machine_data, summarizer_soul, summarizer_history_dir):
        self.Classifier_model: tuple[str, str, dict, str | int]      = Classifier_model
        self.Translator_model: tuple[str, str, dict, str | int]      = Translator_model
        self.Agent_model:      tuple[str, str, list, dict, str | int] = Agent_model
        self.tool_list: tuple = tool_list
        self.max_turns: int = max_turns
        self.client: Client = client
        self.machine_data = machine_data
        self.summarizer_soul = summarizer_soul
        self.summarizer_history_dir = summarizer_history_dir


class Agent():
    def __init__(self, data: Agent_data):
        self._tool_registry = {fn.__name__: fn for fn in data.tool_list}
        self.Classifier_model = data.Classifier_model
        self.Translator_model = data.Translator_model
        self.Agent_model = data.Agent_model
        self.max_turns = data.max_turns
        self.tool_list = data.tool_list
        self.client = data.client
        self.summarizer_soul = data.summarizer_soul
        self.summarizer_history_dir = data.summarizer_history_dir
        self.agn_hist = self._validate_history(
            list(data.Agent_model[2]),
            data.Agent_model[1]
        )

    @staticmethod
    def _validate_history(history: list, system_prompt: str) -> list:
        if not any(m.get("role") == "system" for m in history):
            history.insert(0, {"role": "system", "content": system_prompt})
        return history

    @staticmethod
    def _looks_english(text: str) -> bool:
        if not text:
            return False
        ascii_ratio = sum(1 for c in text if ord(c) < 128) / len(text)
        if ascii_ratio < 0.9:
            return False
        lowered = text.lower()
        hits = sum(w in lowered for w in (" the ", " is ", " are ", " you ", " my ", " i ", " to ", " of ", " and ", " a "))
        return hits >= 2

    def save_history(self, model: Literal["agent"], history_file_addr: str | Path) -> None:
        if model == "agent":
            history = self.agn_hist
        else:
            raise ValueError(f"unknown model: {model}")

        lines = []
        for m in history:
            if m.get("role") == "system":
                continue
            clean = {k: v for k, v in m.items() if k != "thinking" and v is not None}
            lines.append(json.dumps(clean, ensure_ascii=False))

        path = Path(history_file_addr)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def _classify(self, text: str) -> Classification:
        messages = [
            {"role": "system", "content": self.Classifier_model[1]},
            {"role": "user", "content": text},
        ]
        cls_model = self.client.chat(
            messages=messages,
            model=self.Classifier_model[0],
            options=self.Classifier_model[2],       # was [3] — options is now index 2
            keep_alive=self.Classifier_model[3],    # was [4] — keep_alive is now index 3
            format=Classification.model_json_schema(),
        )
        raw = cls_model.message.content or ""
        try:
            return Classification.model_validate_json(raw)
        except Exception:
            return Classification(
                reason="fallback: classifier output invalid",
                mode="normal",
                level="balanced",
            )

    def _translate(self, text: str) -> str:
        if not text or not text.strip():
            return ""
        messages = [
            {"role": "system", "content": self.Translator_model[1]},
            {"role": "user", "content": text},
        ]
        trn_model = self.client.chat(
            messages=messages,
            model=self.Translator_model[0],
            options=self.Translator_model[2],       # was [3]
            keep_alive=self.Translator_model[3],    # was [4]
        )
        output = (trn_model.message.content or "").strip()
        return output                               # no trn_hist append

    def _summarize(self, turns: list[dict]) -> SessionSummary:
        text = "\n\n".join(
            f"{t['role'].upper()}: {t.get('content', '')}"
            for t in turns
            if t.get("content")
        )
        if not text.strip():
            return SessionSummary(
                summary="empty session",
                files_touched=[], tools_used=[], unresolved=[], user_prefs=[],
            )

        try:
            resp = self.client.chat(
                model=self.Translator_model[0],
                messages=[
                    {"role": "system", "content": self.summarizer_soul},
                    {"role": "user", "content": f"CONVERSATION:\n\n{text}"},
                ],
                format=SessionSummary.model_json_schema(),
                options=self.Translator_model[2],       # was [3]
                keep_alive=self.Translator_model[3],    # was [4]
            )
            return SessionSummary.model_validate_json(resp.message.content or "")
        except Exception:
            return SessionSummary(
                summary="summary unavailable",
                files_touched=[], tools_used=[], unresolved=[], user_prefs=[],
            )

    def save_session_summary(self) -> Path:
        turns = []
        for m in self.agn_hist:
            role = m.get("role")
            if role not in ("user", "assistant"):
                continue
            content = m.get("content") or ""
            tc = m.get("tool_calls")
            if tc:
                names = []
                for c in tc:
                    fn = c.get("function") if isinstance(c, dict) else getattr(c, "function", None)
                    if fn:
                        name = fn.get("name") if isinstance(fn, dict) else getattr(fn, "name", None)
                        if name:
                            names.append(name)
                if names:
                    content = (content + f"\n[called tools: {', '.join(names)}]").strip()
            if content:
                turns.append({"role": role, "content": content})

        summary = self._summarize(turns)

        self.summarizer_history_dir.mkdir(parents=True, exist_ok=True)
        sid = datetime.now().strftime("%Y-%m-%dT%H-%M-%S")
        path = self.summarizer_history_dir / f"{sid}.json"
        path.write_text(summary.model_dump_json(indent=2), encoding="utf-8")
        return path

    def run(self, user_input: str, on_chunk=None, on_status=None) -> str:
        force_think   = "/think"   in user_input
        force_nothink = "/nothink" in user_input
        if force_think or force_nothink:
            user_input = (user_input
                          .replace("/think", "")
                          .replace("/nothink", "")
                          .strip())

        if on_status:
            on_status("classifying")
        classification = self._classify(user_input)

        if force_think:
            use_thinking = True
        elif force_nothink:
            use_thinking = False
        else:
            use_thinking = classification.mode == "thinking"

        text = user_input
        if use_thinking and not self._looks_english(text):
            if on_status:
                on_status("translating")
            text = self._translate(user_input)

        temperature = LEVEL_TO_TEMP[classification.level]
        agent_options = {**self.Agent_model[3], "temperature": temperature}
        self.agn_hist.append({"role": "user", "content": text})

        TURN_TOOL_BUDGET = 8000
        turn_tool_chars = 0

        # Generation management
        MAX_CONTINUATIONS = 2
        continuation_count = 0
        response_parts = []

        for _ in range(self.max_turns):
            if on_status:
                on_status("thinking")

            accumulated_content = ""
            accumulated_thinking = ""
            accumulated_tool_calls = []
            done_reason = None

            if on_chunk is not None:
                stream = self.client.chat(
                    messages=self.agn_hist,
                    model=self.Agent_model[0],
                    options=agent_options,
                    keep_alive=self.Agent_model[4],
                    think=use_thinking,
                    tools=self.tool_list,
                    stream=True,
                )
                for chunk in stream:
                    if chunk.message.thinking:
                        accumulated_thinking += chunk.message.thinking

                    if chunk.message.content:
                        accumulated_content += chunk.message.content
                        on_chunk(chunk.message.content)

                    if chunk.message.tool_calls:
                        accumulated_tool_calls.extend(chunk.message.tool_calls)

                    if chunk.done:
                        done_reason = chunk.done_reason

                        print(
                            f"\n[DEBUG] Prompt tokens: {chunk.prompt_eval_count}"
                        )

                        print(
                            f"[DEBUG] Generated tokens: {chunk.eval_count}"
                        )

                        print(
                            f"[DEBUG] Finish reason: {done_reason}"
                        )
            else:
                agn_model = self.client.chat(
                    messages=self.agn_hist,
                    model=self.Agent_model[0],
                    options=agent_options,
                    keep_alive=self.Agent_model[4],
                    think=use_thinking,
                    tools=self.tool_list,
                )
                msg = agn_model.message
                done_reason = agn_model.done_reason
                accumulated_content = msg.content or ""
                accumulated_thinking = msg.thinking or ""
                accumulated_tool_calls = list(msg.tool_calls or [])

            # Fallback: model put its answer only in thinking → promote
            if (not accumulated_content.strip()
                    and accumulated_thinking.strip()
                    and not accumulated_tool_calls):
                accumulated_content = accumulated_thinking.strip()
                if on_chunk is not None:
                    on_chunk(accumulated_content)
                accumulated_thinking = ""

            # Build history entry
            if accumulated_content or accumulated_thinking or accumulated_tool_calls:
                msg_dict = {"role": "assistant", "content": accumulated_content}
                if accumulated_thinking:
                    msg_dict["thinking"] = accumulated_thinking
                if accumulated_tool_calls:
                    msg_dict["tool_calls"] = [
                        c.model_dump() if hasattr(c, "model_dump") else c
                        for c in accumulated_tool_calls
                    ]
                self.agn_hist.append(msg_dict)

            # Collect generated response
            if accumulated_content:
                response_parts.append(accumulated_content)

            # Check if generation stopped because of token limit
            if not accumulated_tool_calls:

                if done_reason == "length":

                    if continuation_count < MAX_CONTINUATIONS:

                        continuation_count += 1

                        if on_status:
                            on_status(
                                f"continuing response ({continuation_count}/{MAX_CONTINUATIONS})"
                            )

                        self.agn_hist.append({
                            "role": "user",
                            "content": (
                                "Your previous response was interrupted because "
                                "the generation limit was reached. Continue exactly "
                                "where you stopped. Do not repeat previous content. "
                                "Complete the unfinished task."
                            )
                        })

                        continue

                    return "".join(response_parts)

                return "".join(response_parts)

            for call in accumulated_tool_calls:
                name = call.function.name
                if on_status:
                    on_status(name)     # e.g. "search_dir" → 🔧 search_dir... 0.4s

                args = call.function.arguments or {}
                if isinstance(args, str):
                    args = json.loads(args)

                fn = self._tool_registry.get(name)
                if fn is None:
                    result = f"ERROR: unknown tool {name!r}"
                else:
                    try:
                        result = fn(**args)
                    except Exception as exc:
                        result = f"ERROR: {type(exc).__name__}: {exc}"

                result_str = str(result)
                if len(result_str) > 4000:
                    result_str = result_str[:4000] + f"\n[... truncated {len(result_str) - 4000} chars]"

                if turn_tool_chars + len(result_str) > TURN_TOOL_BUDGET:
                    self.agn_hist.append({
                        "role": "tool",
                        "tool_name": name,
                        "content": (
                            f"[TOOL RESULT OMITTED — turn budget exceeded. "
                            f"{turn_tool_chars} chars of tool results are already in context. "
                            f"Answer with what you already have.]"
                        ),
                    })
                else:
                    turn_tool_chars += len(result_str)
                    self.agn_hist.append({"role": "tool", "tool_name": name, "content": result_str})

        return "[agent] hit max_turns without a final answer"
