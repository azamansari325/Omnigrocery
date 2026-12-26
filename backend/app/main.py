# app/main.py
from fastapi import FastAPI
from .database import engine, Base
from .models import * # Syncs models with the declarative base
from .routers import auth, receipts , users , inventory, shopping_list, budget, compare
from apscheduler.schedulers.background import BackgroundScheduler
from .services.scheduled_jobs import check_expiring_items, check_budget_alerts
from fastapi.middleware.cors import CORSMiddleware

# Tell SQLAlchemy to create all tables if they don't exist yet
Base.metadata.create_all(bind=engine)

app = FastAPI(title="OmniGrocery Backend API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:63841",
        "http://127.0.0.1:63841",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

scheduler = BackgroundScheduler()

@app.on_event("startup")
def start_scheduler():
    scheduler.add_job(check_expiring_items, "interval", minutes=60, id="check_expiring_items")
    scheduler.add_job(check_budget_alerts, "interval", minutes=60, id="check_budget_alerts")
    scheduler.start()

@app.on_event("shutdown")
def stop_scheduler():
    scheduler.shutdown()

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