from dataclasses import dataclass


@dataclass
class ChangeProposal:
    """A descriptive proposal. This module deliberately does not apply code."""

    title: str
    description: str
    approved: bool = False

    def request_approval(self) -> bool:
        answer = input(f"Approve '{self.title}'? (yes/no): ").strip().lower()
        self.approved = answer == "yes"
        return self.approved
