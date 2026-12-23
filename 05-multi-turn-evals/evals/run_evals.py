import json
import os
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from lmnr import evaluate

DATA_FOLDER = Path(__file__).parent / "data"
MAX_CONCURRENCY = 2  # keep within Gemini's free-tier requests-per-minute limit


def load_dataset(name: str) -> list[dict]:
    return json.loads((DATA_FOLDER / f"{name}.json").read_text())


def _run_case(case: dict, executor, evaluators: dict) -> tuple[dict, dict | None, dict[str, float], Exception | None]:
    try:
        output = executor(case["data"])
        case_scores: dict[str, float] = {}
        for evaluator in evaluators.values():
            case_scores.update(evaluator(output, case["target"]))
        return case, output, case_scores, None
    except Exception as error:
        return case, None, {}, error


# With a Laminar key, the results go to the Laminar dashboard, where you can
# compare one run with the last. Without one, we run the same cases here (at
# most two at a time) and print the scores, reporting any failed case instead
# of stopping the whole run.
def run_evals(group_name: str, data: list[dict], executor, evaluators: dict) -> None:
    if os.environ.get("LMNR_PROJECT_API_KEY"):
        evaluate(
            data=data,
            executor=executor,
            evaluators=evaluators,
            group_name=group_name,
            concurrency_limit=MAX_CONCURRENCY,
        )
        return

    print(f"\n{group_name} (no LMNR_PROJECT_API_KEY, so the results stay here)\n")
    scores = defaultdict(list)
    errors = 0

    with ThreadPoolExecutor(max_workers=MAX_CONCURRENCY) as pool:
        results = list(pool.map(lambda c: _run_case(c, executor, evaluators), data))

    for case, output, case_scores, error in results:
        if error is not None:
            errors += 1
            print(f"  ERROR  {case['data']['prompt']!r} -> {error}")
            continue
        picked = ", ".join(output["tool_names"]) or "no tool"
        for name, score in case_scores.items():
            scores[name].append(score)
            mark = "pass" if score == 1 else "FAIL"
            print(f"  {mark}  {name} {score:.2f}  {case['data']['prompt']!r} -> {picked}")

    print()
    for name, values in scores.items():
        print(f"  {name}: {sum(values) / len(values):.2f} average over {len(values)} cases")
    if errors:
        print(f"  errors: {errors} case(s) failed")
