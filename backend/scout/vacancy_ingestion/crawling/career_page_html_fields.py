import re

_LOCATION = ("location", "勤務地", "job-location", "joblocation")
_DESCRIPTION = ("description", "summary", "excerpt")


def labelled_text(node, labels):
    for value in node.css("[class], [data-testid], [itemprop]"):
        attrs = " ".join(value.attrib.values()).lower()
        if any(label in attrs for label in labels):
            text = text_content(value)
            if text:
                return text[:4000]
    return None


def text_content(node):
    return " ".join(
        part.strip() for part in node.css("::text").getall() if part.strip()
    )


def valid_title(value):
    if not isinstance(value, str) or not 5 <= len(value.strip()) <= 180:
        return False
    return not re.search(
        r"^(apply|apply now|read more|view all|view role|view job|browse jobs|"
        r"learn more|search|login|register)$",
        value.strip(),
        re.I,
    )
