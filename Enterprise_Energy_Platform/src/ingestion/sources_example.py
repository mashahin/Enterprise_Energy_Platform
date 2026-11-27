"""Examples of source definitions; REST requires an authorized endpoint."""
from pathlib import Path
from src.ingestion.readers import read_xml, read_rest_json

ROOT = Path(__file__).resolve().parents[2]

if __name__ == "__main__":
    weather = read_xml(ROOT / "data/raw/weather_sample.xml", "observation")
    print(weather.head())
    # Example only: replace with an authorized endpoint and set API_TOKEN.
    # records = read_rest_json("https://api.example.org/records",
    #                          token="YOUR_TOKEN_FROM_ENVIRONMENT")
