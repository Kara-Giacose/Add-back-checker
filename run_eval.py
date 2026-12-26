"""Compare the checker with the expected answers. Usage: python eval/run_eval.py [--ai]"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from addback.check import check  # noqa: E402


def run(ai=False):
    score = {}
    for name, spec in json.loads((ROOT / "eval/answers.json").read_text(encoding="utf-8")).items():
        s = score.setdefault(spec["group"], {"right": 0, "total": 0, "too_generous": 0, "misses": []})
        try:
            got = {i["label"]: i for i in check(ROOT / "samples" / name, ai=ai, images=False)["items"]}
        except Exception as e:
            got = {}; print(f"{name}: {e}")
        for label, (verdict, kept) in spec["answers"].items():
            item = got.get(label); s["total"] += 1
            if item and item["verdict"] == verdict and abs(item["kept"] - kept) < 1:
                s["right"] += 1
            else:
                s["misses"].append(f"{name}: {label}: expected {verdict}, got {item['verdict'] if item else 'nothing'}")
                s["too_generous"] += bool(item and item["kept"] > kept + 1)
    return score


if __name__ == "__main__":
    for group, s in run("--ai" in sys.argv).items():
        print(f"\n{group}: {s['right']} of {s['total']} right; {s['too_generous']} mistakes gave the seller too much credit")
        print("\n".join("  " + m for m in s["misses"]))
