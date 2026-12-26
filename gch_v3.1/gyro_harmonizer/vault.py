"""Loads the Core Four, the logic seeds and the two advisors. A missing or broken file stops here and says so."""
import json
import re
from pathlib import Path


class VaultError(RuntimeError):
    pass


def _load(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as problem:
        raise VaultError(f"Cannot read {path}: {problem}") from problem
    if not isinstance(data, dict):
        raise VaultError(f"{path} is not in the expected form")
    return data


def _one(root: Path, name: str) -> Path:
    found = sorted(p for p in root.rglob(name) if p.is_file())
    if len(found) != 1:
        raise VaultError(f"Missing from the vault: {name}" if not found else
                         f"More than one {name} in the vault: {[str(p) for p in found]}")
    return found[0]


def _version(text) -> tuple:
    return tuple(int(n) for n in re.findall(r"\d+", str(text)))


def find(node, key: str):
    """The first value stored under this key, however deep it sits."""
    if isinstance(node, dict):
        if key in node:
            return node[key]
        node = list(node.values())
    if isinstance(node, list):
        for item in node:
            got = find(item, key)
            if got is not None:
                return got
    return None


def terms(node) -> dict:
    """Every named idea in a seed file, with what the file says about it."""
    out = {}
    if isinstance(node, dict):
        if isinstance(node.get("term"), str):
            out[node["term"]] = str(node.get("definition") or "")
        for value in node.values():
            out.update(terms(value))
    elif isinstance(node, list):
        for item in node:
            out.update(terms(item))
    return out


class Vault:
    def __init__(self, root, config: dict):
        root = Path(root)
        if not root.is_dir():
            raise VaultError(f"No vault at {root}")
        self.skgs = {n: self._skg(root, n, config["skg_version"]) for n in config["core_four"]}
        versions = {n: str(s["version"]) for n, s in self.skgs.items()}
        if len(set(versions.values())) != 1:
            raise VaultError(f"The four SKGs are not the same version: {versions}")
        self.skg_version = next(iter(versions.values()))
        self.seeds = {n: _load(_one(root, f)) for n, f in config["logic_seeds"].items()}
        self.advisors = {n: _load(_one(root, f)) for n, f in config["advisors"].items()}

    @staticmethod
    def _skg(root: Path, name: str, wanted: str) -> dict:
        found = {}
        for path in sorted(root.rglob("*.json")):
            if "skg" in path.name.lower() and name in path.name.lower():
                skg = _load(path)
                if not skg.get("version") or not skg.get("examinations") or not skg.get("concepts"):
                    raise VaultError(f"{path.name} is missing its version, concepts or examinations")
                if _version(skg["version"]) in found:
                    raise VaultError(f"Two copies of the {name} SKG version {skg['version']}")
                found[_version(skg["version"])] = skg
        if not found:
            raise VaultError(f"No SKG for {name} in the vault")
        if wanted == "newest":
            return found[max(found)]
        if _version(wanted) not in found:
            raise VaultError(f"No {name} SKG version {wanted} in the vault")
        return found[_version(wanted)]
