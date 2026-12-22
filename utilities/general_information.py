from dataclasses import dataclass, field
from agent.tools.file_reader import *
from agent.tools.file_writer import *
from agent.tools.time import *
from pathlib import Path

@dataclass(frozen=True)
class General_information:
    BASE_DIR: Path                 = Path(__file__).resolve().parent.parent
    CLASSIFIER_SOUL:  Path         = (BASE_DIR / "agent" / "classifier" / "classifier.soul")
    TRANSLATOR_SOUL:  Path         = (BASE_DIR / "agent" / "translator" / "translator.soul")
    SUMMARIZER_SOUL:  Path         = (BASE_DIR / "agent" / "summarizer" / "summarizer.soul")
    AGENT_SOUL: Path               = (BASE_DIR / "agent" / "system.soul")
    CHAT_HISTORY: list             = []
    AGENT_MODEL: str               = "qwen3.5:9b"
    TOOL_LIST: tuple               = (read_file, read_lines, search_file, file_info, list_dir, 
                                      read_pdf, search_dir, write_file, get_machine_data, recall_summary,
                                      create_dir, delete_file_or_dir, move_file, get_datetime)
    SUMMARIZER_HISTORY_DIR: Path   = (BASE_DIR / "agent" / "summarizer" / "summarizer_history")
    MACHINE_DATA: Path             = (BASE_DIR / "agent" / "machine.soul")
    AGENT_HISTORY: Path            = (BASE_DIR / "agent" / "agent_history")

