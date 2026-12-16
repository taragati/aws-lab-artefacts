import boto3
import uuid
import csv
import json
from io import StringIO

s3 = boto3.client('s3')

BUCKET_NAME = "niranjan-s3-pre-post-data"

def lambda_handler(event, context):

    print("===== EVENT RECEIVED =====")
    print(json.dumps(event))

    for record in event['Records']:

        bucket = record['s3']['bucket']['name']
        key = record['s3']['object']['key']

        print(f"Source Bucket: {bucket}")
        print(f"Source Key: {key}")

        response = s3.get_object(
            Bucket=bucket,
            Key=key
        )

        # Handle UTF BOM if present
        content = response['Body'].read().decode('utf-8-sig')

        print("===== FIRST 500 CHARS OF FILE =====")
        print(content[:500])

        csv_file = StringIO(content)

        reader = csv.DictReader(csv_file)

        print("===== DETECTED HEADERS =====")
        print(reader.fieldnames)

        if reader.fieldnames:
            reader.fieldnames = [
                field.strip().replace('\ufeff', '')
                for field in reader.fieldnames
            ]

        print("===== CLEANED HEADERS =====")
        print(reader.fieldnames)

        transformed_data = []

        row_count = 0

        for row in reader:

            row_count += 1

            print(f"===== RAW ROW {row_count} =====")
            print(row)

            # Clean row values
            row = {
                (k.strip() if k else k):
                (v.strip() if v else "")
                for k, v in row.items()
            }

            print(f"===== CLEANED ROW {row_count} =====")
            print(row)

            first_name = row.get("first_name", "")
            middle_name = row.get("middle_name", "")
            last_name = row.get("last_name", "")

            full_name = " ".join(
                x for x in [first_name, middle_name, last_name] if x
            )

            transformed_record = {
                "id": str(uuid.uuid4()),
                "full_name": full_name,
                "date_of_joining": row.get("date_of_joining"),
                "country_code": row.get("country_code"),
                "mobile": row.get("mobile"),
                "department": row.get("department"),
                "years_of_experience": int(
                    row.get("years_of_experience", 0)
                ) if row.get("years_of_experience") else 0,
                "skill": row.get("skill")
            }

            print(f"===== TRANSFORMED ROW {row_count} =====")
            print(json.dumps(transformed_record))

            transformed_data.append(transformed_record)

        print(f"Total Rows Processed: {row_count}")

        output_json = json.dumps(
            transformed_data,
            indent=4
        )

        processed_key = "processed/employee_transformed_data.json"

        print(f"Writing Output To: {processed_key}")
        print(f"Output Records Count: {len(transformed_data)}")

        s3.put_object(
            Bucket=BUCKET_NAME,
            Key=processed_key,
            Body=output_json,
            ContentType="application/json"
        )

        print("===== FILE WRITTEN SUCCESSFULLY =====")

    return {
        "statusCode": 200,
        "message": "Transformation completed successfully"
    }
