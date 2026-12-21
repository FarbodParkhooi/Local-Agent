from dataclasses import dataclass, field

@dataclass(frozen=True)
class agent_model:
    model_name: str

    options: dict = field(default_factory=lambda: {
        # Generation
        "num_predict": 4096,
        "temperature": 0.7,
        "top_p": 0.9,
        "top_k": 40,

        # Repetition control
        "repeat_penalty": 1.05,
        "repeat_last_n": 64,

        # Context
        "num_ctx": 16384,
        "num_keep": 0,

        # GPU
        "num_gpu": 99,
    })

    keep_alive: str | int = "10m"
