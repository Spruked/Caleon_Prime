"""The evidence landscape: what the Epistemic Gravity Field organizes for the organs downstream.

Every piece of evidence keeps its own identity, provenance and relations. Nothing is
averaged or summed, and supporting and contradicting evidence sit side by side. This organizes; it decides nothing.

The 32^3 field in space_field.py blends neighbouring cubes, so it cannot hold items apart. It is not used here.
"""
import re

BEARINGS = ("for", "against")


def key(claim: str) -> str:
    return " ".join(re.findall(r"[a-z0-9']+", claim.lower()))


class Landscape:
    def __init__(self):
        self.items = []

    def add(self, claim, bearing, source):
        if bearing not in BEARINGS:
            raise ValueError(f"evidence must be for or against, not {bearing!r}")
        for item in self.items:
            if item["key"] == key(claim) and item["bearing"] == bearing:
                if source not in item["sources"]:
                    item["sources"].append(source)  # heard again: one item, both origins kept
                return item
        item = {"id": f"e{len(self.items) + 1}", "claim": str(claim).strip().rstrip("."), "key": key(claim),
                "bearing": bearing, "sources": [source]}
        self.items.append(item)
        return item

    def organized(self):
        """Copies of the items, each naming the ids that pull the other way."""
        return [{**item, "sources": list(item["sources"]),
                 "opposes": [o["id"] for o in self.items if o["bearing"] != item["bearing"]]}
                for item in self.items]
