import os, json, decimal, datetime
from decimal import Decimal
import boto3

dynamodb = boto3.resource('dynamodb')
TABLE_LEDGER = os.environ.get('TABLE_LEDGER', 'InventoryLedger')
TABLE_ITEMS = os.environ.get('TABLE_ITEMS', 'Items')
table_ledger = dynamodb.Table(TABLE_LEDGER)
table_items = dynamodb.Table(TABLE_ITEMS)

def _dec(n):
    if isinstance(n, (int, float)): return Decimal(str(n))
    if isinstance(n, Decimal): return n
    raise ValueError("Quantity must be number")

def _now_iso():
    return datetime.datetime.utcnow().replace(microsecond=0).isoformat()+"Z"

def _resp(code, body):
    return {
        "statusCode": code,
        "headers": {"Content-Type":"application/json"},
        "body": json.dumps(body, default=str)
    }