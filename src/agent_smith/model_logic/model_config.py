from pydantic import BaseModel

class ModelConfig(BaseModel):
    system_prompt: str = "You are a coding agent. You will be provided with a programming " \
    "problem to solve and you must solve it in python, strictly. You must verify " \
    "your solution and provide it to the user."