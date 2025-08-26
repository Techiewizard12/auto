from .lambda_common import *
from collections import defaultdict

def handler(event, context):
    try:
        sku = event.get("pathParameters",{}).get("sku")
        if not sku: return _resp(400, {"error":"Missing sku"})
        params = event.get("queryStringParameters") or {}
        location_id = params.get("location_id") if params else None
        total = Decimal('0')
        per_loc = defaultdict(Decimal)
        if location_id:
            pk = f"LEDGER#{sku}#{location_id}"
            resp = table_ledger.query(
                KeyConditionExpression="PK = :pk",
                ExpressionAttributeValues={":pk": pk}
            )
            for i in resp.get("Items", []):
                q = Decimal(str(i.get("quantity",0)))
                total += q
                per_loc[location_id] += q
        else:
            # Query by GSI1 (by item across locations)
            resp = table_ledger.query(
                IndexName="GSI_ByItem",
                KeyConditionExpression="GSI1PK = :g",
                ExpressionAttributeValues={":g": f"ITEM#{sku}"}
            )
            for i in resp.get("Items", []):
                q = Decimal(str(i.get("quantity",0)))
                total += q
                # Extract location from PK suffix
                pk = i.get("PK","")
                loc = pk.split("#")[-1] if "#" in pk else "UNKNOWN"
                per_loc[loc] += q

        return _resp(200, {
            "item_sku": sku,
            "on_hand_total": float(total),
            "per_location": [{"location_id": k, "on_hand": float(v)} for k,v in per_loc.items()]
        })
    except Exception as e:
        return _resp(500, {"error": str(e)})