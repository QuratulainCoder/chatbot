from flask import Flask, render_template, request, jsonify
import json, random
from langdetect import detect

app = Flask(__name__)

# Load intents
with open("intents.json", "r", encoding="utf-8") as f:
    intents = json.load(f)["intents"]

# Language detection
def detect_language(text):
    try:
        lang = detect(text)
        if lang == "en":
            return "en"
        else:
            return "roman"
    except:
        return "en"

# Get response from intents
def get_intent_response(user_text):
    user_text_lower = user_text.lower()
    for intent in intents:
        for pattern in intent["patterns"]:
            if pattern.lower() in user_text_lower:
                return random.choice(intent["responses"])
    return "Sorry, I did not understand that. Can you rephrase?"

# Format response based on language
def format_response(user_text, bot_response):
    lang = detect_language(user_text)
    if lang == "en":
        return bot_response
    else:
        # Roman English conversion
        replacements = {
            "you": "ap",
            "your": "apka",
            "we": "hum",
            "us": "hum",
            "are": "hain",
            "is": "hai",
            "do": "kya",
            "want": "chahtay",
            "please": "kripya",
        }
        for k,v in replacements.items():
            bot_response = bot_response.replace(k,v)
        return bot_response

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/get_response", methods=["POST"])
def get_response():
    user_input = request.json.get("message")
    response = get_intent_response(user_input)
    response = format_response(user_input, response)
    return jsonify({"response": response})

if __name__ == "__main__":
    app.run(debug=True)
