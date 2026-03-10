import json
import os
import boto3
import uuid
from datetime import datetime

dynamodb = boto3.resource('dynamodb')
sns = boto3.client('sns', region_name='us-east-1')

def lambda_handler(event, context):
    table_name = os.environ['DYNAMODB_TABLE']
    sns_topic_arn = os.environ['SNS_TOPIC_ARN']
    region = os.environ['REGION']
    user_email = os.environ['USER_EMAIL']
    repo_url = os.environ['REPO_URL']
    
    table = dynamodb.Table(table_name)
    
    record_id = str(uuid.uuid4())
    timestamp = datetime.utcnow().isoformat()
    
    table.put_item(Item={
        'id': record_id,
        'timestamp': timestamp,
        'region': region
    })
    
    sns.publish(
        TopicArn=sns_topic_arn,
        Message=json.dumps({
            'email': user_email,
            'source': 'Lambda',
            'region': region,
            'repo': repo_url
        })
    )
    
    return {
        'statusCode': 200,
        'body': json.dumps({
            'message': 'Greeting logged successfully',
            'region': region,
            'id': record_id
        })
    }
