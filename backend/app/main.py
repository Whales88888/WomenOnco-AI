from fastapi import FastAPI

app = FastAPI(
    title="WomenOnco AI",
    description="Integrated AI platform for women's cancer intelligence and research.",
    version="0.1.0",
)


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "project": "WomenOnco AI",
    }