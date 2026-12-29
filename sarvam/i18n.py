"""10 Indian languages + English curated finance localization + static verdict templates.

All verdict labels and verdict summary sentences use curated native-script tables and
deterministic Python-formatted numeric slots ({floor}, {base}, {upside}, {breakeven}, {years}).
Only approved finance acronyms (XIRR, FD, SIP, LIC, ULIP, SA, FAB, Nifty) remain Latin.
Sarvam Mayura (mayura:v1) is reserved for freeform 'Ask aloud' Q&A translation.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from finance.schema import PolicySchema, VerdictResult
from sarvam.cache import DEFAULT_CACHE_DIR


@dataclass(frozen=True)
class LanguageConfig:
    code: str
    bcp47: str
    name: str
    native_name: str
    speaker: Optional[str]  # verified in Phase 1 smoke test on bulbul:v4-flash


# All 10 Indian languages verified 10/10 on bulbul:v4-flash in Phase 1.
# ml-IN and od-IN use default v4 speaker (None).
LANGUAGES: Dict[str, LanguageConfig] = {
    "en": LanguageConfig("en", "en-IN", "English", "English", "shubh_enhi_ads"),
    "hi": LanguageConfig("hi", "hi-IN", "Hindi", "हिन्दी", "shubh_hi_customer"),
    "bn": LanguageConfig("bn", "bn-IN", "Bengali", "বাংলা", "arnab_bn_conversation"),
    "gu": LanguageConfig("gu", "gu-IN", "Gujarati", "ગુજરાતી", "pooja_gu_customer"),
    "kn": LanguageConfig("kn", "kn-IN", "Kannada", "ಕನ್ನಡ", "chaitra_kn_conversation"),
    "ml": LanguageConfig("ml", "ml-IN", "Malayalam", "മലയാളം", None),
    "mr": LanguageConfig("mr", "mr-IN", "Marathi", "मराठी", "ritu_mr_insurance"),
    "od": LanguageConfig("od", "od-IN", "Odia", "ଓଡ଼ିଆ", None),
    "pa": LanguageConfig("pa", "pa-IN", "Punjabi", "ਪੰਜਾਬੀ", "jaspal_pa_banking"),
    "ta": LanguageConfig("ta", "ta-IN", "Tamil", "தமிழ்", "gokul_ta_narration"),
    "te": LanguageConfig("te", "te-IN", "Telugu", "తెలుగు", "kavitha_te_conversation"),
}

INDIAN_LANGUAGE_CODES: List[str] = [k for k in LANGUAGES if k != "en"]
ALLOWED_LATIN_ACRONYMS = {"XIRR", "FD", "SIP", "LIC", "ULIP", "SA", "FAB", "Nifty"}

VERDICT_LABELS_EN: Dict[str, str] = {
    "verdict_heading": "Policy Verdict",
    "edit_fields_button": "← Edit fields",
    "floor_label": "Guaranteed floor",
    "base_label": "Base estimate",
    "upside_label": "Upside case",
    "three_way_heading": "3-way value at maturity (₹)",
    "three_way_sub": "At original maturity year, with saved premiums reinvested.",
    "path_continue": "Continue",
    "path_paid_up": "Make Paid-up",
    "path_surrender": "Surrender & Reinvest",
    "highest_badge": "Highest",
    "baseline_label": "Baseline",
    "policy_value_label": "Policy",
    "saved_premiums_label": "Saved",
    "vs_continue_label": "vs Continue",
    "breakeven_label": "Break-even rate",
    "overall_xirr_label": "Full-term XIRR",
    "fd_gap_label": "FD gap",
    "nifty_gap_label": "Nifty 50 SIP gap",
    "fab_note_text": "FAB applies only at maturity or death claim — mid-term estimates are floors and not guaranteed.",
    "new_policy_banner": "New policy or illustration: showing full-term XIRR. Enter completed years and surrender value from the LIC app for the mid-term 3-way view.",
    "voice_heading": "Voice verdict",
    "listen_button": "Listen to verdict",
    "ask_heading": "Ask aloud about your policy",
    "ask_sub": "Tap mic or type a question. Only verified numbers are used.",
    "ask_placeholder": "e.g. What is the break-even rate?",
    "ask_button": "Ask",
    "ask_you": "You:",
    "ask_answer": "Answer:",
    "ask_grounded": "Grounded in verified policy figures.",
    "ask_transcribing": "Transcribing speech...",
    "ask_checking": "Checking verified policy numbers...",
    "ask_listening": "Listening. Tap mic again to send.",
    "ask_mic_unavailable": "Mic unavailable in this browser — type your question instead.",
    "ask_mic_denied": "Mic permission denied — type your question instead.",
    "ask_could_not_answer": "Could not answer question.",
    "ask_unavailable": "Ask aloud unavailable.",
    "report_button": "Report card",
    "agent_button": "Questions for agent",
    "print_button": "Print or save PDF",
    "formulas_heading": "Auditable inputs & formulas",
    "disclaimer_short": "Educational analysis only — not personalized financial or insurance advice.",
    "voice_generating": "Generating voice verdict...",
    "voice_cache": "Played from audio cache.",
    "voice_synth": "Synthesized with Bulbul v4-flash.",
    "voice_synthesis_failed": "Voice synthesis failed.",
    "voice_unavailable": "Voice unavailable right now.",
}

# Static mid-term templates — slots: {floor}, {base}, {upside}, {breakeven}, {years}
VERDICT_TEMPLATES_MIDTERM: Dict[str, str] = {
    "en": (
        "Over {years} years, your guaranteed floor is {floor}, base estimate is {base}, and upside is {upside}. "
        "From today, continuing earns about {breakeven} per year on your surrender value and remaining premiums. "
        "If you can earn more than {breakeven} elsewhere, continuing loses money."
    ),
    "hi": (
        "{years} वर्षों की अवधि में गारंटीड न्यूनतम {floor}, अनुमानित आधार {base} और ऊपरी अनुमान {upside} है। "
        "आज से जारी रखने पर आपको सालाना {breakeven} की दर मिलती है। "
        "यदि कहीं और {breakeven} से अधिक मिल सकता है, तो जारी रखने से नुकसान होगा।"
    ),
    "bn": (
        "{years} বছরের মেয়াদে গ্যারান্টিড ন্যূনতম {floor}, আনুমানিক ভিত্তি {base} এবং উচ্চ অনুমান {upside}। "
        "আজ থেকে চালিয়ে গেলে বছরে প্রায় {breakeven} হারে রিটার্ন মেলে। "
        "অন্যত্র {breakeven}-এর বেশি পেলে চালিয়ে যাওয়ায় ক্ষতি হবে।"
    ),
    "gu": (
        "{years} વર્ષની મુદતમાં ગેરંટીડ ન્યૂનતમ {floor}, અંદાજિત આધાર {base} અને ઊંચો અંદાજ {upside} છે. "
        "આજથી ચાલુ રાખતા વાર્ષિક {breakeven} દર મળે છે. "
        "જો અન્યત્ર {breakeven} કરતાં વધુ મળે, તો ચાલુ રાખવાથી નુકસਾਨ થાય છે."
    ),
    "kn": (
        "{years} ವರ್ಷಗಳ ಅವಧಿಯಲ್ಲಿ ಖಾತರಿಯ ಕನಿಷ್ಠ {floor}, ಅಂದಾಜು ಆಧಾರ {base} ಮತ್ತು ಗರಿಷ್ಠ ಅಂದಾಜು {upside} ಆಗಿದೆ. "
        "ಇಂದಿನಿಂದ ಮುಂದುವರಿಸಿದರೆ ವಾರ್ಷಿಕ {breakeven} ದರ ದೊರೆಯುತ್ತದೆ. "
        "ಬೇರೆಡೆ {breakeven} ಗಿಂತ ಹೆಚ್ಚು ಸಿಕ್ಕರೆ ಮುಂದುವರಿಸುವುದರಿಂದ ನಷ್ಟವಾಗುತ್ತದೆ."
    ),
    "ml": (
        "{years} വർഷത്തെ കാലാവധിയിൽ ഉറപ്പായ കുറഞ്ഞത് {floor}, അടിസ്ഥാന കണക്ക് {base}, ഉയർന്ന സാധ്യത {upside} ആണ്. "
        "ഇന്നുമുതൽ തുടരുകയാണെങ്കിൽ വാർഷിക നിരക്ക് ഏകദേശം {breakeven} ആയിരിക്കും. "
        "മറ്റെവിടെയെങ്കിലും {breakeven}-ൽ കൂടുതൽ ലഭിച്ചാൽ തുടരുന്നത് നഷ്ടമാകും."
    ),
    "mr": (
        "{years} वर्षांच्या मुदतीत हमी दिलेली किमान {floor}, अंदाजित आधार {base} आणि उच्च अंदाज {upside} आहे. "
        "आजपासून सुरू ठेवल्यास वार्षिक {breakeven} दर मिळतो. "
        "इतरत्र {breakeven} पेक्षा जास्त मिळत असल्यास सुरू ठेवल्याने तोटा होईल."
    ),
    "od": (
        "{years} ବର୍ଷ ଅବଧିରେ ନିଶ୍ଚିତ ସର୍ବନିମ୍ନ {floor}, ଆନୁମାନିକ ମୂଳ {base} ଏବଂ ଉଚ୍ଚ ଅନୁମାନ {upside} ଅଟେ। "
        "ଆଜିଠାରୁ ଜାରି ରଖିଲେ ବାର୍ଷିକ ପ୍ରାୟ {breakeven} ହାର ମିଳେ। "
        "ଅନ୍ୟତ୍ର {breakeven} ରୁ ଅଧିକ ମିଳିଲେ ଜାରି ରଖିବାରେ କ୍ଷତି ହେବ।"
    ),
    "pa": (
        "{years} ਸਾਲਾਂ ਦੀ ਮਿਆਦ ਵਿੱਚ ਗਰੰਟੀਸ਼ੁਦਾ ਘੱਟੋ-ਘੱਟ {floor}, ਅੰਦਾਜ਼ਨ ਆਧਾਰ {base} ਅਤੇ ਉੱਪਰਲਾ ਅੰਦਾਜ਼ਾ {upside} ਹੈ। "
        "ਅੱਜ ਤੋਂ ਜਾਰੀ ਰੱਖਣ 'ਤੇ ਸਾਲਾਨਾ {breakeven} ਦਰ ਮਿਲਦੀ ਹੈ। "
        "ਜੇ ਕਿਤੇ ਹੋਰ {breakeven} ਤੋਂ ਵੱਧ ਮਿਲ ਸਕੇ, ਤਾਂ ਜਾਰੀ ਰੱਖਣ ਨਾਲ ਨੁਕਸਾਨ ਹੁੰਦਾ ਹੈ।"
    ),
    "ta": (
        "{years} ஆண்டு காலத்தில் உத்தரவாத குறைந்தபட்சம் {floor}, அடிப்படை மதிப்பீடு {base}, உயர்ந்த மதிப்பீடு {upside}. "
        "இன்றிலிருந்து தொடர்ந்தால் ஆண்டுக்கு சுமார் {breakeven} சமநிலை விகிதம் கிடைக்கும். "
        "வேறு இடத்தில் {breakeven}-ஐ விட அதிகம் கிடைத்தால் தொடர்வது நஷ்டமாகும்."
    ),
    "te": (
        "{years} ఏళ్ల కాలంలో హామీ కనీసం {floor}, అంచనా ఆధారం {base}, అధిక అంచనా {upside}. "
        "ఈరోజు నుండి కొనసాగిస్తే సంవత్సరానికి సుమారు {breakeven} బ్రేక్-ఈవెన్ రేటు వస్తుంది. "
        "వేరేచోట {breakeven} కంటే ఎక్కువ వస్తే కొనసాగించడం నష్టమవుతుంది."
    ),
}

# Static new-policy / year-0 illustration templates (no surrender value framing)
VERDICT_TEMPLATES_NEW: Dict[str, str] = {
    "en": (
        "Over the full {years}-year term, your guaranteed floor is {floor}, base estimate is {base}, and upside is {upside}. "
        "Enter completed years and current surrender value from the LIC app for the mid-term 3-way view."
    ),
    "hi": (
        "पूरी {years} वर्ष की अवधि में गारंटीड न्यूनतम {floor}, अनुमानित आधार {base} और ऊपरी अनुमान {upside} है। "
        "मध्यावधि 3-विकल्प तुलना के लिए LIC ऐप से पूरे वर्ष और सरेंडर मूल्य दर्ज करें।"
    ),
    "bn": (
        "পূর্ণ {years} বছরের মেয়াদে গ্যারান্টিড ন্যূনতম {floor}, আনুমানিক ভিত্তি {base} এবং উচ্চ অনুমান {upside}। "
        "মধ্যবর্তী ৩-বিকল্প তুলনার জন্য LIC অ্যাপ থেকে সম্পন্ন বছর ও সারেন্ডার মূল্য দিন।"
    ),
    "gu": (
        "પૂર્ણ {years} વર્ષની મુદતમાં ગેરંટીડ ન્યૂનતમ {floor}, અંદાજિત આધાર {base} અને ઊંચો અંદાજ {upside} છે. "
        "મધ્યગાળાની ૩-વિકલ્પ સરખામણી માટે LIC એપમાંથી પૂર્ણ વર્ષો અને સરેન્ડર મૂલ્ય ઉમેરો."
    ),
    "kn": (
        "ಪೂರ್ಣ {years} ವರ್ಷಗಳ ಅವಧಿಯಲ್ಲಿ ಖಾತರಿಯ ಕನಿಷ್ಠ {floor}, ಅಂದಾಜು ಆಧಾರ {base} ಮತ್ತು ಗರಿಷ್ಠ ಅಂದಾಜು {upside}. "
        "ಮಧ್ಯಾವಧಿ 3-ಆಯ್ಕೆ ಹೋಲಿಕೆಗಾಗಿ LIC ಆ್ಯಪ್‌ನಿಂದ ಪೂರ್ಣಗೊಂಡ ವರ್ಷ ಮತ್ತು ಸರೆಂಡರ್ ಮೌಲ್ಯ ನಮೂದಿಸಿ."
    ),
    "ml": (
        "മുഴുവൻ {years} വർഷത്തെ കാലാവധിയിൽ ഉറപ്പായ കുറഞ്ഞത് {floor}, അടിസ്ഥാന കണക്ക് {base}, ഉയർന്ന സാധ്യത {upside} ആണ്. "
        "3-വഴി താരതമ്യത്തിനായി LIC ആപ്പിൽ നിന്ന് പൂർത്തിയായ വർഷവും സറണ്ടർ മൂല്യവും നൽകുക."
    ),
    "mr": (
        "पूर्ण {years} वर्षांच्या मुदतीत हमी दिलेली किमान {floor}, अंदाजित आधार {base} आणि उच्च अंदाज {upside} आहे. "
        "मध्यावधी ३-पर्याय तुलनेसाठी LIC ॲपमधून पूर्ण वर्षे आणि सरेंडर मूल्य भरा."
    ),
    "od": (
        "ପୂର୍ଣ୍ଣ {years} ବର୍ଷ ଅବଧିରେ ନିଶ୍ଚିତ ସର୍ବନିମ୍ନ {floor}, ଆନୁମାନିକ ମୂଳ {base} ଏବଂ ଉଚ୍ଚ ଅନୁମାନ {upside}। "
        "ମଧ୍ୟବର୍ତ୍ତୀ ୩-ବିକଳ୍ପ ତୁଳନା ପାଇଁ LIC ଆପ୍‌ରୁ ପୂର୍ଣ୍ଣ ବର୍ଷ ଓ ସରେଣ୍ଡର ମୂଲ୍ୟ ଦିଅନ୍ତୁ।"
    ),
    "pa": (
        "ਪੂਰੀ {years} ਸਾਲ ਦੀ ਮਿਆਦ ਵਿੱਚ ਗਰੰਟੀਸ਼ੁਦਾ ਘੱਟੋ-ਘੱਟ {floor}, ਅੰਦਾਜ਼ਨ ਆਧਾਰ {base} ਅਤੇ ਉੱਪਰਲਾ ਅੰਦਾਜ਼ਾ {upside} ਹੈ। "
        "3-ਵਿਕਲਪ ਤੁਲਨਾ ਲਈ LIC ਐਪ ਤੋਂ ਪੂਰੇ ਸਾਲ ਅਤੇ ਸਰੈਂਡਰ ਮੁੱਲ ਦਰਜ ਕਰੋ।"
    ),
    "ta": (
        "முழு {years} ஆண்டு காலத்தில் உத்தரவாத குறைந்தபட்சம் {floor}, அடிப்படை மதிப்பீடு {base}, உயர்ந்த மதிப்பீடு {upside}. "
        "இடைக்கால 3-வழி ஒப்பீட்டிற்கு LIC செயலியிலிருந்து முடிந்த ஆண்டுகள் மற்றும் சரண்டர் மதிப்பை உள்ளிடவும்."
    ),
    "te": (
        "పూర్తి {years} ఏళ్ల కాలంలో హామీ కనీసం {floor}, అంచనా ఆధారం {base}, అధిక అంచనా {upside}. "
        "మధ్యంతర 3-మార్గాల పోలికకు LIC యాప్ నుండి పూర్తయిన సంవత్సరాలు మరియు సరెండర్ విలువ ఇవ్వండి."
    ),
}

def get_language(code: str) -> LanguageConfig:
    key = (code or "en").strip().lower()
    if key in ("or", "odia"):
        key = "od"
    return LANGUAGES.get(key, LANGUAGES["en"])


def list_languages() -> List[Dict[str, str]]:
    return [
        {
            "code": cfg.code,
            "bcp47": cfg.bcp47,
            "name": cfg.name,
            "native_name": cfg.native_name,
        }
        for cfg in LANGUAGES.values()
    ]


def find_disallowed_latin_words(text: str) -> List[str]:
    """Return any Latin-script words in text outside the allowed finance acronyms."""
    words = re.findall(r"[A-Za-z]{2,}", text)
    return [w for w in words if w not in ALLOWED_LATIN_ACRONYMS and w.upper() not in ALLOWED_LATIN_ACRONYMS]


def _fmt_pct(rate: Optional[float]) -> str:
    if rate is None:
        return "—"
    return f"{rate * 100.0:.2f}%"


def format_verdict_summary(policy: PolicySchema, verdict: VerdictResult, lang_code: str) -> str:
    """Render verdict summary from static native-script template with Python-formatted slots."""
    cfg = get_language(lang_code)
    if not verdict.supported:
        return verdict.plain_summary

    floor_x = verdict.scenarios["floor"].overall_xirr if "floor" in verdict.scenarios else None
    base_x = verdict.scenarios["base"].overall_xirr if "base" in verdict.scenarios else None
    upside_x = verdict.scenarios["upside"].overall_xirr if "upside" in verdict.scenarios else None
    be_x = verdict.breakeven_reinvest_rate

    slots = {
        "floor": _fmt_pct(floor_x),
        "base": _fmt_pct(base_x),
        "upside": _fmt_pct(upside_x),
        "breakeven": _fmt_pct(be_x),
        "years": str(policy.policy_term_years),
    }

    if verdict.is_new_policy_illustration or be_x is None:
        template = VERDICT_TEMPLATES_NEW.get(cfg.code, VERDICT_TEMPLATES_NEW["en"])
    else:
        template = VERDICT_TEMPLATES_MIDTERM.get(cfg.code, VERDICT_TEMPLATES_MIDTERM["en"])

    return template.format(**slots)


def get_verdict_labels(
    lang_code: str,
    *,
    client: Optional[Any] = None,
    cache_dir: str | Path = DEFAULT_CACHE_DIR,
) -> Dict[str, str]:
    """Return curated native-script verdict labels from samples/i18n/labels_<code>.json (0 API calls)."""
    cfg = get_language(lang_code)
    if cfg.code == "en":
        return dict(VERDICT_LABELS_EN)

    bundle_path = Path("samples") / "i18n" / f"labels_{cfg.code}.json"
    if bundle_path.exists():
        data = json.loads(bundle_path.read_text(encoding="utf-8"))
        merged = dict(VERDICT_LABELS_EN)
        merged.update(data)
        return merged

    return dict(VERDICT_LABELS_EN)


def _i18n_cache_path(cache_dir: Path, lang_code: str, key_hash: str) -> Path:
    return cache_dir / "i18n" / f"{lang_code}_{key_hash}.json"


def translate_text(
    text: str,
    target_lang: str,
    *,
    client: Any,
    source_lang: str = "en",
    cache_dir: str | Path = DEFAULT_CACHE_DIR,
) -> str:
    """Translate freeform Q&A text into target Indian language using Sarvam Mayura (mayura:v1)."""
    tgt = get_language(target_lang)
    src = get_language(source_lang)
    if tgt.code == src.code or not text.strip():
        return text

    digest = hashlib.sha256(f"{src.bcp47}->{tgt.bcp47}:{text}".encode("utf-8")).hexdigest()[:20]
    cache_path = _i18n_cache_path(Path(cache_dir), tgt.code, digest)
    if cache_path.exists():
        try:
            return json.loads(cache_path.read_text(encoding="utf-8"))["translated"]
        except (OSError, KeyError, json.JSONDecodeError):
            pass

    res = client.text.translate(
        input=text[:1900],
        source_language_code=src.bcp47,
        target_language_code=tgt.bcp47,
        model="mayura:v1",
        mode="formal",
    )
    translated = (getattr(res, "translated_text", "") or text).strip()

    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(
        json.dumps({"lang": tgt.code, "translated": translated}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return translated
