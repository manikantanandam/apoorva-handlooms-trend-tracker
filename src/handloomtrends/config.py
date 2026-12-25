"""Search terms and the attribute dictionary used to tag designs from post text."""

# Hashtags (no '#') searched on Instagram; Graph API allows 30 unique hashtags per 7 days.
HASHTAGS = [
    "handloomsaree", "handloomsarees", "pochampallysaree", "ikatsaree", "kanchipuramsilk",
    "banarasihandloom", "gadwalsaree", "narayanpetsaree", "venkatagirisaree", "mangalagirisaree",
    "uppadasaree", "dharmavaramsaree", "chanderisaree", "maheshwarisaree", "linensaree",
    "jamdanisaree", "kotadoriasaree", "khadicottonsaree",
]

# Free-text queries used on YouTube.
YOUTUBE_QUERIES = [
    "handloom saree", "handloom saree collection", "pochampally ikat saree",
    "handloom cotton saree new designs", "kanchipuram handloom silk saree",
    "gadwal narayanpet venkatagiri saree",
]

# Facebook has no public search; list the Page IDs to follow (needs Page Public Content Access).
FACEBOOK_PAGES: list[str] = []

# Attribute dictionary: category -> canonical name -> keywords found in lowercased text.
ATTRIBUTES: dict[str, dict[str, list[str]]] = {
    "weave": {
        "Pochampally ikat": ["pochampally", "pochampalli", "ikat", "ikkat"],
        "Kanchipuram": ["kanchipuram", "kanjivaram", "kanjeevaram"],
        "Banarasi": ["banarasi", "banaras", "benarasi"],
        "Gadwal": ["gadwal"],
        "Narayanpet": ["narayanpet", "narayanpeth"],
        "Venkatagiri": ["venkatagiri"],
        "Mangalagiri": ["mangalagiri"],
        "Uppada": ["uppada"],
        "Dharmavaram": ["dharmavaram"],
        "Chanderi": ["chanderi"],
        "Maheshwari": ["maheshwari"],
        "Jamdani": ["jamdani"],
        "Kota doria": ["kota doria", "kotadoria"],
        "Khadi": ["khadi"],
        "Linen": ["linen"],
        "Mul cotton": ["mul mul", "mulmul", "mul cotton"],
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
        "Temple border": ["temple border", "temple"], "Peacock": ["peacock", "mayil"],
        "Floral": ["floral", "flower", "butta", "buta"], "Geometric": ["geometric", "checks", "check", "stripes", "striped"],
        "Paisley": ["paisley", "mango motif", "kalga"], "Tribal": ["tribal", "madhubani", "kalamkari"],
    },
    "fabric": {
        "Pure cotton": ["pure cotton", "cotton"], "Silk": ["silk", "pattu"],
        "Silk cotton": ["silk cotton", "silk-cotton"], "Tussar": ["tussar", "tasar"],
        "Linen": ["linen"],
    },
}

# Google Trends (search interest in India). Compared against ANCHOR in every batch of 4 so levels are comparable.
TREND_ANCHOR = "handloom saree"
TREND_KEYWORDS = [
    "pochampally saree", "kanchipuram saree", "banarasi saree", "gadwal saree",
    "narayanpet saree", "venkatagiri saree", "mangalagiri saree", "uppada saree",
    "dharmavaram saree", "chanderi saree", "maheshwari saree", "jamdani saree",
    "khadi saree", "linen saree", "ikat saree", "kota doria saree",
]
