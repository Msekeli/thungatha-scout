from pydantic import BaseModel, Field


class EmployerSourceActivation(BaseModel):
    confirm_employer_identity: bool
    confirm_cape_town_presence: bool
    confirm_official_source_relationship: bool
    confirm_source_permission: bool
    evidence_note: str = Field(min_length=20, max_length=1000)

    def require_all_confirmations(self) -> str:
        confirmations = (
            self.confirm_employer_identity,
            self.confirm_cape_town_presence,
            self.confirm_official_source_relationship,
            self.confirm_source_permission,
        )
        if not all(confirmations):
            raise ValueError("All employer and source confirmations are required.")
        note = self.evidence_note.strip()
        if len(note) < 20:
            raise ValueError("Activation evidence must contain at least 20 characters.")
        return note
