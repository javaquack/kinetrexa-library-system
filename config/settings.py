import os

class Settings:
    SECRET_KEY: str = os.getenv("SECRET_KEY", "super_secret_kinetrexa_library_key_2026_!#%")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120
    
    # Library Policies
    MAX_BORROW_LIMIT: int = 5
    DEFAULT_BORROW_DURATION_DAYS: int = 14
    DAILY_FINE_AMOUNT: float = 1.0  # $1.00 fine per day overdue

settings = Settings()
