import hashlib
import pathlib
from dataclasses import dataclass
import yaml

ROOT = pathlib.Path(__file__).parent / "prompts"

@dataclass(frozen=True)
class Prompt:
    name: str
    version: str
    system: str
    user_template: str
    settings: dict
    sha: str                      # hash of the full file content

    def render_user(self, **variables) -> str:
        text = self.user_template
        for key, value in variables.items():
            text = text.replace("{{" + key + "}}", str(value))   # safe: no format() surprises
        return text

    @property
    def tag(self) -> str:         # what you log with every call
        return f"{self.name}@{self.version}#{self.sha[:8]}"

def load(name: str, version: str) -> Prompt:
    path = ROOT / name / f"v{version}.yaml"
    raw = path.read_bytes()
    data = yaml.safe_load(raw)
    return Prompt(name=data["name"], version=str(data["version"]),
                  system=data["system"], user_template=data["user_template"],
                  settings=data.get("settings", {}),
                  sha=hashlib.sha256(raw).hexdigest())