from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

VacancyBullet = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)
]


class VacancyDescriptionSections(BaseModel):
    model_config = ConfigDict(extra="forbid")

    requirements: list[VacancyBullet] = Field(default_factory=list, max_length=30)
    preferred_qualifications: list[VacancyBullet] = Field(
        default_factory=list, max_length=30
    )
    benefits: list[VacancyBullet] = Field(default_factory=list, max_length=30)

    @model_validator(mode="after")
    def require_candidate_information(self):
        if not any((self.requirements, self.preferred_qualifications, self.benefits)):
            raise ValueError("Condensed description contains no candidate information")
        return self
