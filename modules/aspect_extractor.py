import re
import numpy as np
from modules.embeddings import generate_embeddings
from modules.preprocessing import clean_review_text
from modules.sentiment import LABEL_MAP, get_sentiment_pipeline

# 9 Smartphone Review Categories & Keywords
ASPECT_KEYWORDS: dict[str, list[str]] = {
    "Camera": [
        "camera", "mp", "megapixel", "wide angle", "ultrawide", "ultra wide",
        "portrait", "edge detection", "bokeh", "night", "low light", "video",
        "4k", "8k", "60fps", "30fps", "fps", "stabilization", "stabilisation",
        "ois", "eis", "selfie", "lens", "photo", "picture", "zoom", "shutter",
    ],
    "Battery & Cooling": [
        "battery", "mah", "backup", "drain", "drains", "draining", "hours",
        "screen on time", "sot", "gaming hours", "normal use", "cooling",
        "vapor chamber", "vapour chamber", "chamber cooling", "heat", "heats",
        "heating", "overheat", "overheating", "warm", "thermal", "temperature",
    ],
    "Display": [
        "display", "screen", "amoled", "oled", "lcd", "led", "ips", "120hz",
        "144hz", "90hz", "60hz", "refresh rate", "curved", "edge display",
        "brightness", "nits", "sunlight", "hdr", "resolution", "bezel", "touch",
    ],
    "OS & Updates": [
        "os", "android", "update", "updates", "security patch", "security update",
        "ui", "software", "bloatware", "ads", "bug", "bugs", "oxygenos", "miui",
        "hyperos", "one ui", "coloros", "funtouch", "stock android",
    ],
    "Processor & Gaming": [
        "processor", "chipset", "snapdragon", "mediatek", "dimensity", "exynos",
        "bionic", "antutu", "frame drop", "frame drops", "frame dropping",
        "fps drop", "lag", "lags", "lagging", "stutter", "gaming", "bgmi",
        "pubg", "genshin", "performance", "speed", "smooth", "multitasking",
    ],
    "Hardware & Charging": [
        "charging", "charger", "charge", "fast charging", "watt", "watts",
        "wireless charging", "type c", "type-c", "usb c", "type b", "micro usb",
        "full charge", "fingerprint", "in-display", "in display", "side mount",
        "side-mount", "speaker", "audio", "mic", "microphone", "haptics", "ram", "rom",
    ],
    "IP Rating & Build": [
        "ip rating", "ip68", "ip67", "ip54", "ip53", "ip69", "waterproof",
        "water resistant", "dust resistant", "splash", "build quality",
        "plastic", "glass back", "metal frame", "durability", "weight", "heavy",
    ],
    "Storage & Price Value": [
        "storage", "variant", "4gb", "6gb", "8gb", "12gb", "64gb", "128gb",
        "256gb", "512gb", "ufs", "sd card", "price", "cost", "expensive",
        "cheap", "budget", "value for money", "worth", "overpriced",
    ],
    "5G & Network": [
        "5g", "5g band", "5g bands", "bands", "network", "signal", "carrier",
        "jio", "airtel", "call quality", "call drop", "wifi", "wi-fi",
        "bluetooth", "sim", "esim", "connectivity", "hotspot",
    ],
}

# Reference descriptions used for local semantic embedding fallback
ASPECT_DESCRIPTIONS: dict[str, str] = {
    "Camera": "camera megapixels wide angle portrait edge detection night light 4k 8k 60fps video stabilization photo quality",
    "Battery & Cooling": "battery mah backup lasting hours normal use gaming hours vapor chamber cooling heating overheating",
    "Display": "display screen amoled lcd led 120hz 144hz refresh rate curved edge brightness",
    "OS & Updates": "operating system android version software security updates user interface bloatware",
    "Processor & Gaming": "processor chipset antutu score gaming performance lag frame dropping speed",
    "Hardware & Charging": "fast charging watts full charge time wireless charging type-c fingerprint in-display side mount hardware",
    "IP Rating & Build": "ip68 ip67 ip rating water dust resistance build quality durability",
    "Storage & Price Value": "ram rom storage variants 4gb 64gb 6gb 128gb 8gb 256gb price range value for money",
    "5G & Network": "5g mobile support 5g bands network signal connectivity call quality",
}

# Regex patterns to pull technical specs out of free text
SPEC_PATTERNS = [
    r"\b\d+\s*mp\b",
    r"\b[48]k\b",
    r"\b(?:30|60|120)\s*fps\b",
    r"\b\d{4,5}\s*mah\b",
    r"\b(?:60|90|120|144)\s*hz\b",
    r"\b(?:amoled|oled|lcd|led)\b",
    r"\b\d{1,3}\s*w(?:atts?)?\b",
    r"\bip\d{2}\b",
    r"\b\d+\s*gb\s*(?:/|\s+)\s*\d+\s*gb\b",
    r"\b\d+\s*gb\b",
    r"\b\d+\s*5g\s*bands?\b",
    r"\b5g\b",
    r"\btype[-\s]?[cb]\b",
    r"\bandroid\s*\d+\b",
    r"\b(?:ois|eis|antutu|vapor chamber|vapour chamber|wireless charging)\b",
]

# Factual smartphone hardware/software defects that should score negative unless negated
NEGATIVE_DEFECT_PATTERNS = [
    r"\b(?:heats?\s*up|overheat(?:s|ing)?|gets?\s*hot|thermal\s*throttl\w*)\b",
    r"\b(?:drops?\s*frames?|frame\s*drop\w*|fps\s*drop\w*|lags?|lagging|stutter\w*|hangs?|freez\w*)\b",
    r"\b(?:drains?\s*(?:too\s*)?fast|fast\s*drain|poor\s*battery|weak\s*battery)\b",
    r"\b(?:blurry|grainy|washed\s*out|poor\s*night|bad\s*low\s*light)\b",
    r"\b(?:call\s*drops?|weak\s*signal|network\s*issue\w*|bloatware|too\s*many\s*ads)\b",
    r"\b(?:slow\s*charg\w*|overpriced|not\s*worth)\b",
]

NEGATION_OVERRIDE = re.compile(
    r"\b(?:no|zero|without|never|hardly|not|doesn't|does not|didn't|did not)\s+(?:\w+\s+){0,2}",
    flags=re.IGNORECASE,
)

_ASPECT_NAMES = list(ASPECT_DESCRIPTIONS.keys())
_ASPECT_EMBEDDINGS: np.ndarray | None = None


def _get_aspect_embeddings() -> np.ndarray:
    """Compute and cache normalized embeddings for the 9 mobile categories."""
    global _ASPECT_EMBEDDINGS
    if _ASPECT_EMBEDDINGS is None:
        _ASPECT_EMBEDDINGS = generate_embeddings(list(ASPECT_DESCRIPTIONS.values()))
    return _ASPECT_EMBEDDINGS


def split_into_clauses(text: str) -> list[str]:
    """Split a free-text review into clauses around punctuation and contrast words."""
    if not text or not text.strip():
        return []

    raw_sentences = re.split(r"[.!?\n;]+", text)
    clauses: list[str] = []

    contrast_pattern = r",?\s+\b(?:but|however|although|though|whereas|while|except)\b\s+"
    for sent in raw_sentences:
        parts = re.split(contrast_pattern, sent, flags=re.IGNORECASE)
        for part in parts:
            cleaned = re.sub(r"\s+", " ", part).strip(" ,:-")
            if len(cleaned.split()) >= 2:
                clauses.append(cleaned)

    return clauses if clauses else [text.strip()]


def extract_specs(clause: str) -> str:
    """Extract technical smartphone specs mentioned in a clause."""
    found: list[str] = []
    for pattern in SPEC_PATTERNS:
        for match in re.findall(pattern, clause, flags=re.IGNORECASE):
            val = re.sub(r"\s+", " ", match).strip()
            if val.lower() not in [f.lower() for f in found]:
                found.append(val)
    return ", ".join(found)


def detect_categories(clause: str, semantic_threshold: float = 0.35) -> list[str]:
    """Detect one or more mobile categories for a clause via keywords + embedding fallback."""
    lower = f" {clause.lower()} "
    matched: list[tuple[str, int]] = []

    for category, keywords in ASPECT_KEYWORDS.items():
        hits = 0
        for kw in keywords:
            if re.search(rf"\b{re.escape(kw)}\b", lower):
                hits += 1
        if hits > 0:
            matched.append((category, hits))

    if matched:
        matched.sort(key=lambda x: x[1], reverse=True)
        return [cat for cat, _ in matched[:2]]

    clause_emb = generate_embeddings([clause])
    aspect_embs = _get_aspect_embeddings()
    sims = np.dot(aspect_embs, clause_emb[0])
    best_idx = int(np.argmax(sims))
    if float(sims[best_idx]) >= semantic_threshold:
        return [_ASPECT_NAMES[best_idx]]

    return ["General / Overall"]


def _score_texts(texts: list[str]) -> list[tuple[str, float]]:
    """Run local RoBERTa sentiment model on a list of text snippets."""
    clf = get_sentiment_pipeline()
    results = clf(texts, truncation=True, max_length=512, batch_size=16)
    scored: list[tuple[str, float]] = []
    for res in results:
        raw_label = str(res["label"]).lower()
        label = LABEL_MAP.get(raw_label, raw_label)
        score = round(float(res["score"]), 4)
        scored.append((label, score))
    return scored


def _apply_defect_override(clause: str, label: str, conf: float) -> tuple[str, float]:
    """Upgrade neutral factual hardware/software complaints to negative unless negated."""
    if label == "negative":
        return label, conf

    lower = clause.lower()
    for pat in NEGATIVE_DEFECT_PATTERNS:
        match = re.search(pat, lower)
        if match:
            prefix = lower[max(0, match.start() - 25) : match.start()]
            if not NEGATION_OVERRIDE.search(prefix):
                return "negative", max(conf, 0.80)
    return label, conf


def analyze_mobile_review(review_text: str) -> dict:
    """
    Analyze a free-text mobile review and return:
      - overall_sentiment, overall_confidence
      - aspects: list of auto-detected category, clause, detected_specs, sentiment_label, sentiment_confidence
    """
    cleaned_review = clean_review_text(review_text)
    if not cleaned_review:
        return {
            "overall_sentiment": "neutral",
            "overall_confidence": 0.0,
            "aspects": [],
        }

    clauses = split_into_clauses(cleaned_review)
    texts_to_score = [cleaned_review] + clauses
    scores = _score_texts(texts_to_score)

    overall_sentiment, overall_confidence = scores[0]
    clause_scores = scores[1:]

    aspects: list[dict] = []
    for clause, (sent_label, sent_conf) in zip(clauses, clause_scores):
        sent_label, sent_conf = _apply_defect_override(clause, sent_label, sent_conf)
        categories = detect_categories(clause)
        specs = extract_specs(clause)
        for cat in categories:
            aspects.append(
                {
                    "aspect_category": cat,
                    "extracted_clause": clause,
                    "detected_specs": specs,
                    "sentiment_label": sent_label,
                    "sentiment_confidence": sent_conf,
                }
            )

    return {
        "overall_sentiment": overall_sentiment,
        "overall_confidence": overall_confidence,
        "aspects": aspects,
    }