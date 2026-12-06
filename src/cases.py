"""Review state transitions. Persist only a controlled reason vocabulary."""
TRANSITIONS = {
    "open": {"under_review","confirmed","dismissed","resolved"},
    "under_review": {"confirmed","dismissed","resolved"},
    "confirmed": {"resolved","open"},
    "dismissed": {"open"},
    "resolved": {"open"},
}
REASONS = ("Evidence supports finding","Context explains finding","Escalated to operations",
           "Corrective action complete","Additional evidence requested","Investigation started")
