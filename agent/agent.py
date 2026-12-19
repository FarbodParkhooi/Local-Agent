from agent.classifier.classifier_model import Classification, LEVEL_TO_TEMP
from ollama import Client

class Agent_data:
    def __init__(self, Classifier_model, Translator_model,
                 Agent_model, max_turns, client):
        self.Classifier_model:tuple[str, str, list, dict, str|int] = Classifier_model
        self.Translator_model:tuple[str, str, list, dict, str|int] = Translator_model
        self.Agent_model:tuple[str, str, list, dict, str|int]      = Agent_model
        self.max_turns:int = max_turns
        self.client:Client= client

class Agent():
    def __init__(self, data:Agent_data):
        self.classifier_model = data.Classifier_model
        self.translator_model = data.Translator_model
        self.agent_model = data.Agent_model
        self.max_turns = data.max_turns
        self.client = data.client
        cls_hist = self._validate_history(data.Agent_data.Classifier_model[2], data.Agent_data.Classifier_model[1])
        trn_hist = self._validate_history(data.Agent_data.Translator_model[2], data.Agent_data.Translator_model[1])
        agn_hist = self._validate_history(data.Agent_data.Agent_model[2], data.Agent_data.Agent_model[1])

    # Validating histories
    @staticmethod
    def _validate_history(history: list, system_prompt: str) -> list:
        if not any(m.get("role") == "system" for m in history):
            history.insert(0, {"role": "system", "content": system_prompt})
        return history
    
    def _classify(self, text:str) -> Classification:
        cls_model = self.client.chat(
            messages=self.cls_hist.append({"role": "user", "content": text}),
            model=self.Classifier_model[0],
            options=self.Classifier_model[3],
            keep_alive=self.Classifier_model[4],
            format=Classification.model_json_schema(),
        )

        try:
            output = Classification.model_validate_json(cls_model.message.content or "")
            self.cls_hist.append({"role": "user", "content": output})
            return output
        except Exception:
            # Classifier produced something unparseable — safe fallback.
            return Classification(
                reason="fallback: classifier output invalid",
                mode="normal",
                level="balanced",
            ) 

    def _translate(self, text:str) -> str:
        if not text or not text.strip():
            return ""
        trn_model = self.client.chat(
            messages=self.trn_hist.append({"role": "user", "content": text}),
            model=self.Translator_model[0],
            options=self.Translator_model[3],
            keep_alive=self.Translator_model[4],
        )
        output = (trn_model.message.content or "").strip()
        self.trn_hist.append({"role": "user", "content": output})
        return output

    def run(self, user_input:str) -> str:
        # 1. Classify
        classification = self._classify(user_input)
        use_thinking = classification.mode == "thinking" or "/think" in user_input

        # 2. Translate (if thinking)
        text = user_input
        if use_thinking:
            text = self._translate(user_input)
        
        # 3. Setting the temperature
        temperature = LEVEL_TO_TEMP[classification.level]
        agent_options = {**self.3], "temperature": temperature}

        for _ in range(self.max_turns):
            agn_model = self.client.chat(
                messages=self.agn_hist.append({"role": "user", "content": text}),
                model=self.Agent_model[0],
                options=agent_options,
                keep_alive=self.Agent_model[4],
            )

            output = agn_model.message
            self.agn_hist.append({"role": "user", "content": output})

            return output
