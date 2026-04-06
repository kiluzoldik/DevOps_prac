from fastapi import FastAPI
import uvicorn

from app.routers import router
from app.config import settings

app = FastAPI(title="FastAPI PostgreSQL Learning Project")


@app.get("/health")
def healthcheck():
    return {"status": "ok"}


app.include_router(router)


if __name__ == "__main__":
    uvicorn.run("main:app", host=settings.APP_HOST,
                port=settings.APP_PORT, reload=True)
