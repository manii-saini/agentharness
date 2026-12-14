#!/usr/bin/env python3
"""Weather tool for Agent Harness Lab.

Fetches real weather information using the Open-Meteo public API.
"""

import logging
import requests
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class WeatherError(Exception):
    """Raised when weather fetch fails."""
    pass


def get_weather(latitude: float, longitude: float) -> Dict[str, Any]:
    """
    Get weather information for given coordinates using Open-Meteo.

    Args:
        latitude: Latitude coordinate.
        longitude: Longitude coordinate.

    Returns:
        Dict with 'success', 'data', or 'error' keys.
    """
    try:
        if not (-90 <= latitude <= 90) or not (-180 <= longitude <= 180):
            raise WeatherError("Invalid coordinates provided")

        url = "https://api.open-meteo.com/v1/forecast"
        params = {
            "latitude": latitude,
            "longitude": longitude,
            "current_weather": True,
            "hourly": "temperature_2m,weathercode",
            "daily": "temperature_2m_max,temperature_2m_min,weathercode",
            "timezone": "auto",
        }

        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()

        current_weather = data.get("current_weather", {})
        if current_weather:
            temperature = current_weather.get("temperature")
            wind_speed = current_weather.get("windspeed")
            weather_code = current_weather.get("weathercode")
            weather_description = _weather_code_to_desc(weather_code)

            return {
                "success": True,
                "data": {
                    "temperature": temperature,
                    "wind_speed": wind_speed,
                    "weather_description": weather_description,
                    "latitude": latitude,
                    "longitude": longitude,
                },
                "error": None,
            }

        # Fallback to daily if current not available
        daily = data.get("daily", {})
        if daily:
            max_temp = daily.get("temperature_2m_max", [None])[0]
            min_temp = daily.get("temperature_2m_min", [None])[0]
            return {
                "success": True,
                "data": {
                    "temperature": None,
                    "wind_speed": None,
                    "weather_description": "Daily data available",
                    "latitude": latitude,
                    "longitude": longitude,
                    "max_temperature": max_temp,
                    "min_temperature": min_temp,
                },
                "error": None,
            }

        return {
            "success": False,
            "data": None,
            "error": "No weather data available from Open-Meteo",
        }

    except requests.exceptions.Timeout:
        logger.error("Weather API timeout")
        return {
            "success": False,
            "data": None,
            "error": "Weather API timed out. Please try again.",
        }
    except requests.exceptions.RequestException as e:
        logger.error(f"Weather API request error: {e}")
        return {
            "success": False,
            "data": None,
            "error": f"Weather API failed: {str(e)}",
        }
    except Exception as e:
        logger.error(f"Unexpected weather error: {e}")
        return {
            "success": False,
            "data": None,
            "error": f"Unexpected error: {str(e)}",
        }


def _weather_code_to_desc(code: int) -> str:
    """Convert Open-Meteo weather code to human-readable description."""
    weather_codes = {
        0: "Clear sky",
        1: "Mainly clear",
        2: "Partly cloudy",
        3: "Overcast",
        45: "Fog",
        48: "Depositing rime fog",
        51: "Light drizzle",
        53: "Moderate drizzle",
        55: "Dense drizzle",
        56: "Light freezing drizzle",
        57: "Dense freezing drizzle",
        61: "Slight rain",
        63: "Moderate rain",
        65: "Heavy rain",
        66: "Light freezing rain",
        67: "Heavy freezing rain",
        71: "Slight snow fall",
        73: "Moderate snow fall",
        75: "Heavy snow fall",
        77: "Snow grains",
        80: "Rain showers",
        81: "Rain showers",
        82: "Rain showers",
        95: "Thunderstorm",
        96: "Thunderstorm with slight hail",
        99: "Thunderstorm with heavy hail",
    }
    return weather_codes.get(code, "Unknown weather")