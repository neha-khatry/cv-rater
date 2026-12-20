import asyncio
import sys
from eval.cases import CASES
from app.services.scorer import score_cv

async def main() -> int:
    results = {}
    for name, cv in CASES.items():
        results[name] = await score_cv(cv)

    print(f"{'case':<12} {'overall':>7}   sections")
    for name, r in results.items():
        secs = "  ".join(f"{s.section[:4]}={s.score}" for s in r.sections)
        print(f"{name:<12} {r.overall_score:>7}   {secs}")

    def sec(case: str, section: str) -> int:
        return next(s.score for s in results[case].sections if s.section == section)

    checks = [
        ("strong > average overall", results["strong"].overall_score > results["average"].overall_score),
        ("average > weak overall", results["average"].overall_score > results["weak"].overall_score),
        ("strong - weak >= 15 points", results["strong"].overall_score - results["weak"].overall_score >= 15),
        ("strong projects >= 7", sec("strong", "projects") >= 7),
        ("weak projects <= 3", sec("weak", "projects") <= 3),
        ("weak skills <= 4", sec("weak", "skills") <= 4),
        ("missing projects scores exactly 0", sec("no_projects", "projects") == 0),
        ("strong skills >= average skills", (sec("strong", "skills") or 0) >= (sec("average", "skills") or 0)),
        ("strong skills - weak skills >= 4", (sec("strong", "skills") or 0) - (sec("weak", "skills") or 0) >= 4),
    ]

    print()
    for label, ok in checks:
        print(("PASS  " if ok else "FAIL  ") + label)

    failed = sum(not ok for _, ok in checks)
    print(f"\n{len(checks) - failed}/{len(checks)} passed")
    return 1 if failed else 0

sys.exit(asyncio.run(main()))