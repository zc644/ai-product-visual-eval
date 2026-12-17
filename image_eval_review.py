"""Batch review tool inspired by VIEScore (SC / PQ / overall)."""
import argparse
import csv
import html
import json
import math
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEMO = [
    dict(case="shirt-01", model="model-A", prompt="white background; keep red shirt", scores=[8, 9, math.sqrt(72)]),
    dict(case="shirt-01", model="model-B", prompt="white background; keep red shirt", scores=[4, 8, math.sqrt(32)]),
    dict(case="dress-02", model="model-A", prompt="retain dress pattern", scores=[7, 8, math.sqrt(56)]),
    dict(case="dress-02", model="model-B", prompt="retain dress pattern", scores=[8, 8, 8]),
    dict(case="bag-03", model="model-B", prompt="keep original logo", error="request timeout"),
    dict(case="bag-03", model="model-A", prompt="keep original logo", scores=[12, 6, 8]),
]

def score_rows(records):
    results = []
    for record in records:
        row = {key: record[key] for key in ("case", "model", "prompt")}
        try:
            if record.get("error"):
                raise ValueError(record["error"])
            sc, pq, overall = [float(v) for v in record["scores"]]
            if not all(math.isfinite(v) and 0 <= v <= 10 for v in (sc, pq, overall)):
                raise ValueError("score outside [0, 10]")
            row.update(sc=sc, pq=pq, overall=overall, status="review" if min(sc,pq)<6 else "pass", error="")
        except (KeyError, ValueError, TypeError) as exc:
            row.update(sc="", pq="", overall="", status="error", error=str(exc))
        results.append(row)
    return results

def report(rows, dest):
    dest.mkdir(parents=True, exist_ok=True)
    fields = ["case","model","prompt","sc","pq","overall","status","error"]
    with (dest/"results.csv").open("w",encoding="utf-8-sig",newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    summary = {}
    for model in sorted({r["model"] for r in rows}):
        subset = [r for r in rows if r["model"] == model]
        valid = [r["overall"] for r in subset if r["status"] != "error"]
        summary[model] = {"cases":len(subset),"pass":sum(r["status"]=="pass" for r in subset),"review":sum(r["status"]=="review" for r in subset),"error":sum(r["status"]=="error" for r in subset),"mean_valid":round(statistics.mean(valid),3) if valid else None}
    (dest/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
    table = "<table border='1'><thead><tr>"+"".join(f"<th>{key}</th>" for key in fields)+"</tr></thead><tbody>"
    for row in rows:
        table += "<tr>"+"".join(f"<td>{html.escape(str(row[key]))}</td>" for key in fields)+"</tr>"
    (dest/"review.html").write_text("<!doctype html><meta charset='utf-8'><title>Image evaluation review</title><h1>Image evaluation review</h1><p>Scores are imported; fixture reports are synthetic.</p>"+table+"</tbody></table>",encoding="utf-8")
    return summary

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, help="JSONL with case, model, prompt, scores or error; omit for synthetic replay")
    parser.add_argument("--output", type=Path, default=ROOT/"evaluation_demo")
    args=parser.parse_args()
    rows=score_rows([json.loads(line) for line in args.input.read_text(encoding="utf-8").splitlines() if line.strip()] if args.input else DEMO)
    output=report(rows,args.output)
    if not args.input:
        assert len(rows)==6 and sum(row["status"]=="error" for row in rows)==2
        assert output["model-B"]["review"]==1 and output["model-A"]["pass"]==2
    print(json.dumps(output,ensure_ascii=False))
