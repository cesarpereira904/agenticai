from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.providers import router as providers_router
from app.api.workflows import router as workflows_router
from app.api.workflow_graph import router as workflow_graph_router
from app.api.connections import router as connections_router


app = FastAPI(
    title="AgenticAI",
    version="0.1.0",
)

app.include_router(providers_router)
app.include_router(workflows_router)
app.include_router(workflow_graph_router)
app.include_router(connections_router)


@app.get("/health")
def health():
    return {"status": "ok"}
