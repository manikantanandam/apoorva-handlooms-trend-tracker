"""Search terms and the attribute dictionary used to tag designs from post text.

Scope: handloom Mangalagiri sarees and dress materials, in Mangalagiri cotton and Mangalagiri pattu.
"""

# Only posts mentioning one of these (title, caption or comments) are kept. Includes common misspellings.
RELEVANCE_KEYWORDS = ["mangalagiri", "mangalgiri", "managalagiri", "mangalagri", "మంగళగిరి"]

# Handloom only: a post must also mention one of these, and none of EXCLUDE_KEYWORDS (power loom / machine made).
# Telugu words (చేనేత = handloom) are matched too; text is read with zero-width joiners removed.
HANDLOOM_KEYWORDS = ["handloom", "hand loom", "hand-loom", "handwoven", "hand woven", "hand-woven", "చేనేత",
                     "హ్యాండ్లూమ్"]
EXCLUDE_KEYWORDS = ["powerloom", "power loom", "power-loom", "machine made", "machine-made", "పవర్ లూమ్", "పవర్లూమ్"]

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
    "మంగళగిరి చేనేత చీరలు",
]
# The 3-hourly pulse scan searches only these (each search costs 100 of YouTube's 10,000 daily quota units).
PULSE_YOUTUBE_QUERIES = YOUTUBE_QUERIES[:2]

# Facebook has no public search; list the Page IDs to follow (needs Page Public Content Access).
FACEBOOK_PAGES: list[str] = []

# Attribute dictionary: category -> canonical name -> keywords found in lowercased text.
ATTRIBUTES: dict[str, dict[str, list[str]]] = {
    "product": {
        "Saree": ["saree", "sari", "చీర"],
        "Dress material": ["dress material", "salwar material", "churidar material", "kurta material", "unstitched",
                           "డ్రెస్ మెటీరియల్"],
    },
    "fabric": {
        "Mangalagiri cotton": ["cotton", "కాటన్"],
        "Mangalagiri pattu": ["pattu", "silk", "పట్టు", "సిల్క్"],
    },
    "colour": {
        "Red": ["red", "maroon", "crimson", "ఎరుపు", "ఎర్ర", "మెరూన్"],
        "Green": ["green", "emerald", "olive", "ఆకుపచ్చ", "గ్రీన్"],
        "Blue": ["blue", "navy", "teal", "turquoise", "నీలం", "నీలి", "బ్లూ"],
        "Yellow": ["yellow", "mustard", "turmeric", "పసుపు", "ఎల్లో"],
        "Pink": ["pink", "magenta", "rani pink", "పింక్", "గులాబీ"],
        "Orange": ["orange", "rust", "peach", "ఆరెంజ్", "నారింజ"],
        "Purple": ["purple", "violet", "lavender", "పర్పుల్", "ఊదా"], "Black": ["black", "నలుపు", "బ్లాక్"],
        "White": ["white", "off-white", "cream", "ivory", "తెలుపు", "తెల్ల", "వైట్"],
        "Grey": ["grey", "gray", "silver", "గ్రే", "బూడిద"],
        "Gold": ["gold", "golden", "zari", "బంగారు", "గోల్డ్", "జరీ"],
    },
    "border": {
        "Nizam border": ["nizam border", "nizam", "నిజాం"], "Gap border": ["gap border"],
        "Temple border": ["temple border", "temple", "టెంపుల్"], "Zari border": ["zari border", "gold border", "silver border"],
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
        "Checks": ["checks", "check body", "checked", "check saree", "చెక్స్", "గళ్ళ"],
        "Stripes": ["stripes", "striped", "stripe body"],
        "Butta / buti": ["butta", "buta", "buti", "booti", "బుట్టా", "బుట్టి"],
        "Ikat": ["ikat", "ikkat", "ఇక్కత్"], "Kalamkari": ["kalamkari", "కలంకారీ"],
        "Printed": ["digital print", "block print", "printed body", "patola print"],
        "Jacquard / self design": ["jacquard", "self design", "self weave"],
    },
    "pallu": {
        "Plain pallu": ["plain pallu"], "Zari / rich pallu": ["zari pallu", "rich pallu", "heavy pallu", "big pallu"],
        "Contrast pallu": ["contrast pallu"], "Butta pallu": ["butta pallu", "buta pallu"],
        "Stripes pallu": ["stripe pallu", "stripes pallu"], "Checks pallu": ["checks pallu"],
        "Tassels": ["tassel", "tassels", "kuchu", "కుచ్చు"], "Peacock pallu": ["peacock pallu"],
        "Kalamkari pallu": ["kalamkari pallu"], "Ikat pallu": ["ikat pallu"], "Patola pallu": ["patola pallu"],
        "Traditional pallu": ["traditional pallu"],
    },
    "motif": {
        "Peacock": ["peacock", "mayil", "నెమలి"], "Floral": ["floral", "flower", "పూల"], "Paisley": ["paisley", "mango motif", "kalga"],
        "Geometric": ["geometric"],
    },
}

# Colour of a specific part, found from phrases like "maroon border", "yellow colour pallu" or "ఎరుపు బోర్డర్".
COLOUR_PARTS = ["body", "border", "pallu"]
PART_WORDS = {"body": ["body", "బాడీ"], "border": ["border", "బోర్డర్"], "pallu": ["pallu", "పల్లు", "కొంగు"]}
COLOUR_WORDS = ["colour", "color", "రంగు"]  # optional word between the colour and the part
# Category order on the dashboard and in the alert card.
CATEGORY_ORDER = ["product", "fabric", "price", "colour", "photo colour", "body colour", "body", "border colour", "border",
                  "pallu colour", "pallu", "motif"]
# Pairs of categories whose combinations are reported ("which border goes with which body").
COMBOS = [("body", "border"), ("border", "pallu"), ("body", "pallu"), ("fabric", "border"), ("colour", "border"),
          ("fabric", "price")]
# A comment showing buying intent (asks the price, wants it, asks how to order, asks for a product) names one of
# these. English, Telugu and Telugu written in English ("entha", "kavali", "pettandi" = please put up).
INTENT_KEYWORDS = [
    "price", "cost", "rate", "how much", "entha", "enta", "available", "availability", "stock", "i want", "want this",
    "need", "kavali", "kaavali", "order", "booking", "buy", "link", "website", "whatsapp", "number", "contact", "dm",
    "delivery", "shipping", "courier", "cod", "upload", "pettandi",
    "ధర", "రేటు", "ఎంత", "కాస్ట్", "కావాలి", "ఆర్డర్", "బుకింగ్", "నంబర్", "డెలివరీ", "పెట్టండి",
]

# Prices quoted in a title or caption ("₹699", "Rs. 1,200", "Price : 2900/-"). The lowest one is the post's price
# (offer price over MRP, starting price of a range). Amounts outside PRICE_RANGE are blouse pieces or not prices.
PRICE_RANGE = (300, 50000)
PRICE_BANDS = [(1000, "Under ₹1,000"), (2000, "₹1,000–1,999"), (3500, "₹2,000–3,499"), (6000, "₹3,500–5,999"),
               (None, "₹6,000+")]  # (upper bound, exclusive; label)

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
