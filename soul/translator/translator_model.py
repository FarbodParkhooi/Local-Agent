from dataclasses import dataclass, field

@dataclass(frozen=True)
class translator_model():
    """
            Stateless translator: any language → clear English.
            Used only when the user selects Thinking mode.
    """
    model_name:str   # use a small model, e.g. "qwen2.5:3b-instruct"
    options:dict = field(default_factory=lambda: {
        "temperature" : 0.1,     "top_p" : 0.9,
        "top_k" : 20,  "repeat_penalty" : 1.05,
        "repeat_last_n" : 64, "num_ctx" : 4096,
        "num_predict" : 4096,       "seed": 42,
        "num_keep" : 0,         "num_gpu" : -1,
    })
    keep_alive:str|int = "5m"
