import os
import json
import time
import ssl
import boto3
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.ssl_ import create_urllib3_context

# Environment variables set by CDK
TOMORROW_IO_SECRET_NAME = os.environ['TOMORROW_IO_SECRET_NAME']
WEATHER_RESULT_QUEUE_URL = os.environ['WEATHER_RESULT_QUEUE_URL']
TEMP_THRESHOLD_C = float(os.environ.get('TEMP_THRESHOLD_C', 32))

# Configurable threshold field and operator (for different use cases)
THRESHOLD_FIELD = os.environ.get('THRESHOLD_FIELD', 'temperature')
THRESHOLD_OPERATOR = os.environ.get('THRESHOLD_OPERATOR', 'gte')  # gte, lte, eq

sqs = boto3.client("sqs")
secretsmanager = boto3.client("secretsmanager")

# DEMO MODE: when 'true', every location is forwarded regardless of temperature (testing only).
# Controlled by the DEMO_MODE environment variable set in the CDK stack; defaults to off.
DEMO_MODE = os.environ.get('DEMO_MODE', 'false').strip().lower() == 'true'

# Create a custom SSL context that enforces TLS 1.2+
class TLSAdapter(HTTPAdapter):
    def init_poolmanager(self, *args, **kwargs):
        ctx = create_urllib3_context()
        ctx.minimum_version = ssl.TLSVersion.TLSv1_2
        kwargs['ssl_context'] = ctx
        return super().init_poolmanager(*args, **kwargs)

# Create a session with secure TLS configuration
session = requests.Session()
session.mount('https://', TLSAdapter())

TOMORROW_IO_FORECAST_URL = "https://api.tomorrow.io/v4/weather/forecast"

_api_key = None

def get_api_key():
    """
    Read the Tomorrow.io API key from Secrets Manager once per container and cache it.
    The key is fetched at runtime with the function's execution role, so it never appears
    in environment variables, the CloudFormation template, or CloudWatch Logs.
    """
    global _api_key
    if _api_key is None:
        secret = secretsmanager.get_secret_value(SecretId=TOMORROW_IO_SECRET_NAME)
        _api_key = secret['SecretString'].strip()
    return _api_key

def lambda_handler(event, context):
    """
    Fetches weather forecasts from Tomorrow.io for queued locations.
    Filters by temperature threshold (unless DEMO_MODE is True).
    """
    records = event['Records']
    total_records = len(records)
    print(f"[WeatherFetchFn] Processing {total_records} location messages")

    # Rate limiting: process max 10 locations per invocation
    records = records[:10]
    processed = 0

    for record in records:
        msg = json.loads(record['body'])
        
        lat = msg.get("latitude")
        lon = msg.get("longitude")
        today = msg.get("todayDate")

        # Daily forecast request. The API key travels in a request header, not in the URL,
        # so it cannot leak through exception messages or access logs that include the URL.
        params = {"location": f"{lat},{lon}", "timesteps": "1d"}
        headers = {"apikey": get_api_key(), "accept": "application/json"}

        try:
            response = session.get(TOMORROW_IO_FORECAST_URL, params=params, headers=headers, timeout=10)
            response.raise_for_status()
            data = response.json()
            print(f"[WeatherFetchFn] Successfully fetched weather data")
        except requests.RequestException as e:
            # Log the exception class and HTTP status only. The raw exception text includes
            # the request URL and must not be written to logs.
            status = getattr(getattr(e, 'response', None), 'status_code', None)
            print(f"[WeatherFetchFn] Failed to fetch weather data: {type(e).__name__} status={status}")
            continue

        try:
            daily = data["timelines"]["daily"][0]
            max_temp = float(daily["values"]["temperatureMax"])
        except (KeyError, IndexError, TypeError, ValueError) as e:
            print(f"[WeatherFetchFn] Could not parse forecast: {type(e).__name__}")
            continue

        # Temperature filtering logic
        # DEMO_MODE: Send all results regardless of temperature
        # Production: Only send if max_temp >= TEMP_THRESHOLD_C
        if DEMO_MODE or max_temp >= TEMP_THRESHOLD_C:
            result_msg = {
                "latitude": lat,
                "longitude": lon,
                "todayDate": today,
                "temperatureMax": max_temp,
                "contact_uuid": msg.get("contact_uuid"),
                "language": msg.get("language", "en"),
                "anc_pnc_value": msg.get("anc_pnc_value"),
                "medical_conditions": msg.get("medical_conditions"),
                "status": msg.get("status"),
                "facility_code": msg.get("facility_code"),
                "facility_name": msg.get("facility_name"),
                "phone_number": msg.get("phone_number"),
                "lastAlertedDate": msg.get("lastAlertedDate"),
            }
            
            sqs.send_message(
                QueueUrl=WEATHER_RESULT_QUEUE_URL,
                MessageBody=json.dumps(result_msg)
            )
            
            print(f"[WeatherFetchFn] Severe weather event detected and queued")
            processed += 1

        # Rate limiting: Tomorrow.io free tier allows 500 calls/day
        # Sleep prevents hitting rate limits when processing multiple locations
        # NOTE: If SMS sending to Africa's Talking fails due to rate limits, uncomment the line below
        # time.sleep(0.5)  # nosemgrep: arbitrary-sleep

    return {
        "statusCode": 200,
        "processed_locations": processed,
        "original_messages": total_records
    }
