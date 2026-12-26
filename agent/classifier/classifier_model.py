
from dataclasses import dataclass, field
from agent.tools.file_reader import *
from agent.tools.file_writer import *
from agent.tools.web import *
from agent.tools.calculator import *
from pydantic import BaseModel
from agent.tools.time import *
from agent.tools.command_line import *
from agent.tools.git import *
from typing import Literal

class Classification(BaseModel):
    mode: Literal["normal", "thinking"]
    level: Literal["factual", "precise", "balanced", "creative", "experimental"]
    tool_groups: list[Literal["read", "write", "system", "memory", "math", "time", "terminal", "web", "git", "all"]]

LEVEL_TO_TEMP: dict[str, float] = {
    "factual":      0.0,   # math, code, extraction, translation, facts
    "precise":      0.2,   # technical explanation, summarization
    "balanced":     0.6,   # general chat, explanations
    "creative":     0.85,  # writing, brainstorming, metaphors
    "experimental": 1.0,   # poetry, absurdist, very free-form
}

_READ      = [read_file, read_lines, search_file, file_info, list_dir,
              read_pdf, search_dir, grep_files, read_file_smart,
              read_json, read_csv]
_WRITE     = [write_file, write_json, write_csv, create_dir, delete_file_or_dir, move_file]
_SYS       = [get_machine_data]
_MEM       = [recall_summary]
_MATH      = [calculate]
_TIME      = [get_datetime]
_TERMINAL  = [terminal]
_WEB       = [search_web_text, read_webpage, get_response, http_request, download_file]
_GIT       = [git_status, git_diff, git_log, git_restore]

TOOL_GROUPS: dict[str, list] = {
    "read":   _READ,
    "write":  _WRITE,
    "system": _SYS,
    "memory": _MEM,
    "math":   _MATH,
    "time":   _TIME,
    "terminal": _TERMINAL,
    "web": _WEB,
    "git":    _GIT,
    "all":    _READ + _WRITE + _SYS + _MEM + _MATH + _TIME + _TERMINAL + _WEB + _GIT,
}

@dataclass(frozen=True)
class task_classifier_model:
    """
            - This is a task classifier
            - Classifies the MODE
            - Classifies the CREATIVITY LEVEL
            - Always used
    """
    model_name:str   # use a super small model, e.g. qwen2.5:0.5b-instruct
    options:dict = field(default_factory=lambda: {
        "temperature" : 0.0,     "top_p" : 0.9,
        "top_k" : 20,   "repeat_penalty" : 1.0,
        "repeat_last_n" : 64, "num_ctx" : 1024,
        "num_predict" : 128,       "seed": 100,
        "num_keep" : 0,         "num_gpu" : -1,
    })
    keep_alive:str|int = "2m"  
    response_format: dict = field(
        default_factory=Classification.model_json_schema,
        repr=False,
    )
