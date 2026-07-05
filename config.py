import json
from pydantic import BaseModel

class DeepSeek(BaseModel):
    api_key: str
    base_prompt: str

class Commands(BaseModel):
    maxLucky: int

class Config(BaseModel):
    enable_debug: bool = False
    deepseek: DeepSeek
    commands: Commands
    base_param: dict
    cookie: str
    
with open ("config.json", "r", encoding="UTF-8") as f:
    CONFIG = Config(**json.loads(f.read()))