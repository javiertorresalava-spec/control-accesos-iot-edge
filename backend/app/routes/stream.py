from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse

router = APIRouter()

@router.get("/video_feed")
def video_feed(request: Request):

    host = request.headers.get("host")

    hostname = host.split(":")[0]

    return RedirectResponse(
        url=f"http://{hostname}:5001/video_feed"
    )