import os

from dotenv import load_dotenv

load_dotenv()


# JWT Configuration
JWT_PRIVATE_KEY = os.getenv("JWT_PRIVATE_KEY", "").replace(
    "\\n", "\n"
)  # Load RS256 private key
JWT_PUBLIC_KEY = os.getenv("JWT_PUBLIC_KEY", "").replace(
    "\\n", "\n"
)  # Load RS256 public key
JWT_ALGORITHM = "RS256"
JWT_KID = os.getenv("JWT_KID", "2025-11")  # Key ID for rotation
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "15"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))
DEFAULT_COUNTRY_CODE = "+237"
