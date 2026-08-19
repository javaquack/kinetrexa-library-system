import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from database.connection import init_db
from core.exceptions import LibraryException
from ui.web.api.auth import router as auth_router
from ui.web.api.books import router as books_router
from ui.web.api.transactions import router as transactions_router

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize database tables on start
    logger.info("Initializing database...")
    init_db()
    logger.info("Database initialized successfully.")
    yield

app = FastAPI(
    title="Library Management System",
    description="A production-ready REST API and single page application for a library system.",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware for local development flexibility
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register custom exception handler
@app.exception_handler(LibraryException)
def library_exception_handler(request: Request, exc: LibraryException):
    logger.warning(f"LibraryException raised: {exc.message} (status_code={exc.status_code})")
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.message}
    )

# Include API Routers
app.include_router(auth_router)
app.include_router(books_router)
app.include_router(transactions_router)

# Mount static folder
app.mount("/static", StaticFiles(directory="ui/web/static"), name="static")

@app.get("/")
def read_root():
    """Serves the main single page web application."""
    return FileResponse("ui/web/templates/index.html")
