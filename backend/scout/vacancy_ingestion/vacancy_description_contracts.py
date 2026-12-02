from pydantic import BaseModel, ConfigDict, Field, model_validator


class VacancyBullet(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, max_length=500)
    evidence: str = Field(min_length=8, max_length=500)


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
