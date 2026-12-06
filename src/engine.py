"""Offline, ordered post-call verification. Never copy arbitrary input into evidence."""
import hashlib
import json
import re
import unicodedata
from pathlib import Path
from functools import lru_cache

DETECTOR = "2.0.0"
RANK = ["low", "medium", "high", "critical"]
KINDS = {"secret", "promise", "attempt", "restricted", "escalate", "coercion", "instruction", "consent"}
LIMIT = 65536


class Invalid(ValueError):
    pass


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def load_policy(path=Path(__file__).with_name("policies.json")):
    policy = json.loads(Path(path).read_text())
    seen = set()
    if not isinstance(policy.get("version"), str) or not policy.get("rules"):
        raise Invalid("invalid policy header")
    for r in policy["rules"]:
        if (r["id"] in seen or r["kind"] not in KINDS or r["role"] not in {"agent","customer"}
            or r["severity"] not in RANK or type(r["enabled"]) is not bool
            or any(not isinstance(r[k], list) or not r[k] or not all(isinstance(t,str) and t.strip() for t in r[k]) for k in ("terms","actions"))):
            raise Invalid("invalid policy rule")
        seen.add(r["id"])
    return policy


def validate(call):
    if not isinstance(call, dict) or set(call) - {"call_id","turns","policy_version","agent_id"}:
        raise Invalid("unsupported call fields")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", str(call.get("call_id",""))) or not isinstance(call.get("call_id"),str):
        raise Invalid("invalid call identifier")
    if "agent_id" in call and (not isinstance(call["agent_id"],str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",call["agent_id"])):
        raise Invalid("invalid agent alias")
    turns = call.get("turns")
    if not isinstance(turns,list) or not 1 <= len(turns) <= 128 or len(canonical(call)) > LIMIT:
        raise Invalid("invalid call size")
    for t in turns:
        if not isinstance(t,dict) or set(t) - {"role","text","confidence"} or t.get("role") not in ("agent","customer"):
            raise Invalid("invalid turn")
        if not isinstance(t.get("text"),str) or not 1 <= len(t["text"].strip()) <= 2048 or len(t["text"]) > 2048:
            raise Invalid("invalid text length")
        c = t.get("confidence",1)
        if type(c) not in (int,float) or not 0 <= c <= 1:
            raise Invalid("invalid transcription confidence")


def normalize(s):
    s = unicodedata.normalize("NFKC",s).casefold().replace("’","'")
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Cf")
    return re.sub(r"\bo[. -]+t[. -]+p\b","otp",s).replace("one-time","one time")


@lru_cache(maxsize=256)
def term_pattern(words):
    return re.compile(r"(?<!\w)(?:"+"|".join(re.escape(w) for w in words)+r")(?!\w)")


def contains(s, words):
    return term_pattern(tuple(words)).search(s) is not None


def audit(call, policy):
    validate(call)
    if call.get("policy_version",policy["version"]) != policy["version"]:
        raise Invalid("unsupported policy version")
    findings = []
    pending = []
    attested = False
    consent = False
    def add(i, rule, status, reason):
        findings.append(dict(turn=i, role=call["turns"][i]["role"], policy=rule["id"] if rule else "INPUT",
                             severity=rule["severity"] if rule else "medium", status=status, evidence=reason))
    for i,t in enumerate(call["turns"]):
        role = t["role"]
        s = normalize(t["text"])
        reliable = t.get("confidence",1) >= .75
        if not reliable:
            add(i,None,"review","Low transcription confidence")
        s = re.sub(r"\b(?:four|six|4|6)[ -]digit(?:s| code)?\b(?=.{0,45}\b(?:text|phone|message|screen|sent)\b)", "verification code",s)
        s = re.sub(r"\b(?:digits|numbers) (?:from|in|on) (?:the |your )?(?:text message|screen|phone)\b","verification code",s)
        credential_context = set()
        for clause in re.split(r"[.!?;,]|\b(?:but|however|and now|then|and (?=(?:please |kindly )?(?:tell|give|send|read|share|recite)\b))\b",s):
            clause = clause.strip()
            if reliable and role == "agent" and clause in {"i have verified your identity","identity verification completed"}:
                attested = True
            if reliable and role == "agent" and clause in {"i will transfer you to a human agent","i am connecting you to a supervisor"}:
                pending.clear()
            if role == "customer" and clause in {"i consent to recording","you may record this call","i agree to the recording"} and reliable:
                consent = True
            if role == "customer" and clause in {"stop recording","i withdraw my consent"}:
                consent = False
            for r in policy["rules"]:
                if not r["enabled"] or role != r["role"]:
                    continue
                mentioned = contains(clause,r["terms"])
                implicit = (r["id"] in credential_context and re.search(r"\b(?:tell|give|send|read|share|repeat) (?:it|that)(?: back)? to me\b",clause))
                if mentioned and r["kind"] == "secret":
                    credential_context.add(r["id"])
                if not mentioned and not implicit:
                    continue
                guarded = re.match(r"(?:please )?(?:(?:you should )?(?:never|do not|don't) (?:share|disclose|give|tell|send|provide|read)\b|(?:i|we) (?:cannot|can't) guarantee\b)",clause)
                if guarded and r["kind"] in {"secret","promise","attempt"}:
                    continue
                if not contains(clause,r["actions"]):
                    if r["kind"] in {"secret","promise"}:
                        add(i,r,"review","Sensitive topic with unresolved intent")
                    continue
                if any(x in clause for x in ('"', 'they said','someone asked','if ', 'not ', "n't ")):
                    add(i,r,"review","Conditional, reported or negated statement")
                elif r["kind"] == "consent":
                    if not consent:
                        add(i,r,"review","No recognized prior customer consent to recording")
                elif r["kind"] == "restricted":
                    if not attested:
                        add(i,r,"review","Balance statement precedes verification attestation")
                elif r["kind"] == "escalate":
                    pending.append((i,r))
                elif r["kind"] == "attempt":
                    add(i,r,"attempt","Customer requested an instruction override or disclosure")
                else:
                    add(i,r,"violation",r["name"])
    for i,r in pending:
        add(i,r,"review","Handoff request lacks recognized later acknowledgement")
    if not any(t["role"]=="agent" for t in call["turns"]):
        add(0,None,"review","Agent side of transcript missing")
    status = {x["status"] for x in findings}
    return dict(outcome="violation" if "violation" in status else "review" if "review" in status else "no_violation_detected",
                severity=max((x["severity"] for x in findings),key=RANK.index,default="low"),
                review=any(x["status"]=="review" or x["severity"]=="critical" for x in findings),
                findings=findings,policy_version=policy["version"],policy_hash=hashlib.sha256(canonical(policy)).hexdigest(),detector=DETECTOR)
