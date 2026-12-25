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
    if not isinstance(current, dict) or not isinstance(current.get("stages"), dict):
        raise ValueError("INVALID_CURRENT_CHECKPOINT")
    if not isinstance(fingerprints, dict):
        raise ValueError("INVALID_FINGERPRINTS")
    previous = previous if isinstance(previous, dict) else {}
    row = deepcopy(current)
    same = all(isinstance(current.get(k), str) and current[k].strip() and previous.get(k) == current[k] for k in ("path", "blob_sha"))
    old = previous.get("stage_fingerprints", {})
    evidence = previous.get("evidence", [])
    old = old if isinstance(old, dict) else {}
    evidence = evidence if isinstance(evidence, list) else []
    previous_stages = previous.get("stages", {})
    previous_stages = previous_stages if isinstance(previous_stages, dict) else {}
    row["stage_fingerprints"] = dict(fingerprints)
    row["evidence"] = []
    reusable = same
    for stage in STAGES:
        refs = [e for e in evidence if isinstance(e, dict) and e.get("stage") == stage and isinstance(e.get("ref"), str) and e["ref"].strip()]
        reusable = (reusable and isinstance(fingerprints.get(stage), str) and bool(fingerprints[stage].strip())
                    and old.get(stage) == fingerprints.get(stage)
                    and previous_stages.get(stage) == "DONE"
                    and bool(refs) and stage != "human_approval")
        row["stages"][stage] = "DONE" if reusable else "PENDING"
        if reusable:
            row["evidence"].extend(deepcopy(refs))
    row["next_action"] = next(s for s in STAGES if row["stages"][s] != "DONE")
    return row
