import re

# Emails, Swedish personal identity numbers and phone numbers
CONTACT_DETAILS = re.compile(
    r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"
    r"|(?<!\d)(?:19|20)?\d{6}[-+]\d{4}(?!\d)"
    r"|(?<!\d)\+\d(?:[ -]?\d){8,12}(?!\d)"
    r"|(?<!\d)0\d(?:[ -]?\d){7,8}(?!\d)"
)


def remove_contact_details(text: str) -> str:
    """Remove details the AI does not need. Names and addresses are not found."""
    return CONTACT_DETAILS.sub("[borttaget]", text)
