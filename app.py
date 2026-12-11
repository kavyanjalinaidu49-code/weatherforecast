
import os
import requests
from flask import Flask, render_template, request
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

API_KEY = os.getenv("WEATHER_API_KEY")
API_URL = "https://api.weatherapi.com/v1/forecast.json"


@app.route("/", methods=["GET", "POST"])
def home():
    weather = None
    forecast = []
    alerts = []
    error = None
    city = ""

    if request.method == "POST":
        city = request.form.get("city", "").strip()

        if not city:
            error = "Please enter a city name."

        elif not API_KEY:
            error = "Weather API key is missing. Check your .env file."

        else:
            try:
                response = requests.get(
                    API_URL,
                    params={
                        "key": API_KEY,
                        "q": city,
                        "days": 3,
                        "aqi": "yes",
                        "alerts": "yes"
                    },
                    timeout=15
                )

                data = response.json()

                if response.status_code != 200:
                    api_error = data.get("error", {})
                    error_code = api_error.get("code")

                    if error_code == 1006:
                        error = (
                            f"Location '{city}' was not found. "
                            "Check the spelling or enter a nearby city."
                        )
                    elif error_code == 2006:
                        error = "Your WeatherAPI key is invalid."
                    elif error_code == 2007:
                        error = "Your WeatherAPI request limit may be exceeded."
                    else:
                        error = api_error.get(
                            "message",
                            "Unable to retrieve weather. Please try again."
                        )

                else:
                    location = data["location"]
                    matched_city = location["name"]

                    # Prevent displaying weather for an unrelated city.
                    # Exact matching is used for simple city-name searches.
                    requested_city = city.split(",")[0].strip().casefold()
                    actual_city = matched_city.strip().casefold()

                    if requested_city != actual_city:
                        error = (
                            f"You searched for '{city}', but the API matched "
                            f"'{matched_city}'. Please try the full city name, "
                            "state, or country."
                        )
                    else:
                        weather = data["current"]
                        weather["city"] = matched_city
                        weather["region"] = location.get("region", "")
                        weather["country"] = location.get("country", "")
                        weather["localtime"] = location.get("localtime", "")

                        forecast = data.get(
                            "forecast", {}
                        ).get("forecastday", [])

                        alerts = data.get(
                            "alerts", {}
                        ).get("alert", [])

            except requests.Timeout:
                error = "Weather request timed out. Please try again."

            except requests.RequestException:
                error = (
                    "Connection failed. Check your internet and try again."
                )

            except (ValueError, KeyError, TypeError):
                error = (
                    "Unexpected weather data received. Please try again."
                )

    return render_template(
        "index.html",
        weather=weather,
        forecast=forecast,
        alerts=alerts,
        error=error,
        city=city
    )


if __name__ == "__main__":
    app.run(debug=True, port=5001)
