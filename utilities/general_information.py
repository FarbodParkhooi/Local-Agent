from agent.classifier.classifier_model import task_classifier_model
from agent.translator.translator_model import translator_model
from dataclasses import dataclass, field
from agent.main_model import agent_model
from agent.tools.file_reader import *
from agent.tools.file_writer import *
from agent.tools.time import *
from ollama import Client
from pathlib import Path

@dataclass(frozen=True)
class General_information:
    # Directories
    BASE_DIR: Path                 = Path(__file__).resolve().parent.parent
    CLASSIFIER_SOUL:  Path         = (BASE_DIR / "agent" / "classifier" / "classifier.soul")
    TRANSLATOR_SOUL:  Path         = (BASE_DIR / "agent" / "translator" / "translator.soul")
    SUMMARIZER_SOUL:  Path         = (BASE_DIR / "agent" / "summarizer" / "summarizer.soul")
    AGENT_SOUL: Path               = (BASE_DIR / "agent" / "system.soul")
    SUMMARIZER_HISTORY_DIR: Path   = (BASE_DIR / "agent" / "summarizer" / "summarizer_history")
    MACHINE_DATA: Path             = (BASE_DIR / "agent" / "machine.soul")
    AGENT_HISTORY: Path            = (BASE_DIR / "agent" / "agent_history")
    SMART_FILE_READER_SOUL: Path   = (BASE_DIR / "agent" / "tools" / "smart_file_reader.soul")
    # Agent
    CHAT_HISTORY: list             = []
    AGENT_MODEL: str               = "qwen3.5:9b"
    TOOL_LIST: tuple               = (read_file, read_lines, search_file, file_info, list_dir, 
                                     read_pdf, search_dir, write_file, get_machine_data, recall_summary,
                                     create_dir, delete_file_or_dir, move_file, get_datetime, read_file_smart)
    CLIENT                         = Client(host="http://localhost:11434")
    # Models
    cls_config                     = task_classifier_model(model_name="qwen2.5:1.5b-instruct")
    trn_config                     = translator_model(model_name="qwen2.5:7b-instruct")
    agt_config                     = agent_model(model_name=AGENT_MODEL)
    CLASSIFIER_OLLAMA_MODEL: tuple = (cls_config.model_name, CLASSIFIER_SOUL.read_text(encoding="utf-8"), cls_config.options, cls_config.keep_alive)
    TRANSLATOR_OLLAMA_MODEL: tuple = (trn_config.model_name, TRANSLATOR_SOUL.read_text(encoding="utf-8"), trn_config.options, trn_config.keep_alive)
    AGENT_OLLAMA_MODEL: tuple      = (AGENT_MODEL, AGENT_SOUL.read_text(encoding="utf-8"), CHAT_HISTORY, agt_config.options, agt_config.keep_alive)
