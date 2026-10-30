import os
import json
import boto3

sqs = boto3.client('sqs')
NOTIFY_QUEUE_URL = os.environ['NOTIFY_QUEUE_URL']
# Browser origin allowed to call this API (the CloudFront distribution). Set by CDK.
ALLOWED_ORIGIN = os.environ.get('ALLOWED_ORIGIN', '')

def cors_headers():
    return {
        'Content-Type': 'application/json',
        'Access-Control-Allow-Origin': ALLOWED_ORIGIN,
        'Vary': 'Origin',
    }

def lambda_handler(event, context):
    """
    Polls NotifyQueue and returns messages for web UI display.
    """
    try:
        # Receive up to 10 messages
        response = sqs.receive_message(
            QueueUrl=NOTIFY_QUEUE_URL,
            MaxNumberOfMessages=10,
            WaitTimeSeconds=5,
            AttributeNames=['All'],
            MessageAttributeNames=['All']
        )
        
        messages = []
        if 'Messages' in response:
            for msg in response['Messages']:
                try:
                    body = json.loads(msg['Body'])
                    
                    # Transform message format for UI
                    # NOTE: Source data has lat/lon reversed - swap them here
                    source_lat = body.get('latitude', 0)
                    source_lon = body.get('longitude', 0)
                    
                    # Only the fields the dashboard renders. Health attributes (ANC/PNC status,
                    # medical conditions) and the phone number stay out of the browser response.
                    transformed = {
                        'id': msg['MessageId'],
                        'advice': body.get('advice', ''),
                        'temperature': body.get('temperatureMax', 0),
                        'facility': body.get('facility_name', 'Unknown Facility'),
                        'language': body.get('language', 'en'),
                        'latitude': source_lon,  # Swapped: use source longitude as latitude
                        'longitude': source_lat,  # Swapped: use source latitude as longitude
                        'timestamp': msg['Attributes'].get('SentTimestamp', ''),
                    }
                    
                    messages.append(transformed)
                    
                    # Delete after a successful read so recipient data does not sit in the queue
                    # for the full retention period.
                    sqs.delete_message(
                        QueueUrl=NOTIFY_QUEUE_URL,
                        ReceiptHandle=msg['ReceiptHandle']
                    )
                except Exception as e:
                    print(f"Error parsing message {msg.get('MessageId')}: {type(e).__name__}")
                    continue
        
        return {
            'statusCode': 200,
            'headers': cors_headers(),
            'body': json.dumps({
                'messages': messages,
                'count': len(messages)
            })
        }
    
    except Exception as e:
        print(f"Error polling queue: {type(e).__name__}")
        return {
            'statusCode': 500,
            'headers': cors_headers(),
            'body': json.dumps({
                'error': 'Unable to fetch messages'
            })
        }
