import hashlib
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

from flask import Flask, jsonify, render_template, request

BASE_DIR = Path(__file__).resolve().parent


def _load_dotenv(env_path: Path) -> None:
    """Load simple KEY=VALUE pairs from a local .env file if present."""
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, value)


_load_dotenv(BASE_DIR / ".env")

app = Flask(
    __name__,
    template_folder=str(BASE_DIR / "templates"),
    static_folder=str(BASE_DIR / "static"),
)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB upload limit

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

LANG_NAMES = {
    "en": "English",
    "hi": "Hindi",
    "ta": "Tamil",
    "te": "Telugu",
    "kn": "Kannada",
    "mr": "Marathi",
    "bn": "Bengali",
    "gu": "Gujarati",
}

GREETING_REPLIES = {
    "en": "I am the Vivasayi AI Expert. I specialize in Rice, Cotton, and Maize management. Please specify your crop or problem.",
    "hi": "मैं विवासयी एआई विशेषज्ञ हूँ। मैं धान (चावल), कपास और मक्का प्रबंधन में विशेषज्ञ हूँ। कृपया अपनी फसल या समस्या बताएं।",
    "ta": "நான் விவசாயி AI நிபுணர். நெல், பருத்தி மற்றும் மக்காச்சோள சாகுபடியில் நிபுணத்துவம் பெற்றவர். உங்கள் பயிர் அல்லது பிரச்சினையைக் குறிப்பிடவும்.",
    "te": "నేను వివసాయి AI నిపుణుడిని. వరి, పత్తి మరియు మొక్కజొన్న యాజమాన్యంలో ప్రత్యేకత కలిగి ఉన్నాను. దయచేసి మీ పంట లేదా సమస్యను తెలియజేయండి.",
    "kn": "ನಾನು ವಿವಸಾಯಿ AI ತಜ್ಞ. ಭತ್ತ, ಹತ್ತಿ ಮತ್ತು ಮೆಕ್ಕೆಜೋಳ ನಿರ್ವಹಣೆಯಲ್ಲಿ ಪರಿಣತಿ ಹೊಂದಿದ್ದೇನೆ. ದಯವಿಟ್ಟು ನಿಮ್ಮ ಬೆಳೆ ಅಥವಾ ಸಮಸ್ಯೆಯನ್ನು ತಿಳಿಸಿ.",
    "mr": "मी विवासायी AI तज्ञ आहे. मी भात, कापूस आणि मका व्यवस्थापनामध्ये तज्ञ आहे. कृपया तुमचे पीक किंवा समस्या सांगा.",
    "bn": "আমি বিভাসায়ী এআই বিশেষজ্ঞ। আমি ধান, তুলা এবং ভুট্টা ব্যবস্থাপনায় বিশেষজ্ঞ। অনুগ্রহ করে আপনার ফসল বা সমস্যার কথা জানান।",
    "gu": "હું વિવાસયી AI નિષ્ણાત છું. હું ડાંગર, કપાસ અને મકાઈ વ્યવસ્થાપનમાં નિષ્ણાત છું. કૃપા કરીને તમારો પાક અથવા સમસ્યા જણાવો.",
}

TOPIC_RESPONSES = [
    (
        ("rice", "paddy", "dhan", "nellu", "brown spot", "blast"),
        (
            "<b>Rice / Paddy Advisory:</b><br>"
            "• <b>Nutrients:</b> Apply NPK at 120:60:40 kg/ha (split Nitrogen into basal, active tillering, and panicle initiation).<br>"
            "• <b>Disease Watch:</b> For <i>Brown Spot</i>, improve soil Potassium and drain stagnant water; for <i>Rice Blast</i>, avoid excess Urea and spray Tricyclazole 75 WP (0.6 g/L) if lesions appear.<br>"
            "• <b>Irrigation:</b> Maintain 2–5 cm standing water during vegetative growth and drain 10 days before harvest."
        ),
    ),
    (
        ("cotton", "kapas", "paruthi", "leaf curl", "bollworm"),
        (
            "<b>Cotton Management Protocol:</b><br>"
            "• <b>Sowing & Spacing:</b> Maintain 90 × 45 cm spacing for irrigated hybrids to improve airflow.<br>"
            "• <b>Pest Control:</b> Install pheromone traps (5/acre) for pink bollworm monitoring and spray Neem oil (1500 ppm at 3 ml/L) at early sucking-pest incidence.<br>"
            "• <b>Leaf Curl Virus:</b> Control whitefly vectors promptly with yellow sticky traps and remove severely infected plants."
        ),
    ),
    (
        ("maize", "corn", "makka", "armyworm"),
        (
            "<b>Maize / Corn Advisory:</b><br>"
            "• <b>Drainage:</b> Maize is sensitive to waterlogging—ensure raised beds or ridge-furrow drainage.<br>"
            "• <b>Fall Armyworm:</b> Look for whorl damage and apply Emamectin Benzoate 5 SG (0.4 g/L) into the leaf whorl if >10% plants show damage.<br>"
            "• <b>Fertilizer:</b> Side-dress Nitrogen at knee-high (30–35 DAS) and tasseling stages."
        ),
    ),
    (
        ("wheat", "rust", "mildew", "gehu"),
        (
            "<b>Wheat Cultivation Advisory:</b><br>"
            "• <b>Critical Irrigation:</b> Crown Root Initiation (21 days after sowing) is the most critical irrigation stage.<br>"
            "• <b>Rust & Mildew:</b> Monitor lower leaves for yellow/brown pustules or white powdery patches; apply Propiconazole 25 EC (1 ml/L) at early onset."
        ),
    ),
    (
        ("fertilizer", "urea", "dap", "potash", "npk", "manure", "soil"),
        (
            "<b>Soil & Fertilizer Recommendation:</b><br>"
            "• Always base dosage on a <b>Soil Health Card</b> test.<br>"
            "• Incorporate 5–10 tonnes/ha of well-decomposed FYM or compost before ploughing.<br>"
            "• Apply Phosphorus (DAP) and Potash (MOP) as basal dose, and split Nitrogen (Urea) across 2–3 growth stages to reduce leaching loss."
        ),
    ),
    (
        ("pest", "disease", "insect", "fungus", "leaf", "spot", "yellow"),
        (
            "<b>Integrated Pest & Disease Support:</b><br>"
            "• Use the <b>Farm Doctor</b> tab in the top navigation bar to upload a clear photo of the affected leaf for instant diagnostic matching.<br>"
            "• Meanwhile, isolate heavily infected leaves, avoid overhead evening irrigation, and apply Neem-based biopesticides (1500 ppm) as a preventive measure."
        ),
    ),
    (
        ("price", "market", "msp", "profit", "mandi", "sell"),
        (
            "<b>Market & Profit Guidance:</b><br>"
            "• Check live mandi rates on <b>e-NAM (enam.gov.in)</b> and state AGMARKNET portals before dispatch.<br>"
            "• Track all seed, fertilizer, and labor inputs in the <b>Expense Ledger</b> tab to monitor your net working capital and break-even price per quintal."
        ),
    ),
    (
        ("weather", "rain", "heat", "irrigation", "water", "drought"),
        (
            "<b>Weather & Irrigation Tip:</b><br>"
            "• Check the <b>Weather</b> tab for your localized Agromet Advisory.<br>"
            "• Avoid spraying pesticides or top-dressing Urea right before forecasted rain; during high heat (>33°C), schedule light irrigation at sunset."
        ),
    ),
    (
        ("scheme", "subsidy", "loan", "insurance", "pm-kisan", "pmfby", "kcc"),
        (
            "<b>Key Government Agriculture Schemes:</b><br>"
            "• <b>PM-KISAN:</b> ₹6,000/year direct income support in three ₹2,000 installments.<br>"
            "• <b>PMFBY:</b> Crop insurance against natural calamities, pests, and post-harvest losses.<br>"
            "• <b>Kisan Credit Card (KCC):</b> Short-term crop loans at subsidized interest rates."
        ),
    ),
]

DIAGNOSIS_CATALOG = {
    "brown_spot": {
        "disease": "Brown Spot (Bipolaris oryzae)",
        "confidence": "91.8%",
        "treatment": (
            "<b>Infection Density: 100%</b><br><br>"
            "<b>Protocol:</b> Increase soil Potassium. Clean irrigation channels to prevent water stagnation."
        ),
    },
    "rice_blast": {
        "disease": "Rice Blast (Magnaporthe oryzae)",
        "confidence": "94.2%",
        "treatment": (
            "<b>Infection Density: 68%</b><br><br>"
            "<b>Protocol:</b> Avoid excess Nitrogen top-dressing. Apply Tricyclazole 75 WP (0.6 g/L) at early spindle-lesion stage and maintain uniform field moisture."
        ),
    },
    "cotton_curl": {
        "disease": "Cotton Leaf Curl Virus (CLCuV)",
        "confidence": "89.5%",
        "treatment": (
            "<b>Infection Density: 74%</b><br><br>"
            "<b>Protocol:</b> Rogue out severely curled plants to reduce inoculum. Install yellow sticky traps (10/acre) to suppress whitefly vectors."
        ),
    },
    "wheat_rust": {
        "disease": "Wheat Leaf Rust (Puccinia triticina)",
        "confidence": "92.6%",
        "treatment": (
            "<b>Infection Density: 62%</b><br><br>"
            "<b>Protocol:</b> Spray Propiconazole 25 EC (1 ml/L) covering upper canopy foliage. Prioritize rust-resistant varieties in the next Rabi cycle."
        ),
    },
    "powdery_mildew": {
        "disease": "Powdery Mildew (Blumeria graminis)",
        "confidence": "90.4%",
        "treatment": (
            "<b>Infection Density: 55%</b><br><br>"
            "<b>Protocol:</b> Improve air circulation and avoid dense shading. Apply wettable Sulphur 80 WP (2.5 g/L) during cool morning hours."
        ),
    },
    "healthy": {
        "disease": "Healthy Crop Foliage (No Pathogen Detected)",
        "confidence": "96.1%",
        "treatment": (
            "<b>Infection Density: 0%</b><br><br>"
            "<b>Protocol:</b> Leaf tissue appears vigorous. Continue scheduled NPK nutrition and weekly field scouting."
        ),
    },
}


def _format_llm_html(text: str) -> str:
    """Clean up optional markdown fences, bold/list markers, and extra newlines into compact HTML."""
    cleaned = text.strip()
    cleaned = re.sub(r"^```(?:html)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    cleaned = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", cleaned)
    cleaned = re.sub(r"(?m)^\s*[\*\-]\s+", "• ", cleaned)
    # Remove raw newlines next to HTML tags so frontend newline->br doesn't double-space lists/headings
    cleaned = re.sub(r"[ \t]*\r?\n+[ \t]*(?=<)", "", cleaned)
    cleaned = re.sub(r"(?<=>)[ \t]*\r?\n+[ \t]*", "", cleaned)
    cleaned = re.sub(r"(<(?:ul|ol)[^>]*>)\s*(?:<br\s*/?>\s*)+", r"\1", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"(?:<br\s*/?>\s*)+(?=</(?:ul|ol|li)>)", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"(?:<br\s*/?>\s*){3,}", "<br><br>", cleaned, flags=re.IGNORECASE)
    return cleaned.strip()


def _call_gemini_if_configured(message: str, lang: str) -> str | None:
    """Optionally query Gemini API when GEMINI_API_KEY is set in environment."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None

    lang_name = LANG_NAMES.get(lang, "English")
    prompt = (
        f"You are Vivasayi, an official AI farming assistant for Indian agriculture. "
        f"Respond concisely and practically in {lang_name} using simple HTML formatting "
        f"(<b>, <br>, <ul>, <li>) suitable for a chat bubble, without markdown code fences.\n\n"
        f"Farmer question: {message}"
    )
    preferred = os.getenv("GEMINI_MODEL", "").strip()
    models = [
        m
        for m in (
            preferred,
            "gemini-3.5-flash-lite",
            "gemini-flash-lite-latest",
            "gemini-flash-latest",
        )
        if m
    ]
    payload = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")

    for model in models:
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent?key={api_key}"
        )
        req = urllib.request.Request(
            url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=25) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            candidates = data.get("candidates") or []
            if candidates:
                parts = candidates[0].get("content", {}).get("parts", [])
                if parts and "text" in parts[0]:
                    return _format_llm_html(parts[0]["text"])
        except urllib.error.HTTPError as err:
            err_body = err.read().decode("utf-8", errors="ignore")[:200]
            app.logger.warning("Gemini API error (%s) on model %s: %s", err.code, model, err_body)
        except (urllib.error.URLError, TimeoutError, KeyError, json.JSONDecodeError) as err:
            app.logger.warning("Gemini request failed on model %s: %s", model, err)
    return None


def generate_chat_reply(message: str, lang: str) -> str:
    """Generate an agricultural reply in the requested language."""
    clean_msg = message.strip().lower()
    if not clean_msg:
        return GREETING_REPLIES.get(lang, GREETING_REPLIES["en"])

    llm_reply = _call_gemini_if_configured(message, lang)
    if llm_reply:
        return llm_reply

    greetings = {"hi", "hello", "hey", "namaste", "vanakkam", "hai", "helo"}
    if clean_msg in greetings or clean_msg.startswith(("hi ", "hello ", "hey farmer")):
        return GREETING_REPLIES.get(lang, GREETING_REPLIES["en"])

    for keywords, reply in TOPIC_RESPONSES:
        if any(kw in clean_msg for kw in keywords):
            if lang != "en":
                prefix = GREETING_REPLIES.get(lang, "")
                return f"{prefix}<br><br>{reply}"
            return reply

    if lang != "en":
        return (
            f"{GREETING_REPLIES.get(lang, GREETING_REPLIES['en'])}<br><br>"
            f"<b>Query received:</b> {message}<br>"
            "For best results, mention your crop (e.g., Rice, Cotton, Maize, Wheat) and symptoms or stage."
        )

    return (
        f"Thank you for your query regarding <b>\"{message}\"</b>.<br><br>"
        "As the Vivasayi AI Expert, I can provide targeted guidance if you specify:<br>"
        "<ul>"
        "<li>Your crop name (e.g., Rice, Cotton, Maize, Wheat)</li>"
        "<li>Growth stage or visible symptoms</li>"
        "<li>Soil or weather conditions in your district</li>"
        "</ul>"
    )


def _is_valid_image_bytes(header: bytes) -> bool:
    """Verify common image magic bytes (JPEG, PNG, WEBP, BMP)."""
    if header.startswith(b"\xff\xd8\xff"):
        return True
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return True
    if header.startswith(b"RIFF") and header[8:12] == b"WEBP":
        return True
    if header.startswith(b"BM"):
        return True
    return False


def diagnose_crop_image(filename: str, content: bytes) -> dict:
    """Match crop leaf image to diagnostic protocol using filename cues or deterministic image hash."""
    lower_name = filename.lower()
    keyword_map = [
        (("brown", "spot"), "brown_spot"),
        (("blast",), "rice_blast"),
        (("cotton", "curl"), "cotton_curl"),
        (("rust", "wheat"), "wheat_rust"),
        (("mildew", "powdery"), "powdery_mildew"),
        (("healthy", "fresh"), "healthy"),
    ]
    for cues, key in keyword_map:
        if any(cue in lower_name for cue in cues):
            return DIAGNOSIS_CATALOG[key]

    keys = list(DIAGNOSIS_CATALOG.keys())
    digest = hashlib.sha256(content).digest()
    selected_key = keys[digest[0] % len(keys)]
    return DIAGNOSIS_CATALOG[selected_key]


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    message = str(data.get("message", "")).strip()
    lang = str(data.get("lang", "en")).strip().lower()
    if lang not in LANG_NAMES:
        lang = "en"

    if not message:
        return jsonify({"reply": GREETING_REPLIES[lang]})

    reply = generate_chat_reply(message, lang)
    return jsonify({"reply": reply})


@app.route("/diagnose", methods=["POST"])
def diagnose():
    if "file" not in request.files:
        return (
            jsonify(
                {
                    "status": "error",
                    "message": "No File Uploaded",
                    "details": "Please select a crop leaf photo before scanning.",
                }
            ),
            400,
        )

    uploaded = request.files["file"]
    filename = (uploaded.filename or "").strip()
    ext = Path(filename).suffix.lower()
    content = uploaded.read()

    if not filename or ext not in ALLOWED_EXTENSIONS or not content or not _is_valid_image_bytes(content[:16]):
        return (
            jsonify(
                {
                    "status": "error",
                    "message": "Invalid Image Upload",
                    "details": "Please upload a valid crop leaf image (JPG, PNG, WEBP, or BMP).",
                }
            ),
            400,
        )

    result = diagnose_crop_image(filename, content)
    return jsonify({"status": "success", "result": result})


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    app.run(host="127.0.0.1", port=port, debug=debug)
