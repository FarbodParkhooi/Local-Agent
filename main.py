# importing libraries
from agent.classifier.classifier_model import task_classifier_model
from agent.translator.translator_model import translator_model
from agent.agent import Agent, Agent_data
from agent.main_model import agent_model
from agent.tools.file_reader import *
from ollama import Client
from pathlib import Path
import json

# Default values
def load_history(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
BASE_DIR              = Path(__file__).resolve().parent
CLASSIFIER_SOUL       = (BASE_DIR / "agent" / "classifier" / "classifier.soul").read_text(encoding="utf-8")
TRANSLATOR_SOUL       = (BASE_DIR / "agent" / "translator" / "translator.soul").read_text(encoding="utf-8")
AGENT_SOUL            = (BASE_DIR / "agent" / "system.soul").read_text(encoding="utf-8")
CHAT_HISTORY          = load_history(BASE_DIR / "agent" / "agent_history.hist")
CLASSIFIER_HISTORY    = load_history(BASE_DIR / "agent" / "classifier" / "classifier_history.hist")
TRANSLATOR_HISTORY    = load_history(BASE_DIR / "agent" / "translator" / "translator_history.hist")
AGENT_MODEL           = "qwen3.5:9b"
TOOL_LIST             = (read_file, read_lines, search_file, file_info)

# Defining config data
cls_config = task_classifier_model(model_name="qwen2.5:0.5b-instruct") # qwen2.5:1.5b-instruct
trn_config = translator_model(model_name="qwen2.5:7b-instruct")
agt_config = agent_model(model_name=AGENT_MODEL)
client = Client(host="http://localhost:11434")

# Agent
agent_data = Agent_data(
    Classifier_model=(cls_config.model_name, CLASSIFIER_SOUL, CLASSIFIER_HISTORY, cls_config.options, cls_config.keep_alive),
    Translator_model=(trn_config.model_name, TRANSLATOR_SOUL, TRANSLATOR_HISTORY, trn_config.options, trn_config.keep_alive),
    Agent_model=(AGENT_MODEL, AGENT_SOUL, CHAT_HISTORY, agt_config.options, agt_config.keep_alive),
    max_turns=10,
    client=client,
    tool_list=TOOL_LIST
)

agent = Agent(agent_data)

def main():
    print("[AGENT STARTED]")
    while True:
        try:
            user_input = input("> ")
            output = agent.run(user_input)

            print(f"< {output}")

        except KeyboardInterrupt:
            agent.save_history("classifier", BASE_DIR / "agent" / "classifier" / "classifier_history.hist")
            agent.save_history("translator", BASE_DIR / "agent" / "translator" / "translator_history.hist")
            agent.save_history("agent",      BASE_DIR / "agent" / "agent_history.hist")
            break

if __name__ == "__main__":
    main()
