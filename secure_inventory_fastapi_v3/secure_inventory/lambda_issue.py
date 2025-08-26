from .lambda_common import *
import uuid

def handler(event, context):
    try:
        body = json.loads(event.get("body","") or "{}")
        required = ["item_sku","location_id","quantity"]
        for r in required:
            if r not in body: return _resp(400, {"error": f"Missing {r}"})
        if body.get("quantity",0) <= 0: return _resp(400, {"error": "Quantity must be > 0"})
        ts = _now_iso()
        item = {
            "PK": f"LEDGER#{body['item_sku']}#{body['location_id']}",
            "SK": f"TS#{ts}",
            "GSI1PK": f"ITEM#{body['item_sku']}",
            "GSI1SK": f"TS#{ts}",
            "GSI2PK": f"LOC#{body['location_id']}",
            "GSI2SK": f"TS#{ts}",
            "movement_type": "ISSUE",
            "quantity": _dec(-abs(body["quantity"])),
            "reference": body.get("reference") or str(uuid.uuid4()),
            "user_id": event.get("requestContext",{}).get("authorizer",{}).get("claims",{}).get("cognito:username","unknown"),
            "notes": body.get("notes","")
        }
        table_ledger.put_item(Item=item)
        return _resp(200, {"ok": True, "timestamp": ts, "reference": item["reference"]})
    except Exception as e:
        return _resp(500, {"error": str(e)})