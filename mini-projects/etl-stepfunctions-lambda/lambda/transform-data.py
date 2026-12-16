import boto3
import uuid

dynamodb = boto3.client('dynamodb')
table_name = 'FRAUD_CHEQUES_TABLE'

def lambda_handler(event, context):

    print(event)

    found = 'false'

    transactions = event[0]
    fraud_records = event[1]

    transaction_cheques = {
        txn["chequenumber"]
        for txn in transactions
        if txn["chequenumber"]
    }

    for record in fraud_records:

        if record.get("fraud") == "Y":

            if record.get("chequenumber") in transaction_cheques:

                found = 'true'

                dynamodb.put_item(
                    TableName=table_name,
                    Item={
                        'id': {'S': str(uuid.uuid4())},
                        'role': {'S': 'FRAUD'},
                        'chequenumber': {'S': record['chequenumber']},
                        'issuername': {'S': record['issuername']},
                        'issuerbank': {'S': record['issuerbank']}
                    }
                )

    return {
        "fraud": found
    }
