import json
import os
import boto3

ecs = boto3.client('ecs')

def lambda_handler(event, context):
    cluster = os.environ['ECS_CLUSTER']
    task_definition = os.environ['ECS_TASK_DEFINITION']
    subnet_id = os.environ['SUBNET_ID']
    security_group_id = os.environ['SECURITY_GROUP_ID']
    region = os.environ['REGION']
    
    response = ecs.run_task(
        cluster=cluster,
        taskDefinition=task_definition,
        launchType='FARGATE',
        networkConfiguration={
            'awsvpcConfiguration': {
                'subnets': [subnet_id],
                'securityGroups': [security_group_id],
                'assignPublicIp': 'ENABLED'
            }
        }
    )
    
    task_arn = response['tasks'][0]['taskArn'] if response['tasks'] else None
    
    return {
        'statusCode': 200,
        'body': json.dumps({
            'message': 'ECS task dispatched successfully',
            'region': region,
            'taskArn': task_arn
        })
    }
