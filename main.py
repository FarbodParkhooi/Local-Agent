# importing libraries
from agent.classifier.classifier_model import task_classifier_model
from agent.translator.translator_model import translator_model
from agent.agent import Agent, Agent_data
from agent.main_model import agent_model
from agent.tools.file_reader import *
from agent.tools.file_writer import *
from utilities.spinner import Spinner
from utilities import begin_agent
from colorama import init, Fore
from datetime import datetime
from ollama import Client
from pathlib import Path
import json, sys
init()

(soul_validated, soul_details) = begin_agent.validate_soul_files()
(hist_validated, hist_details) = begin_agent.validate_directories()

# Check for souls
if not soul_validated:
    print(f"{Fore.RED} [-] {soul_details}")
    print(f"{Fore.YELLOW} [!] You can pull repo again to get the souls again.")
    sys.exit(1)
else: 
    print(f"{Fore.GREEN} [+] Souls are available.")

# Check for history files
if not hist_validated:   print(f"{Fore.RED} [-] {hist_details}")
else:                    print(f"{Fore.GREEN} [+] {hist_details}")

# Create the machine.soul file
begin_agent.add_machine_data()
print(f"{Fore.GREEN} [+] Updated your machine data")

# Default values
def load_history(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
def load_last_sessions(n: int = 3) -> list[dict]:
    if not SUMMARIZER_HISTORY.is_dir():
        return []
    files = sorted(SUMMARIZER_HISTORY.glob("*.json"))[-n:]
    out = []
    for f in files:
        try:
            out.append(json.loads(f.read_text(encoding="utf-8")))
        except Exception:
            pass
    return out
BASE_DIR              = Path(__file__).resolve().parent
CLASSIFIER_SOUL       = (BASE_DIR / "agent" / "classifier" / "classifier.soul").read_text(encoding="utf-8")
TRANSLATOR_SOUL       = (BASE_DIR / "agent" / "translator" / "translator.soul").read_text(encoding="utf-8")
SUMMARIZER_SOUL       = (BASE_DIR / "agent" / "summarizer" / "summarizer.soul").read_text(encoding="utf-8")
AGENT_SOUL            = (BASE_DIR / "agent" / "system.soul").read_text(encoding="utf-8")
CHAT_HISTORY          = []
MACHINE_DATA          = (BASE_DIR / "agent" / "machine.soul").read_text(encoding="utf-8")
AGENT_MODEL           = "qwen3.5:9b"
TOOL_LIST             = (read_file, read_lines, search_file, file_info, list_dir, read_pdf, search_dir, write_file)
SUMMARIZER_HISTORY    = (BASE_DIR / "agent" / "summarizer" / "summarizer_history")
LAST_SESSIONS_SUMMARY = load_last_sessions(3)

# Defining config data
cls_config = task_classifier_model(model_name="qwen2.5:0.5b-instruct") # qwen2.5:1.5b-instruct
trn_config = translator_model(model_name="qwen2.5:7b-instruct")
agt_config = agent_model(model_name=AGENT_MODEL)
client = Client(host="http://localhost:11434")

# Agent
agent_data = Agent_data(
    Classifier_model=(cls_config.model_name, CLASSIFIER_SOUL, cls_config.options, cls_config.keep_alive),
    Translator_model=(trn_config.model_name, TRANSLATOR_SOUL, trn_config.options, trn_config.keep_alive),
    Agent_model=(AGENT_MODEL, AGENT_SOUL, CHAT_HISTORY, agt_config.options, agt_config.keep_alive),
    max_turns=10,
    client=client,
    tool_list=TOOL_LIST,
    machine_data=MACHINE_DATA,
    summarizer_soul=SUMMARIZER_SOUL,
    summarizer_history_dir=SUMMARIZER_HISTORY,
    last_sessions_summary=LAST_SESSIONS_SUMMARY
)

agent = Agent(agent_data)

def _quit():
    try:
        sid = datetime.now().strftime("%Y-%m-%dT%H-%M-%S")
        agent.save_history("agent",      BASE_DIR / "agent" / "agent_history" / f"{sid}.hist")
        agent.save_session_summary()
        print(f"{Fore.GREEN} [+] Saved history.")
    except Exception as exc:
        print(f"{Fore.RED} [-] Couldnt save history: {exc}")

def main():
    print(f"{Fore.GREEN} [+] AGENT STARTED")
    print(f"{Fore.YELLOW} [!] You can use /quit or /exit for quiting and saving your history")
    print(f"{Fore.YELLOW} [!] You can use /think to force the model to think deeper{Fore.RESET}")
    print(f"{Fore.YELLOW} [!] You can use /nothink to force the model to disable thinking{Fore.RESET}")

    while True:
        try:
            user_input = input("> ")

            if user_input.strip().lower() in ("/quit", "/exit"):
                _quit()
                break

            spinner = Spinner()
            printed = [False]

            def on_chunk(text: str):
                if not printed[0]:
                    spinner.stop()
                    print(f"{Fore.CYAN}< ", end="", flush=True)
                    printed[0] = True
                print(text, end="", flush=True)

            def on_status(msg: str):
                if printed[0]:
                    print() 
                    printed[0] = False  
                spinner.update(msg)

            spinner.start("thinking")
            try:
                result = agent.run(user_input, on_chunk=on_chunk, on_status=on_status)
            finally:
                spinner.stop()

            if printed[0]:
                print(f"{Fore.RESET}")                              # end line + clear color
            elif result:
                print(f"{Fore.BLUE}< {result}{Fore.RESET}")         # non-streamed path
            else:
                print(f"{Fore.RED}< [empty response]{Fore.RESET}")

        except KeyboardInterrupt:
            _quit()
            break

if __name__ == "__main__":
    try:
        main()
    except ConnectionError:
        print(f"{Fore.RED} [-] Ollama server is not running.")
        sys.exit(1)
