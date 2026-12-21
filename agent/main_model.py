from dataclasses import dataclass, field

@dataclass(frozen=True)
class agent_model:
    model_name:str   # e.g. "qwen2.5:7b-instruct" — fits on 8 GB GPU with room for classifier
    options:dict = field(default_factory=lambda: { 
        "top_p" : 0.9,     "num_predict" : 2048,
        "top_k" : 40,   "repeat_penalty" : 1.05,
        "repeat_last_n" : 64, "num_ctx" : 16384,
        "num_keep" : 0,          "num_gpu" : 99,
    })
    keep_alive:str|int = "10m"
