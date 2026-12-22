"""
Awards. TMDB does not have them, so we ask Wikidata: the free database behind
Wikipedia. It is written by volunteers, so big awards are usually there,
but the list is not always complete.
"""

import logging
import re

from backend.tmdb_client import client

logger = logging.getLogger("cinematch.awards")

WIKIDATA_URL = "https://query.wikidata.org/sparql"

# SPARQL is a query language, like SQL but for connected facts.
# P166 = "award received", P585 = "point in time".
QUERY = """
SELECT ?awardLabel (MIN(YEAR(?date)) AS ?year) WHERE {
  wd:%s p:P166 ?statement.
  ?statement ps:P166 ?award.
  OPTIONAL { ?statement pq:P585 ?date. }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en,mul". }
}
GROUP BY ?awardLabel
"""

# The awards most people know go first.
FAMOUS = ["Academy Award", "Golden Globe", "Emmy", "British Academy", "BAFTA", "Palme d'Or"]


def get_awards(wikidata_id):
    # The id goes into the query, so make sure it really is an id ("Q42")
    # and not some text that could change the query (an "injection" attack).
    if not re.fullmatch(r"Q\d+", wikidata_id):
        raise ValueError("Bad Wikidata id")

    response = client.get(
        WIKIDATA_URL,
        params={"query": QUERY % wikidata_id, "format": "json"},
        # Wikidata asks programs to say what they are.
        headers={"User-Agent": "movie-site/1.0 (python-httpx)"},
    )
    response.raise_for_status()

    awards = []
    for row in response.json()["results"]["bindings"]:
        name = row.get("awardLabel", {}).get("value", "")
        if not name or re.fullmatch(r"Q\d+", name):
            continue   # no English name
        year = row.get("year", {}).get("value")
        awards.append({"name": name, "year": int(year) if year else None})

    def order(award):
        famous = next((i for i, word in enumerate(FAMOUS) if word in award["name"]), len(FAMOUS))
        return (famous, award["name"])

    return sorted(awards, key=order)
