"""Fashion product retrieval evaluation over precomputed vectors, with synthetic self-check."""
import argparse
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEMO = {
    "catalog":[{"sku":"red-shirt","vector":[1,0,0]},{"sku":"blue-shirt","vector":[0,1,0]},{"sku":"dress","vector":[0,0,1]}],
    "queries":[{"id":"red-text","target":"red-shirt","vector":[1,.05,0]},{"id":"dress-image","target":"dress","vector":[0,0,1]},{"id":"ambiguous","target":"red-shirt","vector":[.3,.8,0]}]
}
def cosine(a,b):
    if len(a)!=len(b) or not a:
        raise ValueError("embedding dimension mismatch")
    denom=math.sqrt(sum(x*x for x in a)*sum(x*x for x in b))
    if not denom:
        raise ValueError("zero vector")
    return sum(x*y for x,y in zip(a,b))/denom

def evaluate(data):
    catalog=data["catalog"]
    if not catalog or len({p["sku"] for p in catalog})!=len(catalog):
        raise ValueError("empty catalog or duplicate SKU")
    if not data["queries"]:
        raise ValueError("empty queries")
    rows=[]
    for query in data["queries"]:
        ranked=sorted(((p["sku"],cosine(query["vector"],p["vector"])) for p in catalog),key=lambda item:(-item[1],item[0]))
        rank=next((i for i,(sku,_) in enumerate(ranked,1) if sku==query["target"]),None)
        rows.append({"query":query["id"],"target":query["target"],"top1":ranked[0][0],"similarity":round(ranked[0][1],4),"rank":rank,"hit_at_1":rank==1,"hit_at_3":rank is not None and rank<=3,"reciprocal_rank":1/rank if rank else 0})
    n=len(rows)
    return rows,{"queries":n,"recall_at_1":sum(r["hit_at_1"] for r in rows)/n,"recall_at_3":sum(r["hit_at_3"] for r in rows)/n,"mrr":sum(r["reciprocal_rank"] for r in rows)/n}

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--input",type=Path,help="JSON catalog and query embedding vectors; omit for synthetic demo")
    parser.add_argument("--output",type=Path,default=ROOT/"fashion_demo")
    args=parser.parse_args()
    rows,summary=evaluate(json.loads(args.input.read_text(encoding="utf-8")) if args.input else DEMO)
    args.output.mkdir(parents=True,exist_ok=True)
    with (args.output/"ranks.csv").open("w",encoding="utf-8-sig",newline="") as file:
        writer=csv.DictWriter(file,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (args.output/"metrics.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
    if not args.input:
        assert rows[2]["rank"]==2 and summary["recall_at_1"]==2/3 and summary["recall_at_3"]==1
        try:
            cosine([0,0],[1,0])
        except ValueError:
            pass
        else:
            raise AssertionError("zero vectors must fail")
    print(json.dumps(summary))
