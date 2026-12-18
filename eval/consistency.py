import asyncio
import sys
from eval.cases import CASES
from app.services.scorer import score_cv

async def main(case: str, runs: int) -> int:
    scores = []
    for i in range(runs):
        r = await score_cv(CASES[case])
        scores.append(r.overall_score)
        print(f"run {i + 1}: overall={r.overall_score}")
    spread = max(scores) - min(scores)
    print(f"\nspread = {spread} points")
    ok = spread <= 10
    print("PASS  spread <= 10" if ok else "FAIL  spread <= 10")
    return 0 if ok else 1

case = sys.argv[1] if len(sys.argv) > 1 else "average"
runs = int(sys.argv[2]) if len(sys.argv) > 2 else 3
sys.exit(asyncio.run(main(case, runs)))