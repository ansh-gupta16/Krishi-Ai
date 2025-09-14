from flask import Flask, request, jsonify
from flask_cors import CORS
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
import requests
import logging
import re

# Import Gemini client
from google import genai

app = Flask(__name__)
CORS(app)  # Enable CORS for frontend
logging.basicConfig(level=logging.INFO)

API_KEY = '7ee12bf77c90d5ad91e695fbb047681a'  # OpenWeatherMap API key
GEMINI_API_KEY = 'AIzaSyBltuYiUxVApgOU1lmv1Roz8TP7tGYdTHc'  # Replace with your Gemini API key

# Initialize Gemini client
client = genai.Client(api_key=GEMINI_API_KEY)


def load_and_train():
    df = pd.read_csv("Crop_recommendation.csv")
    features = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall", "Soil Type"]
    X = df[features].copy()
    y = df["label"]
    soil_encoder = LabelEncoder()
    X["Soil Type"] = soil_encoder.fit_transform(X["Soil Type"])
    crop_encoder = LabelEncoder()
    y_encoded = crop_encoder.fit_transform(y)
    model = RandomForestClassifier(n_estimators=100, random_state=42)
    model.fit(X, y_encoded)
    return model, crop_encoder, soil_encoder


model, crop_encoder, soil_encoder = load_and_train()


def validate_input(data):
    required_fields = ["N", "P", "K", "temperature", "rainfall", "humidity", "Soil Type", "ph"]
    missing_fields = [field for field in required_fields if field not in data]
    if missing_fields:
        return False, f"Missing fields: {', '.join(missing_fields)}"
    # Numeric validations
    for field in ["N", "P", "K", "temperature", "rainfall", "humidity", "ph"]:
        try:
            float(data[field])
        except (ValueError, TypeError):
            return False, f"Invalid value for {field}. Must be numeric."
    # Check soil type validity
    if data["Soil Type"] not in soil_encoder.classes_:
        return False, f"Unknown Soil Type: {data['Soil Type']}"
    return True, ""


@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({"status": "running"})


@app.route('/predict', methods=['POST'])
def predict():
    try:
        data = request.get_json(force=True)
        logging.info(f"Received data for prediction: {data}")
        valid, message = validate_input(data)
        if not valid:
            return jsonify({"error": message}), 400
        # Prepare DataFrame for prediction
        input_data = {field: [data[field]] for field in ["N", "P", "K", "temperature", "humidity", "ph", "rainfall", "Soil Type"]}
        new_data = pd.DataFrame(input_data)
        new_data["Soil Type"] = soil_encoder.transform(new_data["Soil Type"])
        prediction_encoded = model.predict(new_data)
        predicted_crop = crop_encoder.inverse_transform(prediction_encoded)[0]
        return jsonify({"recommended_crop": predicted_crop, "status": "success"})
    except Exception as e:
        logging.error(f"Prediction error: {str(e)}")
        return jsonify({"error": str(e), "status": "failed"}), 500


def get_crop_advisory(crop, weather_desc, temp, humidity, rainfall, wind):
    advisory = []
    crop = crop.lower()
    if crop == 'rice':
        if temp < 20:
            advisory.append({"msg": "Low temperature – rice growth may be stunted.", "type": "warn"})
        if 'rain' in weather_desc:
            advisory.append({"msg": "Rain supports rice transplanting or tillering.", "type": "positive"})
        if humidity < 60:
            advisory.append({"msg": "Increase irrigation – rice prefers humid conditions.", "type": "warn"})
    elif crop == 'cotton':
        if temp > 36:
            advisory.append({"msg": "High temperature – irrigate early morning or late evening.", "type": "alert"})
        if rainfall > 50:
            advisory.append({"msg": "Heavy rain – monitor for boll rot.", "type": "alert"})
    elif crop == 'wheat':
        if temp > 32:
            advisory.append({"msg": "High temperature can affect wheat grain filling.", "type": "warn"})
        if humidity > 80:
            advisory.append({"msg": "High humidity – risk of rust and mildew.", "type": "warn"})
    elif crop == 'coconut':
        if rainfall < 15:
            advisory.append({"msg": "Low rainfall – maintain irrigation for coconut.", "type": "warn"})
        if humidity < 60:
            advisory.append({"msg": "Low humidity – risk of bud rot.", "type": "alert"})
    elif crop == 'jute':
        if rainfall < 25:
            advisory.append({"msg": "Jute needs steady rainfall – supplement if needed.", "type": "warn"})
        if humidity < 70:
            advisory.append({"msg": "Low humidity slows jute germination and growth.", "type": "alert"})
    elif crop == 'maize':
        if temp < 18:
            advisory.append({"msg": "Low temperature can reduce maize growth.", "type": "warn"})
        if rainfall < 20:
            advisory.append({"msg": "Insufficient rainfall – consider irrigation.", "type": "warn"})

    # General advisories
    if rainfall:
        if rainfall > 0:
            advisory.append({"msg": "Rain expected – delay irrigation.", "type": "positive"})
    if wind:
        if wind > 25:
            advisory.append({"msg": "Strong winds – secure field infrastructure.", "type": "warn"})
    if humidity < 25:
        advisory.append({"msg": "Very low humidity – increased pest/stress risk.", "type": "alert"})
    if temp < 10:
        advisory.append({"msg": "Frost risk – protect sensitive crops.", "type": "alert"})

    return advisory


def get_gemini_crop_advisory(crop, weather_desc, temp, humidity, rainfall, wind):
    prompt = (
        f"You are an expert agricultural advisor.\n"
        f"Given the following weather conditions:\n"
        f"Temperature: {temp} °C\n"
        f"Humidity: {humidity}%\n"
        f"Rainfall: {rainfall} mm\n"
        f"Wind speed: {wind} m/s\n"
        f"Weather description: {weather_desc}\n\n"
        f"Please provide detailed crop advisory tips for {crop}.\n"
        f"Provide actionable tips in 3-5 sentences."
    )
    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )
        advice_text = response.text.strip()
        return [{"msg": advice_text, "type": "info"}]
    except Exception as e:
        logging.error(f"Gemini API error: {str(e)}")
        return [{"msg": "Could not retrieve AI advice. Please rely on standard guidance.", "type": "warn"}]



@app.route('/weather', methods=['POST'])
def weather():
    req_json = request.get_json()
    location = req_json.get('location')
    crop = req_json.get('crop', '')

    try:
        # Step 1: Geocoding API to get coordinates
        geo_url = f"http://api.openweathermap.org/geo/1.0/direct?q={location}&limit=1&appid={API_KEY}"
        geo_resp = requests.get(geo_url)
        geo_data = geo_resp.json()

        # Fallback for PIN code if no location found and input looks like a PIN code
        if not geo_data and re.fullmatch(r'\d{5,6}', location):
            geo_url = f"http://api.openweathermap.org/geo/1.0/zip?zip={location},IN&appid={API_KEY}"
            geo_resp = requests.get(geo_url)
            geo_data = [geo_resp.json()] if 'lat' in geo_resp.json() else []

        if not geo_data:
            return jsonify({"error": "Location not found"}), 404

        lat = geo_data[0]['lat']
        lon = geo_data[0]['lon']
        city_name = geo_data[0].get('name', location)

        # Step 2: Fetch current weather by coordinates
        weather_url = f"http://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={API_KEY}&units=metric"
        weather_resp = requests.get(weather_url)
        data = weather_resp.json()

        if 'main' not in data:
            return jsonify({"error": "Weather data not found"}), 404

        main = data['main']
        weather_desc = data['weather'][0]['description']
        wind = data.get('wind', {}).get('speed', 0)
        temp = main['temp']
        humidity = main['humidity']
        rainfall = data.get('rain', {}).get('1h', 0) or data.get('rain', {}).get('3h', 0) or 0

        # Get crop advisory combining static and Gemini AI advisory
        static_advisory = get_crop_advisory(crop, weather_desc, temp, humidity, rainfall, wind)
        ai_advisory = get_gemini_crop_advisory(crop, weather_desc, temp, humidity, rainfall, wind)
        advisory = static_advisory + ai_advisory

        return jsonify({
            "location": city_name,
            "temperature": temp,
            "humidity": humidity,
            "weather": weather_desc,
            "wind": wind,
            "rainfall": rainfall,
            "advisory": advisory
        })

    except Exception as e:
        logging.error(f"Error in /weather: {e}")
        return jsonify({"error": str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
