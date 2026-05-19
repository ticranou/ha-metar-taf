from datetime import timedelta

DOMAIN = "metar_taf"

CONF_STATIONS = "stations"

DEFAULT_SCAN_INTERVAL = timedelta(minutes=10)

METAR_URL = "https://aviationweather.gov/api/data/metar"
TAF_URL = "https://aviationweather.gov/api/data/taf"

HISTORY_MAX_POINTS = 144
