from .lambda_common import *
import boto3, os

# Lazily create SES client to avoid import-time NoRegionError
ses = None

def handler(event, context):
    global ses
    if ses is None:
        ses = boto3.client('ses')
    # Typically triggered by EventBridge schedule; also callable by POST /reorder/sweep
    try:
        # Scan Items and compute on-hand; for brevity use a small page scan example
        items_table = dynamodb.Table(TABLE_ITEMS)
        resp = items_table.scan(Limit=100)
        triggered = []
        for item in resp.get("Items", []):
            sku = item["sku"]
            # Compute on-hand via GSI1
            q = table_ledger.query(
                IndexName="GSI_ByItem",
                KeyConditionExpression="GSI1PK = :g",
                ExpressionAttributeValues={":g": f"ITEM#{sku}"}
            )
            total = sum(Decimal(str(i.get("quantity",0))) for i in q.get("Items",[]))
            rp = Decimal(str(item.get("reorder_point",0)))
            rq = Decimal(str(item.get("reorder_qty",0)))
            if total < rp and rq > 0:
                triggered.append({"sku": sku, "suggested_qty": float(rq), "on_hand": float(total)})
                # Send email (simplified)
                ses.send_email(
                    Source=os.environ.get("SES_FROM","noreply@example.com"),
                    Destination={"ToAddresses":[os.environ.get("ORDER_EMAIL","purchasing@example.com")]},
                    Message={
                        "Subject":{"Data":"Reorder Suggestion"},
                        "Body":{"Text":{"Data": f"Item {sku}: on-hand {total} below RP {rp}. Suggest reorder {rq}."}}
                    }
                )
        return _resp(200, {"ok": True, "triggers": triggered})
    except Exception as e:
        return _resp(500, {"error": str(e)})