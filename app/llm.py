import os
import time
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from pydantic import ValidationError

load_dotenv()


class LLMOutputError(Exception):
    pass


class DailyLimitError(LLMOutputError):
    pass


def get_llm(temperature: float = 0) -> ChatOpenAI:
    return ChatOpenAI(
        model=os.getenv("OPENROUTER_MODEL"),
        base_url="https://openrouter.ai/api/v1",
        api_key=os.getenv("OPENROUTER_API_KEY"),
        temperature=temperature,
        max_retries=1,
        timeout=40,
    )


async def invoke_structured(runnable, inputs, attempts: int = 3):
    for attempt in range(1, attempts + 1):
        start = time.perf_counter()
        try:
            result = await runnable.ainvoke(inputs)
        except ValidationError as e:
            print(f"[llm] attempt {attempt}/{attempts}: invalid structure ({e.error_count()} error(s)), retrying")
            continue
        except Exception as e:
            if "free-models-per-day" in str(e):
                raise DailyLimitError("Free daily request limit reached. Try again after the daily reset.") from e
            print(f"[llm] attempt {attempt}/{attempts}: {type(e).__name__} after {time.perf_counter() - start:.0f}s, retrying")
            if attempt == attempts:
                raise
            continue
        if result is not None:
            print(f"[llm] ok in {time.perf_counter() - start:.1f}s")
            return result
        print(f"[llm] attempt {attempt}/{attempts}: no structured output, retrying")
    raise LLMOutputError("Model failed to return valid structured output after retries")
