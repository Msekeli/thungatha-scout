from pydantic import BaseModel, Field

from scout.ai.ai_request import AIRequest
from scout.ai.ai_runtime import execute_ai_request

_PROMPT = (
    "Is this image the official logo or wordmark of {employer}? Reject photographs, "
    "people, buildings, products, screenshots, banners, social cards, illustrations "
    "and other brands. Return JSON with is_logo, confidence (0-1), and reason."
)


class LogoAssessment(BaseModel):
    is_logo: bool
    confidence: float = Field(ge=0, le=1)
    reason: str = Field(max_length=240)


def rasterize_svg_for_ai(image: bytes) -> bytes:
    import cairosvg

    def reject_external_resource(url, resource_type):
        raise ValueError("External SVG resources are not allowed")

    return cairosvg.svg2png(
        bytestring=image,
        output_width=512,
        output_height=512,
        url_fetcher=reject_external_resource,
    )


def assess_logo_with_ai(image, mime, employer, settings) -> LogoAssessment:
    request = AIRequest(
        prompt=_PROMPT.format(employer=employer),
        image=image,
        image_mime_type=mime,
        output_schema=LogoAssessment,
        max_output_tokens=256,
    )
    response = execute_ai_request(request, settings)
    if not isinstance(response.structured_output, LogoAssessment):
        raise ValueError("AI returned no valid logo assessment")
    return response.structured_output
