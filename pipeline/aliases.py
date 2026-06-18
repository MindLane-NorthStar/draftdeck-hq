"""School-name crosswalk: PFR-style college names (as they appear in the v1
roster) -> CFBD / common names (as they appear in CFBD team + recruiting data).

Starts from the small map in apex_feature_coverage.py and extends it by a few
dozen schools to close the residual name-only vs name+school gap the Stage A
probe surfaced. Keys and values are compared AFTER norm_school() (lowercased,
punctuation-stripped), so entries here are already in normalized form.
"""

SCHOOL_ALIASES = {
    # --- from the Stage A coverage script ---
    "southern california": "usc",
    "ole miss": "mississippi",
    "pitt": "pittsburgh",
    "miami fl": "miami",
    "miami oh": "miami ohio",
    "texas am": "texas a&m",
    "louisiana state": "lsu",
    "central florida": "ucf",
    "brigham young": "byu",
    "nc state": "north carolina state",
    "uconn": "connecticut",

    # --- abbreviations / alternate forms ---
    "usf": "south florida",
    "smu": "southern methodist",
    "tcu": "texas christian",
    "utep": "texas el paso",
    "utsa": "texas san antonio",
    "uab": "alabama birmingham",
    "ucf": "ucf",
    "byu": "byu",
    "lsu": "lsu",
    "vt": "virginia tech",
    "fsu": "florida state",
    "uga": "georgia",
    "unc": "north carolina",
    "ucla": "ucla",
    "fau": "florida atlantic",
    "fiu": "florida international",
    "umass": "massachusetts",

    # --- directional / state-name normalizations ---
    "northern illinois": "northern illinois",
    "southern miss": "southern mississippi",
    "southern mississippi": "southern mississippi",
    "western michigan": "western michigan",
    "eastern michigan": "eastern michigan",
    "central michigan": "central michigan",
    "western kentucky": "western kentucky",
    "eastern kentucky": "eastern kentucky",
    "middle tennessee state": "middle tennessee",
    "middle tennessee": "middle tennessee",
    "appalachian state": "app state",
    "louisiana lafayette": "louisiana",
    "louisiana monroe": "louisiana monroe",
    "ul lafayette": "louisiana",
    "ul monroe": "louisiana monroe",
    "louisiana tech": "louisiana tech",
    "san jose state": "san jose state",
    "san diego state": "san diego state",
    "fresno state": "fresno state",
    "boise state": "boise state",
    "north carolina state": "north carolina state",
    "mississippi state": "mississippi state",
    "washington state": "washington state",
    "oregon state": "oregon state",
    "arizona state": "arizona state",
    "florida state": "florida state",
    "ohio state": "ohio state",
    "penn state": "penn state",
    "michigan state": "michigan state",
    "kansas state": "kansas state",
    "iowa state": "iowa state",
    "oklahoma state": "oklahoma state",
    "texas tech": "texas tech",
    "georgia tech": "georgia tech",
    "virginia tech": "virginia tech",

    # --- service academies / apostrophe + ampersand forms ---
    "texas a m": "texas a&m",
    "texas am kingsville": "texas a&m kingsville",
    "miami ohio": "miami ohio",
    "hawaii": "hawai i",          # CFBD renders Hawai'i
    "hawai i": "hawai i",
    "st johns": "st john s",
}
