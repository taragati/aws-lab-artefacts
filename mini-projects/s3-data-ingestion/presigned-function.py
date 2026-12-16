import json
import boto3
from botocore.config import Config

BUCKET_NAME = "niranjan-s3-pre-post-data"

s3 = boto3.client(
    "s3",
    region_name="us-west-1",
    endpoint_url="https://s3.us-west-1.amazonaws.com",
    config=Config(
        signature_version="s3v4",
        s3={
            "addressing_style": "virtual"
        }
    )
)

def lambda_handler(event, context):

    file_name = event.get(
        "fileName",
        "uploads/employee-raw-data.csv"
    )

    file_type = event.get("fileType", "text/csv")

    try:
        url = s3.generate_presigned_url(
            ClientMethod="put_object",
            Params={
                "Bucket": BUCKET_NAME,
                "Key": file_name,
                "ContentType": file_type
            },
            ExpiresIn=600
        )

        print("Generated URL:", url.split("?")[0])
        print("Signature V4:", "X-Amz-Algorithm=" in url)

        return {
            "statusCode": 200,
            "headers": {
                "Content-Type": "application/json"
            },
            "body": json.dumps({
                "uploadUrl": url,
                "fileKey": file_name
            })
        }

    except Exception as e:
        print("Error:", str(e))
        return {
            "statusCode": 500,
            "body": json.dumps({"error": str(e)})
        }
