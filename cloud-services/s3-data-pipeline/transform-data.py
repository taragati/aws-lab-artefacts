
import json
import boto3
import urllib.parse
import os
import hashlib
from datetime import datetime, timezone
from botocore.exceptions import ClientError

# AWS Clients
s3 = boto3.client("s3")
dynamodb = boto3.resource("dynamodb")

# DynamoDB Tables
ORDERS_TABLE = os.environ.get("ORDERS_TABLE", "CustomerOrders")
orders_table = dynamodb.Table(ORDERS_TABLE)

# --------------------------------------------------
# Method 1: Read Data from S3
# --------------------------------------------------

def read_s3_file(bucket, key):

    response = s3.get_object(
        Bucket=bucket,
        Key=key
    )

    file_content = response["Body"].read().decode("utf-8")

    return json.loads(file_content)


# --------------------------------------------------
# Method 2: Insert Records into DynamoDB
# --------------------------------------------------

def insert_records(records):

    for record in records:
        try:
            orders_table.put_item(
                Item={
                    "order_id": record["order_id"],
                    "customer_id": record["customer_id"],
                    "customer_name": record["customer_name"],
                    "city": record["city"],
                    "purchase_amount": record["purchase_amount"],
                    "order_status": record["order_status"]
                },
                ConditionExpression="attribute_not_exists(order_id)"
            )
            print(f"Inserted order: {record['order_id']}")

        except ClientError as error:
            if error.response["Error"]["Code"] == \
                    "ConditionalCheckFailedException"
                print(f"Duplicate skipped: {record['order_id']}")
            else:
                raise


# --------------------------------------------------
# Method 3: Lambda Handler
# --------------------------------------------------

def lambda_handler(event, context):

    print("Received S3 Event:", json.dumps(event))

    for record in event["Records"]:

        # Extract S3 Event Information
        bucket = record["s3"]["bucket"]["name"]

        key = urllib.parse.unquote_plus(
            record["s3"]["object"]["key"]
        )

        version_id = record["s3"]["object"].get("versionId")

        print(f"Processing file: s3://{bucket}/{key}")

        # Read JSON File from S3
        data = read_s3_file(bucket, key)

        # Support both single JSON object and JSON array
        records = data if isinstance(data, list) else [data]

        # Insert into DynamoDB
        insert_records(records)

        print(
            f"Successfully processed {len(records)} records"
        )

    return {
        "statusCode": 200,
        "body": json.dumps(
            "S3 data successfully processed"
        )
    }
