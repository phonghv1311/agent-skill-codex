"""Measure deterministic context assembly on four representative local fixtures."""

from pathlib import Path
from statistics import median
import sys
from time import perf_counter_ns


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "ai-os-context" / "scripts"))
from context_tool import estimate, optimize


CASES = {
    "vibe": (
        "Build a desktop TSV viewer with a read-only mode.",
        "The viewer opens the supplied TSV and displays 25 rows. It writes no files.",
        "Opened TSV, displayed 25 rows, and wrote no files.",
    ),
    "dev": (
        "Fix the date parser regression in the existing report app.",
        "The dates 2026-08-01 and 2026-11-30 pass the regression tests.",
        "Regression tests passed for 2026-08-01 and 2026-11-30.",
    ),
    "work": (
        "Reconcile the invoice totals and create a one-page report.",
        "The invoice total is 1200 USD, including a 50 USD adjustment.",
        "Reconciled 1200 USD, including the 50 USD adjustment.",
    ),
    "content": (
        "Localize the attached audio story for Japanese viewers.",
        "The Japanese title and thumbnail use the same character name, 春子.",
        "Verified Japanese title and thumbnail use 春子.",
    ),
}


def section(text, category="reference"):
    return {"category": category, "text": text}


def read_skill(name):
    folder = ROOT / "skills" / (name if name.startswith(("ai-os-", "auto-")) else f"ai-os-{name}")
    return "\n".join(p.read_text(encoding="utf-8") for p in sorted(folder.rglob("*.md")))


def assemble(name, on_demand, compact, selective):
    task, fact, short = CASES[name]
    shared = section((ROOT / "global" / "AGENTS.md").read_text(encoding="utf-8"), "protected")
    available = sorted(path.name for path in (ROOT / "skills").iterdir())
    selected = [name, "auto-ui-ux-designer"] if name == "vibe" else [name]
    guidance = [section(read_skill(skill)) for skill in (selected if on_demand else available)]
    reference = section(fact)
    payload = [section(task, "protected"), shared, *guidance, reference, reference.copy(), reference.copy()]
    segments = optimize(payload)["segments"] if selective else payload
    preserved = all(segment in segments for segment in payload)
    response = short if compact else f"Here is the result of the requested task. {short} The referenced check is complete."
    return estimate(segments), estimate([section(response)]), preserved


def main():
    print("| Profile | Input est. | Output est. | Total est. | Median ms per 4 tasks | Coverage |")
    print("| --- | ---: | ---: | ---: | ---: | ---: |")
    for label, *flags in (
        ("Baseline", False, False, False),
        ("On-demand skills", True, False, False),
        ("Compact response", False, True, False),
        ("Selective deduplication", False, False, True),
        ("Combined", True, True, True),
    ):
        elapsed = []
        for _ in range(20):
            start = perf_counter_ns()
            results = [assemble(name, *flags) for name in CASES]
            elapsed.append((perf_counter_ns() - start) / 1_000_000)
        inputs, outputs, covered = map(sum, zip(*results))
        print(f"| {label} | {inputs} | {outputs} | {inputs + outputs} | {median(elapsed):.2f} | {covered}/{len(CASES)} |")


if __name__ == "__main__":
    main()
