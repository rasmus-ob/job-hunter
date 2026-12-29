import re

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PERSONAL_NUMBER = re.compile(r"(?<!\d)(?:19|20)?\d{6}[-+]\d{4}(?!\d)")
PHONE = re.compile(r"(?<!\d)\+\d(?:[ -]?\d){8,12}(?!\d)|(?<!\d)0\d(?:[ -]?\d){7,8}(?!\d)")

REMOVED = "[borttaget]"


def remove_contact_details(text: str) -> str:
    """Remove details the AI does not need. Names and addresses are not found."""
    for pattern in (EMAIL, PERSONAL_NUMBER, PHONE):
        text = pattern.sub(REMOVED, text)
    return text


def clean_documents(documents: dict[str, str]) -> list[dict[str, str]]:
    """Prepare documents for the AI, without contact details."""
    return [
        {"file": remove_contact_details(name), "text": remove_contact_details(text)}
        for name, text in documents.items()
    ]


def find_contact_details(text: str) -> list[str]:
    """Return the first email and phone number. Later ones may belong to references."""
    text = PERSONAL_NUMBER.sub("", text)
    found = (EMAIL.search(text), PHONE.search(text))
    return [match.group() for match in found if match]
