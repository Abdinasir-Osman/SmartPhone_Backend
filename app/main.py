from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from fastapi.staticfiles import StaticFiles
import os

from app.controllers import payment_controller
from app.test_db import test_connection
from app.models import order
from app.database import Base, engine
from app.routes import auth, superadmin, admin, recommend, order
from app.controllers.auth_controller import create_super_admin_if_not_exists
from app.database import get_db
from app.routes.notification import router as notification_router
from app.routes.report_router import router as report_router
from app.routes import auth, superadmin, admin, recommend, order, message




load_dotenv()

# ✅ Step 1: App instance
tags_metadata = [
    {"name": "Super Admin", "description": "Manage roles and user privileges"},
    {"name": "Authentication", "description": "User signup/login functionality"},
    {"name": "Recommendation", "description": "Phone recommendation engine"},
]

app = FastAPI(title="Smartphone Recommendation API", openapi_tags=tags_metadata)

# ✅ Step 2: CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://10.0.2.2",
        "http://10.0.2.2:8000",
        "http://10.0.2.2:3000",
        "http://10.0.2.2:*",
        "http://localhost:5173",
        "http://localhost:3000",
        "http://localhost:*",
        "http://http://localhost:5043",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ✅ Step 3: DB Tables
Base.metadata.create_all(bind=engine)

# ✅ Step 4: Routers
app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(superadmin.router)
app.include_router(recommend.router)
app.include_router(order.router)
app.include_router(payment_controller.router)
app.include_router(notification_router)
app.include_router(report_router)
app.include_router(message.router)

# ✅ Step 4.0: Ensure messages folder exists
os.makedirs("uploads/messages", exist_ok=True)

# ✅ Step 4.1: Static files for uploads
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# ✅ Step 4.2: Static files for reports
os.makedirs("static/reports", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

# ✅ Step 5: DB Connection Test
test_connection()

# ✅ Step 6: Create superadmin
@app.on_event("startup")
def startup_event():
    db = next(get_db())
    create_super_admin_if_not_exists(db)

# ✅ Step 7: Root
@app.get("/")
def read_root():
    return {"message": "Welcome to the Smartphone Recommender API"}
