from utils.load_env import load_env
from os import getenv
from requests import post
import json

class InvalidApiKeyException(Exception):
    """
    Raised when an API key is None.
    """
    pass


def call(api_key: str | None, url: str, message: str):
    if api_key is None:
        raise InvalidApiKeyException("Invalid API Key")

    response = post(
    url=url,
    headers={
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    },
    data=json.dumps({
        "model": "openrouter/free",
        "messages": [
            {
            "role": "user",
            "content": message
            }
        ],
        "reasoning": {"enabled": True}
    })
    )

    return response.json()


load_env()

OPEN_ROUTER_API = getenv("OPEN_ROUTER_API")
OPEN_ROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

msg: str = "Which country has the highest GDP per capita"

response = call(OPEN_ROUTER_API, OPEN_ROUTER_URL, msg)

with open("src/agent_smith/jsons/response_full.json", 'w') as f:
    json.dump(response, f, indent=4, ensure_ascii=False)

