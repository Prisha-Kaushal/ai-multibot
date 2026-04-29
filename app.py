import requests
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from datetime import datetime
import math
import os
import random
from ibm_watson import AssistantV2
from ibm_cloud_sdk_core.authenticators import IAMAuthenticator

app = Flask(__name__)
CORS(app)

# Serve UI
@app.route("/")
def serve_ui():
    return send_from_directory(".", "index.html")

# Watson Setup
authenticator = IAMAuthenticator("YOUR_API_KEY")
assistant = AssistantV2(
    version='2021-06-14',
    authenticator=authenticator
)
assistant.set_service_url("YOUR_URL")
assistant_id = "YOUR_ASSISTANT_ID"

# Memory
user_name = None
game_number = None

@app.route("/chat", methods=["POST"])
def chat():
    global user_name, game_number

    try:
        data = request.get_json(force=True)
        user_input = data.get("message", "")
        user_input_lower = user_input.lower().strip()

        # Greeting
        if user_input_lower in ["hi", "hello", "hey", "hii"]:
            return jsonify({"reply": "Hello! How can I help you?"})

        # Name
        if "my name is" in user_input_lower:
            name = user_input_lower.split("my name is")[-1].strip()
            if name:
                user_name = name.title()
                return jsonify({"reply": f"Nice to meet you {user_name}!"})

        if "what is my name" in user_input_lower or "who am i" in user_input_lower:
            if user_name:
                return jsonify({"reply": f"Your name is {user_name}"})
            else:
                return jsonify({"reply": "I don't know your name yet."})

        # Calculator
        if "calculate" in user_input_lower:
            expr = user_input_lower.replace("calculate", "").strip()
            expr = expr.replace("plus", "+") \
                       .replace("minus", "-") \
                       .replace("into", "*") \
                       .replace("multiply", "*") \
                       .replace("x", "*") \
                       .replace("divide", "/")
            try:
                result = eval(expr, {"__builtins__": None}, {"math": math})
                return jsonify({"reply": f"Result is {result}"})
            except:
                return jsonify({"reply": "Invalid calculation"})

        # Motivation
        if "motivate" in user_input_lower:
            return jsonify({"reply": "You’ve already come this far — finishing strong is just one more step 💪"})

        # Time
        if "time" in user_input_lower:
            now = datetime.now().strftime("%H:%M:%S")
            return jsonify({"reply": f"Current time is {now}"})

        # Weather
        if "weather" in user_input_lower:
            try:
                city = user_input_lower.replace("weather in", "").strip()
                api_key = "YOUR_WEATHER_API"

                url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={api_key}&units=metric"
                res = requests.get(url).json()

                if str(res.get("cod")) != "200":
                    return jsonify({"reply": f"City '{city}' not found"})

                temp = res["main"]["temp"]
                desc = res["weather"][0]["description"]

                return jsonify({"reply": f"Weather in {city.title()}: {temp}°C, {desc}"})
            except:
                return jsonify({"reply": "Error fetching weather"})

        # Joke
        if "joke" in user_input_lower:
            jokes = [
                "Why don’t programmers like nature? Too many bugs 😂",
                "Why did the computer go to the doctor? Because it caught a virus 🤒",
                "Wifi must recieve every kind of attention it gets and must be welcomed with whole heart 😒",
                "Why do Java developers wear glasses? Because they don’t see sharp 😆",
                "Why was the computer cold? It left its Windows open 🪟",
                "Why did the laptop break up? It had too many problems 💔"
            ]
            return jsonify({"reply": random.choice(jokes)})

        # Game
        if "game" in user_input_lower:
            game_number = random.randint(1, 100)
            return jsonify({"reply": "Guess number (1–100)"})

        if game_number is not None and user_input.isdigit():
            guess = int(user_input)
            if guess == game_number:
                game_number = None
                return jsonify({"reply": "🎉 Correct!"})
            elif guess < game_number:
                return jsonify({"reply": "Too low"})
            else:
                return jsonify({"reply": "Too high"})

        # Help (FIXED)
        if "help" in user_input_lower:
            return jsonify({
                "reply": """I can help with:
- Chat
- Time
- Calculator
- Weather
- Joke
- Game"""
            })

        # Watson
        try:
            response = assistant.message_stateless(
                assistant_id=assistant_id,
                environment_id="YOUR_ENV_ID",
                input={"message_type": "text", "text": user_input},
                user_id="user123"
            ).get_result()

            generic = response.get("output", {}).get("generic", [])
            if generic and "text" in generic[0]:
                reply = generic[0]["text"]
            else:
                reply = "Sorry, I didn't understand that."

        except Exception as e:
            print("Watson error:", e)
            reply = "Watson error occurred"

        return jsonify({"reply": reply})

    except Exception as e:
        return jsonify({"reply": f"Error: {str(e)}"})


if __name__ == "__main__":
     port = int(os.environ.get("PORT", 5000))
     app.run(host="0.0.0.0", port=port)