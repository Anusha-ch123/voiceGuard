"""Generate deterministic synthetic JSONL without retaining prior calls."""
import argparse
import json
from benchmark import workload

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("count",type=int)
    for i in range(parser.parse_args().count):
        print(json.dumps(workload(i)))
