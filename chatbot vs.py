from flask import Flask, render_template, request, jsonify
import json
import random
import re
from difflib import SequenceMatcher, get_close_matches

app = Flask(__name__)

# --- Load intents ---
with open("intents.json", "r", encoding="utf-8") as f:
    intents = json.load(f).get("intents", [])

# --- Utilities ---
def normalize_text(text):
    """Lowercase, remove punctuation, normalize whitespace"""
    text = text.lower()
    # remove punctuation (keep words and spaces)
    text = re.sub(r"[^\w\s]", " ", text)
    # normalize whitespace
    text = re.sub(r"\s+", " ", text).strip()
    return text

def similar(a, b):
    """Return similarity ratio between two strings"""
    return SequenceMatcher(None, a, b).ratio()

# small mapping of roman-urdu synonyms -> english keywords to help matching
SYNONYMS = {
    "program": ["program", "programs", "programmes", "programs?","programme", "programs"],
    "apply": ["apply", "apply?", "applying", "darakhast", "apply kar", "apply kro"],
    "admission": ["admission", "admissions", "dakhla", "dakhla?"],
    "deadline": ["deadline", "last date", "lastdate", "last-date", "akhir tareekh", "last"],
    "scholarship": ["scholarship", "scholarships", "fee concession", "taqreeb"],  # extend as needed
    # add roman-urdu terms:
    "which": ["which", "kon", "kaun", "kis"],
    "do": ["do", "kya", "krna", "karta"],
}

# Expand keywords from synonyms map for quick lookup
KEYWORD_TO_ROOT = {}
for root, words in SYNONYMS.items():
    for w in words:
        KEYWORD_TO_ROOT[w] = root

# Known program names (for {program_name} replacement)
KNOWN_PROGRAMS = [
    "software engineering",
    "computer science",
    "business administration",
    "bs software engineering",
    "bs cs",
    "bs business administration",
    # extend with whatever programs you have...
]

def detect_program_name(user_text_norm):
    """Try to find a known program in user input; return normalized program string or None."""
    for prog in KNOWN_PROGRAMS:
        if prog in user_text_norm:
            return prog.title()
    # also try matching words like 'software' + 'engineering'
    if "software" in user_text_norm and "engineering" in user_text_norm:
        return "Software Engineering"
    if "computer" in user_text_norm and "science" in user_text_norm:
        return "Computer Science"
    return None

# --- Intent matching ---
def get_intent_response(user_text):
    user_norm = normalize_text(user_text)

    # first: exact pattern match after normalization
    for intent in intents:
        for pattern in intent.get("patterns", []):
            pattern_norm = normalize_text(pattern)
            if pattern_norm and pattern_norm in user_norm:
                return random.choice(intent.get("responses", []))

    # second: keyword-based match using synonyms mapping and token overlap
    user_tokens = set(user_norm.split())
    for intent in intents:
        for pattern in intent.get("patterns", []):
            pattern_norm = normalize_text(pattern)
            pattern_tokens = set(pattern_norm.split())
            # token overlap threshold
            overlap = len(user_tokens & pattern_tokens)
            if overlap >= 1:
                return random.choice(intent.get("responses", []))

    # third: fuzzy similarity between whole strings (handles small misspells / roman variants)
    # compare user input to each pattern; take best match above a cutoff
    best = (None, 0.0, None)  # (intent, score, pattern)
    for intent in intents:
        for pattern in intent.get("patterns", []):
            pattern_norm = normalize_text(pattern)
            score = similar(user_norm, pattern_norm)
            if score > best[1]:
                best = (intent, score, pattern_norm)
    if best[1] >= 0.55:  # adjustable threshold (0.55 is forgiving)
        return random.choice(best[0].get("responses", []))

    # fourth: try matching using close word matches (difflib.get_close_matches) for each pattern vs input tokens
    for intent in intents:
        for pattern in intent.get("patterns", []):
            pattern_norm = normalize_text(pattern)
            # check if any pattern word is close to any user token
            pattern_words = pattern_norm.split()
            for pw in pattern_words:
                close = get_close_matches(pw, list(user_tokens), n=1, cutoff=0.75)
                if close:
                    return random.choice(intent.get("responses", []))

    # fallback
    return "Sorry, I did not understand that. Can you rephrase?"

# --- Format response ---
def format_response(user_text, bot_response):
    """
    The user requested replies in English regardless of input language.
    So we will not translate the bot_response into roman/urdu.
    We will, however, attempt to replace placeholders like {program_name}.
    """
    # fill {program_name} if present
    user_norm = normalize_text(user_text)
    program_name = detect_program_name(user_norm)
    if "{program_name}" in bot_response:
        if program_name:
            bot_response = bot_response.replace("{program_name}", program_name)
        else:
            # if no program found, ask clarifying question
            bot_response = bot_response.replace("{program_name}", "this program")
    return bot_response

# --- Routes ---
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/get_response", methods=["POST"])
def get_response():
    user_input = request.json.get("message", "") or ""
    # safety: truncate very long input
    user_input = user_input.strip()[:1000]
    response = get_intent_response(user_input)
    response = format_response(user_input, response)
    return jsonify({"response": response})

if __name__ == "__main__":
    app.run(debug=True)
