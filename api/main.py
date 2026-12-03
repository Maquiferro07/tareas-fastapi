from fastapi import FastAPI

app = FastAPI(title="API de gestión de tareas")


@app.get("/")
def health():
    return {"status": "ok", "message": "Bienvenida a la API de gestión de tareas"}
