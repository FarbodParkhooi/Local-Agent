from dataclasses import dataclass, field
from pydantic import BaseModel, Field

class Temperature_classifier(BaseModel):
    temperature:float

@dataclass(frozen=True)
class translator_model():
    """
            - cllasifies the needed 'temperature' for the main model for each response
            - Always used
    """
    model_name:str   # use a super small model
    options:dict = field(default_factory=lambda: {
        "temperature" : 0.5,     "top_p" : 0.9,
        "top_k" : 60,   "repeat_penalty" : 1.0,
        "repeat_last_n" : 64, "num_ctx" : 1024,
        "num_predict" : 1024,      "seed": 100,
        "num_keep" : 0,         "num_gpu" : -1,
    })
    keep_alive:str|int = -1
