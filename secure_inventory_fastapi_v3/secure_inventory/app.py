from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from typing import Optional
import json

from secure_inventory import lambda_receive, lambda_issue, lambda_transfer, lambda_get_onhand

app = FastAPI(title="Secure Inventory API (FastAPI adapter)", version="1.0.0")

def lambda_adapter(handler, body: Optional[dict]=None, path_params: Optional[dict]=None, query: Optional[dict]=None, username: str="webuser"):
    event = {
        "body": json.dumps(body) if body is not None else None,
        "pathParameters": path_params or {},
        "queryStringParameters": query or {},
        "requestContext": {"authorizer":{"claims":{"cognito:username": username}}}
    }
    resp = handler(event, context={})
    status = resp.get("statusCode", 200)
    body = resp.get("body")
    data = json.loads(body) if isinstance(body, str) else (body or {})
    return status, data

@app.post("/inventory/receive")
async def receive(payload: dict, request: Request):
    status, data = lambda_adapter(lambda_receive.handler, body=payload)
    return JSONResponse(status_code=status, content=data)

@app.post("/inventory/issue")
async def issue(payload: dict, request: Request):
    status, data = lambda_adapter(lambda_issue.handler, body=payload)
    return JSONResponse(status_code=status, content=data)

@app.post("/inventory/transfer")
async def transfer(payload: dict, request: Request):
    status, data = lambda_adapter(lambda_transfer.handler, body=payload)
    return JSONResponse(status_code=status, content=data)

@app.get("/inventory/{sku}/onhand")
async def get_onhand(sku: str, location_id: Optional[str]=None):
    status, data = lambda_adapter(lambda_get_onhand.handler, path_params={"sku": sku}, query={"location_id": location_id} if location_id else {})
    return JSONResponse(status_code=status, content=data)

@app.get("/inventory/{sku}/ledger")
async def get_ledger(sku: str):
    raise HTTPException(status_code=501, detail="Not implemented in starter")

@app.post("/reorder/sweep")
async def reorder_sweep():
    from secure_inventory import lambda_reorder_sweep
    status, data = lambda_adapter(lambda_reorder_sweep.handler, body={})
    return JSONResponse(status_code=status, content=data)