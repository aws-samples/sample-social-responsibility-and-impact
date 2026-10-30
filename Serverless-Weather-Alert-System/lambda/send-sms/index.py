import os
import json
import ssl
import boto3
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.ssl_ import create_urllib3_context

# ENVIRONMENT VARIABLES (set by CDK)
# SMS_SECRET_NAME points at a Secrets Manager secret with JSON {"apiKey": "...", "username": "..."}.
# Credentials are read at runtime with the execution role; they are never stored in env vars.
SMS_SECRET_NAME = os.environ.get('SMS_SECRET_NAME', '')
AT_SENDER_ID = os.environ.get('AT_SENDER_ID', 'WeatherAlert')

secretsmanager = boto3.client('secretsmanager')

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

_credentials = None

def get_credentials():
    """Read Africa's Talking credentials from Secrets Manager once per container and cache them."""
    global _credentials
    if _credentials is None:
        if not SMS_SECRET_NAME:
            raise RuntimeError("SMS_SECRET_NAME is not configured")
        secret = secretsmanager.get_secret_value(SecretId=SMS_SECRET_NAME)
        creds = json.loads(secret['SecretString'])
        if not creds.get('apiKey') or not creds.get('username'):
            raise RuntimeError("SMS secret must contain apiKey and username")
        _credentials = creds
    return _credentials

def send_sms(phone, message):
    """Send SMS via Africa's Talking API."""
    url = "https://api.africastalking.com/version1/messaging"
    print(f"Attempting to send SMS. Message length: {len(message)} chars")
    print(f"AT_SENDER_ID: {AT_SENDER_ID}")

    try:
        creds = get_credentials()
        headers = {
            "apiKey": creds['apiKey'],
            "Content-Type": "application/x-www-form-urlencoded"
        }
        payload = {
            "username": creds['username'],
            "to": phone,
            "message": message,
            "from": AT_SENDER_ID
        }
        # Timeout set to 30 seconds to prevent Lambda from hanging if API is unresponsive
        response = session.post(url, data=payload, headers=headers, timeout=30)
        response.raise_for_status()
        
        json_resp = response.json()
        # Log only status, not full response which may contain sensitive data
        status = json_resp.get('SMSMessageData', {}).get('Recipients', [{}])[0].get('status', 'unknown')
        print(f"Africa's Talking Response Status: {status}")
        return json_resp
    except Exception as e:
        # Log the exception class and HTTP status only; never the payload or headers.
        http_status = getattr(getattr(e, 'response', None), 'status_code', None)
        error = f"{type(e).__name__} status={http_status}"
        print(f"Exception sending SMS via Africa's Talking: {error}")
        return {"error": error}

def lambda_handler(event, context):
    """
    Process messages from NotifyQueue and send SMS.
    """
    processed = 0
    
    for record in event.get('Records', []):
        try:
            msg = json.loads(record['body'])
            phone = msg.get('phone_number')
            advice = msg.get('advice')
            
            if not phone or not advice:
                missing = [k for k in ('phone_number', 'advice') if not msg.get(k)]
                # Log only which field is missing and the SQS message id; the body holds PII
                print(f"[SendAdviceSMSFn] Skipping message {record.get('messageId')}: missing {missing}")
                continue
            
            print(f"[SendAdviceSMSFn] Sending SMS notification")
            result = send_sms(phone, advice)
            
            if 'error' not in result:
                processed += 1
                print(f"[SendAdviceSMSFn] Successfully sent SMS notification")
            else:
                print(f"[SendAdviceSMSFn] Failed to send SMS notification: {result['error']}")
                
        except Exception as e:
            print(f"[SendAdviceSMSFn] Error processing record: {type(e).__name__}")
            continue
    
    return {
        "statusCode": 200,
        "processed": processed
    }
