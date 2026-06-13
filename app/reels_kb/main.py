import uvicorn

from reels_kb.api.app import create_app

app = create_app()


def run_api() -> None:
    uvicorn.run("reels_kb.main:app", host="0.0.0.0", port=8000, reload=False)


if __name__ == "__main__":
    run_api()
