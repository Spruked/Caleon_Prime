"""Loads the Core Four, the logic seeds and the two advisors. A missing or broken file stops here and says so."""
import json
from pathlib import Path


class VaultError(RuntimeError):
    pass


def _one(root: Path, pattern: str) -> Path:
    found = sorted(p for p in root.rglob(pattern) if p.is_file())
    if not found:
        raise VaultError(f"Missing from the vault: {pattern}")
    if len(found) > 1:
        raise VaultError(f"More than one {pattern} in the vault: {[str(p) for p in found]}")
    return found[0]


def _load(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as problem:
        raise VaultError(f"Cannot read {path}: {problem}") from problem


def essence(seed, limit: int = 700) -> str:
    """What a seed file says about its own way of reasoning, in the file's own words."""
    said = []

    def take(value):
        if isinstance(value, str) and len(value) > 12 and value not in said:
            said.append(value)

    def walk(node):
        if isinstance(node, dict):
            name = node.get("term") or node.get("phrase") or node.get("name")
            for key in ("definition", "explanation", "statement", "description"):
                if isinstance(node.get(key), str):
                    take(f"{name}: {node[key]}" if name else node[key])
            for key, value in node.items():
                if key in ("learning_principles", "principles") and isinstance(value, list):
                    for v in value:
                        take(v)
                elif key in ("core_concepts", "entries", "axioms", "core_principles", "logic_framework",
                             "pattern_templates", "recognition_patterns") or (isinstance(value, dict) and
                                                                               "statement" in value):
                    walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(seed)
    text = ""
    for s in said:
        if len(text) + len(s) > limit:
            break
        text += s.rstrip(".") + ". "
    return text.strip()


class Vault:
    def __init__(self, root, config: dict):
        root = Path(root)
        if not root.is_dir():
            raise VaultError(f"No vault at {root}")
        self.skgs = {}
        for name in config["core_four"]:
            skg = _load(_one(root, f"*{name}*_v{config['skg_version']}.json"))
            if not skg.get("examinations") or skg.get("version") != config["skg_version"]:
                raise VaultError(f"The {name} SKG is not a complete version {config['skg_version']}")
            self.skgs[name] = skg
        self.seeds = {n: self._words(root, f) for n, f in config["logic_seeds"].items()}
        self.advisors = {n: self._words(root, f) for n, f in config["advisors"].items()}

    @staticmethod
    def _words(root: Path, file: str) -> str:
        words = essence(_load(_one(root, file)))
        if not words:
            raise VaultError(f"{file} has nothing in it that describes a way of reasoning")
        return words
