from dataclasses import dataclass, field
from typing import Dict

@dataclass
class LiquidStateDTO:
    """Domain model representing the abstract emotional levels."""
    luminos: float = 0.5
    calmos: float = 0.5
    rushite: float = 0.5
    tensin: float = 0.5
    bondin: float = 0.5

    def to_dict(self) -> Dict[str, float]:
        return {
            "luminos": self.luminos,
            "calmos": self.calmos,
            "rushite": self.rushite,
            "tensin": self.tensin,
            "bondin": self.bondin
        }
