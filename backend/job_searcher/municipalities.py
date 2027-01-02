import requests

TAXONOMY_URL = "https://taxonomy.api.jobtechdev.se/v1/taxonomy/main/concepts"


def fetch_municipalities() -> dict[str, str]:
    """Return the code for each municipality name. Raises requests.RequestException."""
    response = requests.get(TAXONOMY_URL, params={"type": "municipality"}, timeout=20)
    response.raise_for_status()

    return {
        item["taxonomy/preferred-label"]: item["taxonomy/id"] for item in response.json()
    }
