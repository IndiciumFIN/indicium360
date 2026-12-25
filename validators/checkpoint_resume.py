"""Candidate checkpoint reuse; never grants approval."""
STAGES = ("inventory", "classification", "content_review", "pilot_mapping",
          "normative_mapping", "contract_validation", "technical_completion",
          "human_approval")

def resume(previous, current, fingerprints):
    """Return a new row, invalidating changed stages and their successors.
    fingerprints maps each stage to its applicable dependency digest.
    Missing evidence or fingerprints never permits reuse.
    """
    from copy import deepcopy
    row = deepcopy(current)
    same = (previous.get("path"), previous.get("blob_sha")) == (current.get("path"), current.get("blob_sha"))
    old = previous.get("stage_fingerprints", {})
    evidence = previous.get("evidence", [])
    row["stage_fingerprints"] = dict(fingerprints)
    row["evidence"] = []
    reusable = same
    for stage in STAGES:
        refs = [e for e in evidence if e.get("stage") == stage and e.get("ref")]
        reusable = (reusable and bool(fingerprints.get(stage))
                    and old.get(stage) == fingerprints.get(stage)
                    and previous.get("stages", {}).get(stage) == "DONE"
                    and bool(refs) and stage != "human_approval")
        row["stages"][stage] = "DONE" if reusable else "PENDING"
        if reusable:
            row["evidence"].extend(deepcopy(refs))
    row["next_action"] = next(s for s in STAGES if row["stages"][s] != "DONE")
    return row
