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
# The 3-hourly pulse scan searches only these (each search costs 100 of YouTube's 10,000 daily quota units).
PULSE_YOUTUBE_QUERIES = YOUTUBE_QUERIES[:2]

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
    "border": {
        "Nizam border": ["nizam border", "nizam"], "Gap border": ["gap border"],
        "Temple border": ["temple border", "temple"], "Zari border": ["zari border", "gold border", "silver border"],
        "Thread border": ["thread border", "thread weaving border"], "Contrast border": ["contrast border"],
        "Small border": ["small border", "thin border", "narrow border"],
        "Wide border": ["big border", "wide border", "broad border", "heavy border", "rich border"],
        "Double border": ["double border"], "Checks border": ["checks border", "check border"],
        "Kanchi border": ["kanchi border"], "Pochampally border": ["pochampally border", "pochampalli border"],
        "Gadwal border": ["gadwal border"], "Patola border": ["patola border"],
        "Peacock border": ["peacock border", "peacock work border"], "Printed border": ["printed border"],
        "No border": ["no border", "without border", "borderless", "plain border"],
    },
    "body": {
        "Plain body": ["plain body", "plain saree", "plain cotton", "solid colour", "solid color"],
        "Checks": ["checks", "check body", "checked", "check saree"],
        "Stripes": ["stripes", "striped", "stripe body"],
        "Butta / buti": ["butta", "buta", "buti", "booti"],
        "Ikat": ["ikat", "ikkat"], "Kalamkari": ["kalamkari"],
        "Printed": ["digital print", "block print", "printed body", "patola print"],
        "Jacquard / self design": ["jacquard", "self design", "self weave"],
    },
    "pallu": {
        "Plain pallu": ["plain pallu"], "Zari / rich pallu": ["zari pallu", "rich pallu", "heavy pallu", "big pallu"],
        "Contrast pallu": ["contrast pallu"], "Butta pallu": ["butta pallu", "buta pallu"],
        "Stripes pallu": ["stripe pallu", "stripes pallu"], "Checks pallu": ["checks pallu"],
        "Tassels": ["tassel", "tassels", "kuchu"], "Peacock pallu": ["peacock pallu"],
        "Kalamkari pallu": ["kalamkari pallu"], "Ikat pallu": ["ikat pallu"], "Patola pallu": ["patola pallu"],
        "Traditional pallu": ["traditional pallu"],
    },
    "motif": {
        "Peacock": ["peacock", "mayil"], "Floral": ["floral", "flower"], "Paisley": ["paisley", "mango motif", "kalga"],
        "Geometric": ["geometric"],
    },
}

# Colour of a specific part, found from phrases like "maroon border" or "yellow colour pallu".
COLOUR_PARTS = ["body", "border", "pallu"]
# Category order on the dashboard and in the alert card.
CATEGORY_ORDER = ["product", "fabric", "colour", "body colour", "body", "border colour", "border",
                  "pallu colour", "pallu", "motif"]
# Pairs of categories whose combinations are reported ("which border goes with which body").
COMBOS = [("body", "border"), ("border", "pallu"), ("body", "pallu"), ("fabric", "border"), ("colour", "border")]
# Words ignored when listing the phrases people use before "border", "pallu" or "body".
PHRASE_STOPWORDS = ["the", "and", "with", "for", "our", "your", "new", "this", "that", "its", "has", "have", "from",
                    "all", "any", "one", "two", "get", "see", "in", "of", "to", "on", "a", "an", "is", "are", "or",
                    "at", "by", "we", "you", "it", "as", "no", "per", "each", "every", "same"]

# Google Trends (search interest in India), relative to ANCHOR (= 100). Searches for the narrower terms (pattu,
# cotton, dress material) are too rare to register on Google Trends, so only terms with measurable volume are listed.
TREND_ANCHOR = "mangalagiri"
TREND_KEYWORDS = [
    "mangalagiri saree", "mangalagiri sarees", "mangalagiri cotton saree",
    "mangalagiri silk saree", "mangalagiri pattu", "mangalagiri cotton",
]

# Platforms shown on the dashboard even when they returned nothing, so a gap is visible.
PLATFORMS = ["youtube", "instagram"]
