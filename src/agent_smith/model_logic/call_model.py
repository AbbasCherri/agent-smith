from enum import Enum
from os import getenv

from openai import OpenAI
from openai.types.chat import (
    ChatCompletion,
    ChatCompletionMessageParam
    )

from model_logic.model_config import ModelConfig
from utils.load_env import load_env

class InvalidApiKeyException(Exception):
    """
    Raised when an API key is None.
    """
    pass

class NoPreviousCallException(Exception):
    """
    Raised when a previous call or prompt is requested before any call has been made.
    """
    pass

class ModelProvider(Enum):
    """
    Supported model providers.

    Each value is the OpenAI-compatible base URL of the provider.
    """
    GROQ = "https://api.groq.com/openai/v1/"
    OPEN_ROUTER = "https://openrouter.ai/api/v1/"
    GEMINI = "https://generativelanguage.googleapis.com/v1beta/openai/"


class LLM():
    """
    Wrapper around an OpenAI-compatible chat completion client.

    Attributes:
        provider (ModelProvider): The model provider in use
            (Groq, Gemini, or Open Router).
    """
    def __init__(self, provider: ModelProvider, model: str | None = None):
        """
        Initializes the client for the given provider.

        Args:
            provider (ModelProvider): The model provider to use
                (Groq, Gemini, or Open Router).
            model (str | None): The model name. Defaults to the
                provider's default model when None.

        Raises:
            ValueError: If provider is not a ModelProvider.
            InvalidApiKeyException: If no API key is set for the provider.
        """
        if not isinstance(provider, ModelProvider):
            raise ValueError("Provider Not of Type ModelProvider")

        self.provider: ModelProvider = provider

        self.__CALL_ERROR_MSG: str = "No call to the model has been executed"

        self.__model_config: ModelConfig =  ModelConfig()

        self.__api_key: str | None = self.__get_api_key()
        self.__base_url: str = provider.value

        if self.__api_key is None or self.__api_key == "":
            raise InvalidApiKeyException("Invalid API Check .env")

        self.__client: OpenAI = OpenAI(
            api_key=self.__api_key,
            base_url=self.__base_url
        )

        self.__model: str = model if model is not None else self.__default_model()

        self.__response: ChatCompletion | None = None
        self.__prev_prompt: str | None = None
        self.__curr_prompt: str | None = None
        self.__input_list: list[ChatCompletionMessageParam] | None = None

    def call(self, message: str) -> None:
        """
        Sends a prompt to the model and stores the response.

        The system prompt from the model config is sent along with the
        message, and the prompt history used by get_prompt and
        get_prev_prompt is updated.

        Args:
            message (str): The user prompt to send.
        """
        if self.__input_list is None: 
            self.__input_list = [
                {"role": "system", "content": self.__model_config.system_prompt},
                {"role": "user", "content": message}
            ]
        else: 
            self.__input_list.append({"role": "assistant", 
                                      "content": self.get_response()})
            self.__input_list.append({"role": "user", "content": message})


        self.__response = self.__client.chat.completions.create(
            model=self.__model,
            messages=self.__input_list,
        )

        self.__prev_prompt = self.__curr_prompt if self.__curr_prompt is not None else None
        self.__curr_prompt = message

    def get_response(self) -> str:
        """
        Returns the text of the last response.

        Returns:
            str: The message content, or an empty string if the model
                returned no content.

        Raises:
            NoPreviousCallException: If no call has been made yet.
        """
        if self.__response is None:
            raise NoPreviousCallException(self.__CALL_ERROR_MSG)

        res: str | None = self.__response.choices[0].message.content

        return res if res is not None else ""

    def get_final_answer(self) -> str | None:
        """
        Returns the last response only if the model finished normally.

        Returns:
            str | None: The response text if the finish reason is "stop",
                otherwise None (e.g. the output was truncated).

        Raises:
            NoPreviousCallException: If no call has been made yet.
        """
        if self.get_finish_reason() != "stop":
            return None
        
        final_answer = self.get_response()
        return final_answer

    def get_finish_reason(self) -> str:
        """
        Returns why the last response stopped generating.

        Returns:
            str: The finish reason (e.g. "stop" or "length").

        Raises:
            NoPreviousCallException: If no call has been made yet.
        """
        if self.__response is None:
            raise NoPreviousCallException(self.__CALL_ERROR_MSG)

        return self.__response.choices[0].finish_reason

    def get_tokens(self) -> int | None:
        """
        Returns the token usage of the last call.

        Returns:
            int | None: The total tokens used (prompt and completion), or
                None if the provider did not report usage.

        Raises:
            NoPreviousCallException: If no call has been made yet.
        """
        if self.__response is None:
            raise NoPreviousCallException(self.__CALL_ERROR_MSG)

        return self.__response.usage.total_tokens if self.__response.usage is not None else None

    def get_prompt(self) -> str:
        """
        Returns the prompt sent in the last call.

        Returns:
            str: The last prompt.

        Raises:
            NoPreviousCallException: If no prompt has been issued yet.
        """
        if self.__curr_prompt is None:
            raise NoPreviousCallException("No Prompt was issued yet.")

        return self.__curr_prompt

    def get_prev_prompt(self) -> str:
        """
        Returns the prompt sent in the call before the last.

        After only one call, this returns that first prompt, since there
        is no earlier one.

        Returns:
            str: The prompt before the last.

        Raises:
            NoPreviousCallException: If no call has been made yet.
        """
        if self.__prev_prompt is None:
            raise NoPreviousCallException("No Prompt was issued yet.")

        return self.__prev_prompt

    def __get_api_key(self) -> str | None:
        """
        Loads the environment and reads the provider's API key.

        Returns:
            str | None: The API key, or None if it is not set.
        """
        load_env()

        match self.provider:
            case ModelProvider.GEMINI:
                key = getenv("GEMINI_API")
            case ModelProvider.GROQ:
                key = getenv("GROQ_API")
            case ModelProvider.OPEN_ROUTER:
                key = getenv("OPEN_ROUTER_API")


        return key

    def __default_model(self) -> str:
        """
        Returns the default model name for the provider.

        Returns:
            str: The default model name, or an empty string for an
                unknown provider.
        """
        match self.provider:
            case ModelProvider.OPEN_ROUTER:
                return "openrouter/free"
            case ModelProvider.GROQ:
                return "openai/gpt-oss-120b"
            case ModelProvider.GEMINI:
                return "gemini-4-hydrogen"
