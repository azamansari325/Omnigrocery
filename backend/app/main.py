# app/main.py
from fastapi import FastAPI
from .database import engine, Base
from .models import * # Syncs models with the declarative base
from .routers import auth, receipts , users , inventory, shopping_list, budget, compare

# Tell SQLAlchemy to create all tables if they don't exist yet
Base.metadata.create_all(bind=engine)

app = FastAPI(title="OmniGrocery Backend API", version="1.0.0")

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(receipts.router)
app.include_router(inventory.router)
app.include_router(shopping_list.router)
app.include_router(budget.router)
app.include_router(compare.router)

@app.get("/")
def read_root():
    return {"message": "Welcome to the OmniGrocery API Production Suite!"}