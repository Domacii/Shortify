from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse, FileResponse
from pydantic import BaseModel, HttpUrl
from pymongo import MongoClient
import time
import random
from pymongo.errors import DuplicateKeyError

client = MongoClient('localhost', 27017)
shortify_db = client['shortify']
original_url = shortify_db['urls']

BASE62 = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"

CUSTOM_EPOCH = 1767225600000

def encode_base62(num: int) -> str:
    if num == 0:
        return BASE62[0]
    result = []
    while num > 0:
        result.append(BASE62[num % 62])
        num //= 62
    return "".join(reversed(result))

def generate_short_code() -> str:
    now_ms = time.time_ns() // 1000000
    delta_ms = now_ms - CUSTOM_EPOCH
    combined  = delta_ms*100 + random.randint(0 , 99)
    return encode_base62(combined)

app = FastAPI()

class FullUrl(BaseModel):
    website: HttpUrl

@app.get("/")
def read_index():
    return FileResponse("templates/index.html")
@app.post("/Shortify")
def shortify(url: FullUrl, request: Request):
    for i in range(10):
        short_code = generate_short_code()
        try:
            original_url.insert_one({
                "_id": short_code,
                "FullUrl": str(url.website)
            })
            return {"short_url": f"{request.base_url}{short_code}",}
        except DuplicateKeyError:
            continue

    raise HTTPException(status_code=500, detail="Couldn't generate short code")

@app.get("/{short_code}")
def deshortify(short_code: str):
    record = original_url.find_one({"_id": short_code})
    if not record:
        raise HTTPException(status_code=404, detail="Not Found")
    return RedirectResponse(url=record["FullUrl"], status_code=307)

#uvicorn testdb:app --host 127.0.0.1 --port 8000