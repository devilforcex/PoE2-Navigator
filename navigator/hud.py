"""Validated display preferences for the click-through desktop HUD."""
from dataclasses import asdict, dataclass
import json

CORNERS = ("top-right", "top-left", "bottom-right", "bottom-left")


@dataclass(frozen=True)
class HudSettings:
    corner: str = "top-right"
    scale: float = 1.0
    opacity: int = 100
    compact: bool = False
    targets: bool = True
    shortcuts: bool = True

    @classmethod
    def load(cls, raw="", legacy_right=True):
        default = cls(corner="top-right" if legacy_right else "top-left")
        if not raw:
            return default
        try:
            obj = json.loads(raw)
            if not isinstance(obj, dict):
                return default
            scale = float(obj.get("scale", 1))
            opacity = int(obj.get("opacity", 100))
            return cls(corner=obj.get("corner") if obj.get("corner") in CORNERS else default.corner,
                       scale=max(.8, min(1.5, scale)), opacity=max(55, min(100, opacity)),
                       compact=obj.get("compact") is True, targets=obj.get("targets") is not False,
                       shortcuts=obj.get("shortcuts") is not False)
        except (ValueError, TypeError, OverflowError):
            return default

    def dump(self):
        return json.dumps(asdict(self))
