from fastapi import APIRouter

router = APIRouter()


@router.api_route("/health", methods=["GET", "HEAD"])  # monitors often send HEAD
def health() -> dict[str, str]:
    return {"status": "ok"}
