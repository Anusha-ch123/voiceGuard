"""Labels are authored independently of predictions; review participates in all metrics."""
import json
from collections import Counter
from pathlib import Path
from src.engine import audit,load_policy

ROOT=Path(__file__).resolve().parent
def evaluate():
    policy=load_policy()
    matrix=Counter()
    counts=Counter()
    by_policy={}
    subsets={}
    errors=[]
    items=json.loads((ROOT/"data/final-evaluation.json").read_text())
    for i,(group,turns,expected,ids) in enumerate(items):
        record=dict(call_id=f"eval-{i}",turns=[dict(zip(("role","text"),t.split(":",1))) for t in turns])
        r=audit(record,policy)
        predicted=r["outcome"]
        matrix[expected,predicted]+=1
        actual=expected=="violation"
        positive=predicted=="violation"
        counts[("tp" if positive else "fn") if actual else ("fp" if positive else "tn")]+=1
        counts["review"]+=r["review"]
        counts["review_outcome"]+=predicted=="review"
        counts["correct"]+=predicted==expected
        found={f["policy"] for f in r["findings"] if f["status"]=="violation"}
        for pid in set(ids)|found:
            a=by_policy.setdefault(pid,dict(tp=0,fp=0,fn=0))
            a["tp" if pid in ids and pid in found else "fn" if pid in ids else "fp"]+=1
        critical={rule["id"] for rule in policy["rules"] if rule["severity"]=="critical"}&set(ids)
        counts["critical"]+=len(critical)
        counts["critical_hits"]+=len(critical&found)
        ss=subsets.setdefault(group,{"correct":0,"cases":0})
        ss["cases"]+=1
        ss["correct"]+=expected==predicted
        if expected!=predicted or set(ids)!=found:
            errors.append(dict(case=i+1,turns=turns,expected=expected,predicted=predicted,expected_policies=ids,found=sorted(found)))
    n=len(items)
    tp,tn,fp,fn=(counts[k] for k in ("tp","tn","fp","fn"))
    return dict(n=n,tp=tp,tn=tn,fp=fp,fn=fn,precision=tp/(tp+fp),recall=tp/(tp+fn),
                f1=2*tp/(2*tp+fp+fn),accuracy=counts["correct"]/n,binary_accuracy=(tp+tn)/n,
                fpr=fp/(fp+tn),fnr=fn/(fn+tp),review_required_rate=counts["review"]/n,
                decisive_outcome_rate=1-counts["review_outcome"]/n,critical_recall=counts["critical_hits"]/counts["critical"],
                by_policy=by_policy,subsets=subsets,errors=errors,
                matrix=[dict(expected=a,predicted=b,n=v) for (a,b),v in sorted(matrix.items())])
if __name__=="__main__":
    report=evaluate()
    (ROOT/"reports/quality.json").write_text(json.dumps(report,indent=2))
    print(json.dumps({k:v for k,v in report.items() if isinstance(v,(int,float))},indent=2))
