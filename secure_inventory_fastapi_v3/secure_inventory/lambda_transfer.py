from .lambda_common import *
import uuid

def handler(event, context):
    try:
        body = json.loads(event.get("body","") or "{}")
        required = ["item_sku","from_location_id","to_location_id","quantity"]
        for r in required:
            if r not in body: return _resp(400, {"error": f"Missing {r}"})
        if body["from_location_id"] == body["to_location_id"]:
            return _resp(400, {"error": "from_location_id and to_location_id cannot match"})
        if body.get("quantity",0) <= 0: return _resp(400, {"error": "Quantity must be > 0"})
        ts = _now_iso()
        ref = body.get("reference") or str(uuid.uuid4())
        # OUT
        out_item = {
            "PK": f"LEDGER#{body['item_sku']}#{body['from_location_id']}",
            "SK": f"TS#{ts}",
            "GSI1PK": f"ITEM#{body['item_sku']}",
            "GSI1SK": f"TS#{ts}",
            "GSI2PK": f"LOC#{body['from_location_id']}",
            "GSI2SK": f"TS#{ts}",
            "movement_type": "TRANSFER_OUT",
            "quantity": _dec(-abs(body["quantity"])),
            "reference": ref,
            "user_id": event.get("requestContext",{}).get("authorizer",{}).get("claims",{}).get("cognito:username","unknown"),
            "notes": body.get("notes","")
        }
        # IN
        in_item = {
            "PK": f"LEDGER#{body['item_sku']}#{body['to_location_id']}",
            "SK": f"TS#{ts}",
            "GSI1PK": f"ITEM#{body['item_sku']}",
            "GSI1SK": f"TS#{ts}",
            "GSI2PK": f"LOC#{body['to_location_id']}",
            "GSI2SK": f"TS#{ts}",
            "movement_type": "TRANSFER_IN",
            "quantity": _dec(abs(body["quantity"])),
            "reference": ref,
            "user_id": event.get("requestContext",{}).get("authorizer",{}).get("claims",{}).get("cognito:username","unknown"),
            "notes": body.get("notes","")
        }
        # Write both
        dynamodb.batch_write_item(RequestItems={
            TABLE_LEDGER: [
                {"PutRequest": {"Item": out_item}},
                {"PutRequest": {"Item": in_item}}
            ]
        })
        return _resp(200, {"ok": True, "timestamp": ts, "reference": ref})
    except Exception as e:
        return _resp(500, {"error": str(e)})