from agent.classifier.classifier_model import Classification, LEVEL_TO_TEMP
from typing import Literal
from ollama import Client
from pathlib import Path
import json

class Agent_data:
    def __init__(self, Classifier_model, Translator_model,
                 Agent_model, max_turns, client, tool_list,
                 machine_data):
        self.Classifier_model:tuple[str, str, list, dict, str|int] = Classifier_model
        self.Translator_model:tuple[str, str, list, dict, str|int] = Translator_model
        self.Agent_model:tuple[str, str, list, dict, str|int]      = Agent_model
        self.tool_list:tuple = tool_list
        self.max_turns:int = max_turns
        self.client:Client= client
        self.machine_data = machine_data

class Agent():
    def __init__(self, data:Agent_data):
        self.Classifier_model = data.Classifier_model
        self.Translator_model = data.Translator_model
        self.Agent_model = data.Agent_model
        self.max_turns = data.max_turns
        self.tool_list = data.tool_list
        self.client = data.client
        self.cls_hist = self._validate_history(list(data.Classifier_model[2]), data.Classifier_model[1])
        self.trn_hist = self._validate_history(list(data.Translator_model[2]), data.Translator_model[1])
        self.agn_hist = self._validate_history(list(data.Agent_model[2]), data.Agent_model[1])
        self.agn_hist.append({"role": "system", "content": f"LATEST MACHINE DATA:\n{data.machine_data}"})
        self._tool_registry = {fn.__name__: fn for fn in data.tool_list}

    # Validating histories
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

    def save_history(self, model:Literal["classifier", "translator", "agent"], history_file_addr:str|Path) -> None:
            if model == "classifier":    history = self.cls_hist
            elif model == "translator":  history = self.trn_hist
            elif model == "agent":       history = self.agn_hist
            else:                        raise ValueError(f"unknown model: {model}")

            lines = [
                json.dumps(m, ensure_ascii=False)
                for m in history
                if m.get("role") != "system"
            ]

            path = Path(history_file_addr)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def _classify(self, text: str) -> Classification:
        self.cls_hist.append({"role": "user", "content": text})
        cls_model = self.client.chat(
            messages=self.cls_hist,
            model=self.Classifier_model[0],
            options=self.Classifier_model[3],
            keep_alive=self.Classifier_model[4],
            format=Classification.model_json_schema(),
        )
        raw = cls_model.message.content or ""
        try:
            output = Classification.model_validate_json(raw)
            self.cls_hist.append({"role": "assistant", "content": raw})
            return output
        except Exception:
            fallback = Classification(
                reason="fallback: classifier output invalid",
                mode="normal",
                level="balanced",
            )
            self.cls_hist.append({"role": "assistant", "content": fallback.model_dump_json()})
            return fallback

    def _translate(self, text:str) -> str:
        if not text or not text.strip():
            return ""
        messages = [
            {"role": "system", "content": self.Translator_model[1]},
            {"role": "user", "content": text},
        ]
        trn_model = self.client.chat(
            messages=messages,
            model=self.Translator_model[0],
            options=self.Translator_model[3],
            keep_alive=self.Translator_model[4],
        )
        output = (trn_model.message.content or "").strip()
        self.trn_hist.append({"role": "assistant", "content": output})
        return output

    def run(self, user_input:str) -> str:
        # 1. Classify
        if "/think" in user_input:
            user_input = user_input.replace("/think", "").strip()
            classification = self._classify(user_input)
            use_thinking = True
        else:
            classification = self._classify(user_input)
            use_thinking = classification.mode == "thinking"
            

        # 2. Translate (if thinking)
        text = user_input
        if use_thinking and not self._looks_english(text):
            text = self._translate(user_input)
        
        # 3. Setting the temperature
        temperature = LEVEL_TO_TEMP[classification.level]
        agent_options = {**self.Agent_model[3], "temperature": temperature}
        self.agn_hist.append({"role": "user", "content": text})

        for _ in range(self.max_turns):
            agn_model = self.client.chat(
                messages=self.agn_hist,
                model=self.Agent_model[0],
                options=agent_options,
                keep_alive=self.Agent_model[4],
                think=use_thinking,
                tools=self.tool_list
            )

            output = agn_model.message.model_dump()
            self.agn_hist.append(output)
        
            if not agn_model.message.tool_calls:
                return (classification, agn_model)

            for call in agn_model.message.tool_calls:
                name = call.function.name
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

                self.agn_hist.append({
                    "role": "tool",
                    "tool_name": name,
                    "content": str(result),
                })
                
        return "[agent] hit max_turns without a final answer"
