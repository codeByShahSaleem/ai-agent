from agent.prompt import SYSTEM_PROMPT
from dotenv import load_dotenv
from google import genai

MODEL = "gemini-3.5-flash-lite"

load_dotenv("../.env")
client = genai.Client()


def run_agent(user_message: str) -> str:
    response = client.interactions.create(
        model=MODEL,
        system_instruction=SYSTEM_PROMPT,
        input=user_message,
        generation_config={"max_output_tokens": 20},
        store=False,
    )

    usage = response.usage
    print(
        f"[{response.status}, {usage.total_input_tokens} in, "
        f"{usage.total_thought_tokens} thinking, "
        f"{usage.total_output_tokens} out]",
        flush=True,
    )

    return response.output_text or ""
