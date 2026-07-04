from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from emobot.di_container import container
from emobot.api.routes import router
from emobot.session_manager import SessionManager, session_manager
from emobot.config_validator import ConfigValidator, validate_and_print

def create_app() -> FastAPI:
    """Factory to create and configure the FastAPI application."""

    # Pre-flight Domain validations
    validate_and_print()

    # DI Registration bounds
    container.register_singleton(SessionManager, lambda: session_manager)
    container.register_singleton(ConfigValidator, lambda: validate_and_print)

    app = FastAPI(title="Emobot Enhanced Enterprise Core")

    allowed_origins = [
        "http://localhost:3000",
        "http://localhost:5173", 
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173"
    ]

    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )

    limiter = Limiter(key_func=get_remote_address)
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    # Wire the Domain API Routes
    app.include_router(router, prefix="/api")

    return app

app = create_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("emobot.api.main:app", host="0.0.0.0", port=8000, reload=True)
