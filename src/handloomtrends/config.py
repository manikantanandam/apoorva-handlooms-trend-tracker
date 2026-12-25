"""Search terms and the attribute dictionary used to tag designs from post text.

Scope: handloom Mangalagiri sarees and dress materials, in Mangalagiri cotton and Mangalagiri pattu.
"""

# Only posts mentioning one of these (title, caption or comments) are kept. Includes common misspellings.
RELEVANCE_KEYWORDS = ["mangalagiri", "mangalgiri", "managalagiri", "mangalagri"]

# Handloom only: a post must also mention one of these, and none of EXCLUDE_KEYWORDS (power loom / machine made).
HANDLOOM_KEYWORDS = ["handloom", "hand loom", "hand-loom", "handwoven", "hand woven", "hand-woven"]
EXCLUDE_KEYWORDS = ["powerloom", "power loom", "power-loom", "machine made", "machine-made"]

# Instagram hashtags (no '#') searched through hashtag search. The API allows 30 unique hashtags per rolling 7 days.
INSTAGRAM_HASHTAGS = [
    "mangalagirisarees", "mangalagirisaree", "mangalagirihandloom", "mangalagirihandlooms",
    "mangalagirihandloomsarees", "mangalagiricotton", "mangalagiricottonsarees", "mangalagiripattu",
    "mangalagiripattusarees", "mangalagiridressmaterial", "mangalagiridressmaterials", "mangalagirifabrics",
]

# Public Instagram accounts to watch (usernames, no '@'): the accounts mission_blue_horizon follows.
# Business Discovery reads only Business/Creator accounts; personal ones are skipped with a warning.
INSTAGRAM_WATCHLIST = [
    "dlhandlooms.mangalagiri", "mangalagiricottons_backup", "dlhandlooms.oldmangalagiri",
    "prashantihandlooms06", "mkcollections.sarees", "mangalagiriweavers",
    "cnrhandloomschillapalli", "dlhandlooms.tenaliroad", "vandanahandlooms",
    "mangalagiricottons", "handlooms.swarnasarees", "cnr_handlooms",
    "goli.handlooms", "mangalagirisyamaladevihandloom", "vvrhandlooms",
    "rrhandlooms_mangalagiri", "lakshmisarees_1957_", "nandam_handlooms",
    "vvr_mangalagirihandlooms_vizag", "ramesh_handlooms_", "vastradara_handlooms",
    "gokula_handlooms__official", "smh.cvr.handlooms", "poojitha_handlooms_official_",
    "ande_ramaswamy_handlooms", "mangalagiri_ramuhandlooms", "maguvafabrics",
    "siri_handlooms_mangalagiri", "balaji_handlooms_", "jk_handloooms_mangalagiri_",
    "gouthamhandloomhouse", "varahihandlooms", "pattusareesbysai",
    "kallamkalpana", "bnr.handlooms", "mbr_handlooms_mangalagiri",
    "sahasra_handlooms_1967", "cmrhandlooms_", "kk_handlooms_mangalagiri",
    "spln_handlooms_mangalagiri", "labelsujana", "usha_saree_mandir",
    "goliveeraswamyhandlooms", "jyoshna_handlooms", "houseofdhaara_threadmeetsstyle",
    "samskruthi_sarees",
]

# Free-text queries used on YouTube.
YOUTUBE_QUERIES = [
    "mangalagiri handloom saree", "mangalagiri handloom cotton saree", "mangalagiri handloom pattu saree",
    "mangalagiri handloom dress material", "mangalagiri handloom cotton dress material",
    "mangalagiri handloom pattu dress material", "mangalagiri handloom nizam border saree", "mangalagiri handloom",
]

# Facebook has no public search; list the Page IDs to follow (needs Page Public Content Access).
FACEBOOK_PAGES: list[str] = []

# Attribute dictionary: category -> canonical name -> keywords found in lowercased text.
ATTRIBUTES: dict[str, dict[str, list[str]]] = {
    "product": {
        "Saree": ["saree", "sari"],
        "Dress material": ["dress material", "salwar material", "churidar material", "kurta material", "unstitched"],
    },
    "fabric": {
        "Mangalagiri cotton": ["cotton"],
        "Mangalagiri pattu": ["pattu", "silk"],
    },
    "colour": {
        "Red": ["red", "maroon", "crimson"], "Green": ["green", "emerald", "olive"],
        "Blue": ["blue", "navy", "teal", "turquoise"], "Yellow": ["yellow", "mustard", "turmeric"],
        "Pink": ["pink", "magenta", "rani pink"], "Orange": ["orange", "rust", "peach"],
        "Purple": ["purple", "violet", "lavender"], "Black": ["black"],
        "White": ["white", "off-white", "cream", "ivory"], "Grey": ["grey", "gray", "silver"],
        "Gold": ["gold", "golden", "zari"],
    },
    "motif": {
        "Nizam border": ["nizam border", "nizam"], "Temple border": ["temple border", "temple"],
        "Zari border": ["zari border", "zari"], "Checks": ["checks", "check", "checked"],
        "Stripes": ["stripes", "striped", "stripe"], "Peacock": ["peacock", "mayil"],
        "Floral": ["floral", "flower", "butta", "buta"], "Paisley": ["paisley", "mango motif", "kalga"],
        "Ikat": ["ikat", "ikkat"], "Kalamkari": ["kalamkari"],
    },
}

# Google Trends (search interest in India), relative to ANCHOR (= 100). Searches for the narrower terms (pattu,
# cotton, dress material) are too rare to register on Google Trends, so only terms with measurable volume are listed.
TREND_ANCHOR = "mangalagiri"
TREND_KEYWORDS = [
    "mangalagiri saree", "mangalagiri sarees", "mangalagiri cotton saree",
    "mangalagiri silk saree", "mangalagiri pattu", "mangalagiri cotton",
]

# Platforms shown on the dashboard even when they returned nothing, so a gap is visible.
PLATFORMS = ["youtube", "instagram"]
