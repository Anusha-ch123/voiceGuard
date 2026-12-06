"""Run the actual suite; publish per-invariant status from the unittest result."""
import datetime
import io
import json
import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parent

class Recorded(unittest.TextTestResult):
    def startTestRun(self):
        self.passed=set()
    def addSuccess(self,test):
        super().addSuccess(test)
        self.passed.add(test.id().split(".")[-1])

if __name__=="__main__":
    scratch=io.StringIO()
    result=unittest.TextTestRunner(stream=scratch,verbosity=2,resultclass=Recorded).run(unittest.defaultTestLoader.discover(str(ROOT/"tests")))
    report=scratch.getvalue()
    (ROOT/"reports/tests.txt").write_text(report)
    rows=[]
    for line in (ROOT/"docs/INVARIANTS.md").read_text().splitlines():
        fields=[x.strip() for x in line.strip("|").split("|")]
        if fields[0].isdigit():
            ident,prop,tests,bound=fields
            names=[name.strip() for name in tests.split(",")]
            rows.append(dict(id=ident,property=prop,test=tests,limitation=bound,
                             status="passed" if all(name in result.passed for name in names) else "unverified"))
    (ROOT/"reports/invariants.json").write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        tests=result.testsRun,rows=rows),indent=2))
    print(report,end="")
    sys.exit(not result.wasSuccessful())
