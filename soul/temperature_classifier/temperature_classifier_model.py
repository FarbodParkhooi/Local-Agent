from dataclasses import dataclass, field
from pydantic import BaseModel, Field
from typing import Literal

class CreativityLevel(BaseModel):
    level: Literal["factual", "precise", "balanced", "creative", "experimental"]
    reason: str = Field(max_length=200) 

LEVEL_TO_TEMP: dict[str, float] = {
    "factual":      0.0,   # math, code, extraction, translation, facts
    "precise":      0.2,   # technical explanation, summarization
    "balanced":     0.6,   # general chat, explanations
    "creative":     0.85,  # writing, brainstorming, metaphors
    "experimental": 1.0,   # poetry, absurdist, very free-form
}

@dataclass(frozen=True)
class temperature_classifier_model:
    """
            - classifies the needed 'temperature' for the main model for each response
            - Always used
    """
    model_name:str   # use a super small model
    options:dict = field(default_factory=lambda: {
        "temperature" : 0.0,     "top_p" : 0.9,
        "top_k" : 20,   "repeat_penalty" : 1.0,
        "repeat_last_n" : 64, "num_ctx" : 1024,
        "num_predict" : 64,      "seed": 100,
        "num_keep" : 0,         "num_gpu" : -1,
    })
    keep_alive:str|int = -1  # Always on 
    response_format: dict = field(
        default_factory=CreativityLevel.model_json_schema,
        repr=False,
    )
