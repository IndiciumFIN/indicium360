"""Material scope check for remediation commits after the authorization checkpoint."""
import re
from fnmatch import fnmatchcase

def validate_scope(message, paths, policy):
    matches = re.findall(r"^Activities: (.+)$", message, re.M)
    if len(matches) != 1:
        return ["missing or ambiguous Activities trailer"]
    ids = [x.strip() for x in matches[0].split(",")]
    if len(ids) != len(set(ids)) or any(i not in policy["activities"] for i in ids):
        return ["unknown or duplicate activity"]
    allowed = [pattern for i in ids for pattern in policy["activities"][i]]
    return ["unauthorized path: "+p for p in sorted(paths) if not any(fnmatchcase(p, pattern) for pattern in allowed)]
