import requests
import base64
import datetime
import os
from fastapi import FastAPI, Header, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field
from typing import Annotated
from pathlib import Path

app = FastAPI()

origins = [
    "http://localhost:5173",
]

static_dir = os.path.join(os.path.dirname(__file__), "../client/dist")

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

async def get_user_api_key(x_user_api_key: str = Header(...)):
    if not x_user_api_key:
        raise HTTPException(status_code=401, detail="API key required")
    return x_user_api_key

# Serve the web page
app.mount("/assets", StaticFiles(directory=os.path.join(static_dir, "assets")), name="assets")

# Mounts image directory as route
os.makedirs("images", exist_ok=True)
app.mount("/images", StaticFiles(directory="images"), name="images")

NonEmptyStr = Annotated[str, Field(min_length=1)]

class Prompt(BaseModel):
    model: NonEmptyStr
    message: NonEmptyStr

@app.get("/{full_path:path}")
def serve_react(full_path: str):
    return FileResponse(os.path.join(static_dir, "index.html"))    

@app.post("/image", status_code=200)
async def image(prompt: Prompt, API_KEY_REF: str = Depends(get_user_api_key)):
    file_name = f"./images/{datetime.datetime.now()}.png"
    url = "https://openrouter.ai/api/v1/images"

    headers = {
        "Authorization": f"Bearer {API_KEY_REF}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": prompt.model,
        "messages": [
            {
                "role": "user",
                "content": prompt.message
            }
        ],
        "modalities": ["image"]
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=60)
        response.raise_for_status()
        result = response.json()
    except requests.Timeout as exc:
        raise HTTPException(status_code=504, detail="Image generation request timed out") from exc
    except requests.HTTPError as exc:
        try:
            error = exc.response.json()["error"] if exc.response is not None else str(exc)
        except (ValueError, KeyError, TypeError):
            error = exc.response.text if exc.response is not None else str(exc)
        print({"error": error})
        status_code = exc.response.status_code if exc.response is not None else 502
        return JSONResponse(status_code=status_code, content={"error": error})

    if not isinstance(result, dict):
        raise HTTPException(status_code=502, detail="Image generation provider returned an invalid response")

    if result.get("choices"):
        message = result["choices"][0]["message"]
        if message.get("images"):
            for image in message["images"]:
                image_url = image["image_url"]["url"]
                base64_string = image_url.split(",", 1)[-1] # Strips the URL and returns a base64_string
                Path(file_name).parent.mkdir(parents=True, exist_ok=True)
                with open(file_name, "wb") as f:
                    f.write(base64.b64decode(base64_string)) # Creates a file from base64 string

    # Send the response from OpenRouter to the client
    return {"result": result, "file_name": file_name}


# Registered last so the static root never shadows API routes/methods
app.mount("/", StaticFiles(directory="../client/dist", html=True), name="client")
