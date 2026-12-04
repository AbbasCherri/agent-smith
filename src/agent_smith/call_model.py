from utils.load_env import load_env
from os import getenv
import requests
from requests import post
import json
from enum import Enum

class InvalidApiKeyException(Exception):
    """
    Raised when an API key is None.
    """
    pass

class ModelProvider(Enum):
    """
    Represents the supported models. 
    """
    GROQ = 0
    OPEN_ROUTER = 1
    GEMINI = 2


def call_model(message: str, type: ModelProvider):
    """
    Calls the LLM through it's Designated API. 

    Args: 
        message (str): The model API URL.
        type (ModelProvider): The Model Provider
    """
    
    match type:
        case ModelProvider.OPEN_ROUTER:
            response: requests.Response = __call_open_router(message)
        case ModelProvider.GROQ:
            response: requests.Response = __call_groq(message)
        case ModelProvider.GEMINI:
            response: requests.Response = __call_gemini(message)
    
    if response.status_code == requests.codes.ok:
        return response.json()

    print(f"error {response.status_code}")
    return response.json()

def __call_open_router(message: str):
    """
    Helper fuction for calling the Open Router API

    The function loads the API key from the .env and passes the API url. 

    Also checks if the Key is valid. 
    """

    load_env()
    api_key: str | None = getenv("OPEN_ROUTER_API")
    url: str = "https://openrouter.ai/api/v1/chat/completions"


    if api_key is None:
        raise InvalidApiKeyException("Invalid API Key")

    response: requests.Response = post(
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
    return response

def __call_groq(message: str):
    """
    Helper fuction for calling the Groq API

    The function loads the API key from the .env and passes the API url. 

    Also checks if the Key is valid. 
    """

    load_env()
    api_key: str | None = getenv("GROQ_API")
    url: str = "https://api.groq.com/openai/v1/chat/completions"

    if api_key is None:
        raise InvalidApiKeyException("Invalid API Key")

    response: requests.Response = post(
        url=url,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        data=json.dumps({
            "model": "openai/gpt-oss-120b",
            "messages": [{
                "role": "user",
                "content": f"{message}"
            }]
        })
    )

    return response

def __call_gemini(message: str):
    """
    Helper function to call the Gemini API

    The function loads the API key from the .env and passes the API url. 

    Also checks if the Key is valid. 
    """
    load_env()
    api_key: str | None = getenv("GEMINI_API")
    url: str = "https://generativelanguage.googleapis.com/v1beta/interactions"

    response: requests.Response = post(
        url=url,
        headers={
            "x-goog-api-key": f"{api_key}",
            "Content-Type": "application/json",
        },
        data=json.dumps({
            "model": "gemini-3.5-flash-lite",
            "input": message,
        })
    )

    return response

if __name__ == "__main__":

    # msg: str = "\"Write a function to find the minimum cost path to reach (m, n) from (0, 0) for the given cost matrix cost[][] and a position (m, n) in cost[][].\", \"code\": \"R = 3\r\nC = 3\r\ndef min_cost(cost, m, n): \r\n\ttc = [[0 for x in range(C)] for x in range(R)] \r\n\ttc[0][0] = cost[0][0] \r\n\tfor i in range(1, m+1): \r\n\t\ttc[i][0] = tc[i-1][0] + cost[i][0] \r\n\tfor j in range(1, n+1): \r\n\t\ttc[0][j] = tc[0][j-1] + cost[0][j] \r\n\tfor i in range(1, m+1): \r\n\t\tfor j in range(1, n+1): \r\n\t\t\ttc[i][j] = min(tc[i-1][j-1], tc[i-1][j], tc[i][j-1]) + cost[i][j] \r\n\treturn tc[m][n]\", \"task_id\": 1, \"test_setup_code\": \"\", \"test_list\": [\"assert min_cost([[1, 2, 3], [4, 8, 2], [1, 5, 3]], 2, 2) == 8\", \"assert min_cost([[2, 3, 4], [5, 9, 3], [2, 6, 4]], 2, 2) == 12\", \"assert min_cost([[3, 4, 5], [6, 10, 4], [3, 7, 5]], 2, 2) == 16\"], \"challenge_test_list\": []"

    msg : str = "How many Rs in strawberry"

    model_test = ModelProvider(int(input("Which Model do you want to use?\n0. Open Router\n1. Groq\n2. Gemini\n$ ")))

    response = call_model(msg, model_test)


    
    with open("src/agent_smith/jsons/response_full.json", 'w') as f:
        json.dump(response, f, indent=4, ensure_ascii=False)


    if model_test == ModelProvider.GEMINI:
        print(f"\nReponse: \n{response["steps"][1]["content"][0]["text"]}")
    else:
        print(f"\nResponse: \n{response["choices"][0]["message"]["content"]}")
