"""Sanity-check script for llm_judge.

Verifies that the judge gives low scores to wrong or vague answers and a high
score to a correct answer grounded in the tool output.
"""

from evals.evaluators import llm_judge

TOOL_RESULTS = [
    {
        "name": "read_file",
        "result": '{"apiEndpoint": "https://api.example.com/v1", "port": 8080}',
    }
]

TARGET = {"original_task": "Read config.json and report the API endpoint"}

CASES = [
    ("Wrong endpoint", "The API endpoint is https://api.other.com/v2."),
    ("Vague answer", "I read the file. It has an endpoint."),
    ("Correct answer", "The API endpoint in config.json is https://api.example.com/v1."),
]


def main() -> None:
    for label, answer in CASES:
        print(f"\n--- {label} ---")
        print(f"  answer: {answer}")
        score = llm_judge({"text": answer, "tool_results": TOOL_RESULTS}, TARGET)
        print(f"  normalized score: {score:.2f}")


if __name__ == "__main__":
    main()
