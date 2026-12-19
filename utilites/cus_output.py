from pydantic import BaseModel, Field
from typing import Literal
from ollama import Client

client = Client()

class Country(BaseModel):
    name: str
    capital: str
    population: int = Field(ge=0)
    languages: list[str]
    existence: Literal["Positive", "Negative"]

resp = client.chat(
    model="qwen2.5:7b",
    messages=[{"role": "user", "content": "Describe Canada."}],
    # format=Country.model_json_schema(),
    options={
        "temperature": 0,
    },
)

country = Country.model_validate_json(resp.message.content)
print(country)