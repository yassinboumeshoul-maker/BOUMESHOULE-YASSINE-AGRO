from flask import Flask, request, jsonify
from flask_cors import CORS
from ml_model import ShelfLifePredictor

app = Flask(__name__)
CORS(app) # Enable CORS for frontend integration

predictor = ShelfLifePredictor()

@app.route('/predict', methods=['POST'])
def predict():
    try:
        data = request.json
        result = predictor.predict(data)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 400

import requests

@app.route('/weather', methods=['POST'])
def get_weather():
    try:
        data = request.json
        ville = data.get('ville')
        if not ville:
            return jsonify({"error": "Nom de ville manquant."}), 400

        # 1. Geocoding
        geo_url = "https://geocoding-api.open-meteo.com/v1/search"
        geo_params = {"name": ville, "count": 1, "language": "fr", "format": "json"}
        geo_resp = requests.get(geo_url, params=geo_params)
        geo_data = geo_resp.json()
        
        if not geo_data.get('results'):
            return jsonify({"error": f"Ville '{ville}' introuvable."}), 404
            
        location = geo_data['results'][0]
        lat = location['latitude']
        lon = location['longitude']
        
        # 2. Weather
        weather_url = "https://api.open-meteo.com/v1/forecast"
        weather_params = {"latitude": lat, "longitude": lon, "current": "temperature_2m,relative_humidity_2m"}
        weather_resp = requests.get(weather_url, params=weather_params)
        weather_data = weather_resp.json()
        
        current = weather_data.get('current', {})
        temp = current.get('temperature_2m')
        humidite = current.get('relative_humidity_2m')
        
        return jsonify({
            "ville": location['name'],
            "temperature": temp,
            "humidite": humidite
        })
        
    except Exception as e:
        return jsonify({"error": "Erreur lors de la récupération de la météo: " + str(e)}), 500

if __name__ == '__main__':
    # Run securely using Waitress for production readiness, or fallback to Flask dev server
    print("Starting ShelfLife AI Backend...")
    app.run(debug=True, port=5000)
