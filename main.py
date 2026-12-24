# importing libraries
from utilities.general_information import General_information as gi
from agent.agent import Agent, Agent_data
from utilities.spinner import Spinner
from agent.tools.file_reader import *
from agent.tools.file_writer import *
from agent.tools.calculator import *
from utilities import begin_agent
from colorama import init, Fore
from agent.tools.time import *
from datetime import datetime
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

# Tools
TOOL_LIST: tuple = (read_file, read_lines, search_file, file_info, list_dir, grep_files,
                    read_pdf, search_dir, write_file, get_machine_data, recall_summary,
                    create_dir, delete_file_or_dir, move_file, get_datetime, read_file_smart,
                    calculate)

# Default values
def load_history(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

# Agent
agent_data = Agent_data(
    Classifier_model=gi.CLASSIFIER_OLLAMA_MODEL,
    Translator_model=gi.TRANSLATOR_OLLAMA_MODEL,
    Agent_model=gi.AGENT_OLLAMA_MODEL,
    max_turns=20,
    client=gi.CLIENT,
    tool_list=TOOL_LIST,
    summarizer_soul=gi.SUMMARIZER_SOUL.read_text(encoding="utf-8"),
    summarizer_history_dir=gi.SUMMARIZER_HISTORY_DIR,
)

agent = Agent(agent_data)

def _quit():
    try:
        sid = datetime.now().strftime("%Y-%m-%dT%H-%M-%S")
        agent.save_history("agent",      gi.BASE_DIR / "agent" / "agent_history" / f"{sid}.hist")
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
