# Authentication Service

A comprehensive authentication and user management service built with FastAPI and MongoDB. This service provides secure user registration, authentication, session management, and profile management with JWT token-based authentication.

## 🚀 Features

### Authentication
- **Multi-channel Registration**: Support for email and phone number registration
- **Secure Login**: Password-based authentication with multiple identifier support (email, username, phone)
- **JWT Tokens**: RS256 signed JWT tokens with refresh token support
- **Session Management**: Track and manage user sessions across multiple devices
- **Email/Phone Verification**: OTP-based verification system

### User Management
- **User Profiles**: Comprehensive user profile management
- **Role-based Access**: Support for user roles and permissions
- **Admin Operations**: Administrative user management capabilities
- **Account Security**: Password validation, account suspension, verification status

### Security
- **RS256 JWT**: Asymmetric key cryptography for token signing
- **Password Hashing**: Bcrypt-based secure password storage
- **Public Key Endpoint**: Gateway integration for token verification
- **Session Tracking**: IP and device-based session monitoring

## 🏗️ Architecture

### Core Components

- **FastAPI Application**: Modern async web framework
- **MongoDB**: Document database for user data storage
- **JWT Authentication**: Token-based stateless authentication
- **Repository Pattern**: Clean separation of data access logic
- **Service Layer**: Business logic abstraction

### Project Structure

```
app/
├── main.py              # FastAPI application setup
├── config.py            # Configuration management
├── models.py            # Pydantic models
├── schemas.py           # API request/response schemas
├── security.py          # JWT token handling
├── utils.py             # Utility functions
├── dependencies.py      # FastAPI dependencies
├── db.py               # Database connection
├── repositories/       # Data access layer
│   ├── auth_repository.py
│   ├── profile_repository.py
│   ├── sessions_repository.py
│   └── admin_repository.py
├── routes/             # API endpoints
│   ├── auth_routes.py
│   ├── profile_routes.py
│   ├── sessions_routes.py
│   └── admin_routes.py
└── services/           # External service integrations
    ├── email.py
    └── sms.py
```

## 🚀 Quick Start

### Prerequisites

- Python 3.12+
- MongoDB
- UV package manager (recommended) or pip

### Installation

1. **Clone and setup**:
   ```bash
   git clone https://github.com/Fonality-code/auth_api
   cd auth
   ```

2. **Install dependencies**:
   ```bash
   uv sync
   # or with pip: pip install -e .
   ```

3. **Environment Setup**:
   Create a `.env` file with the following variables:
   ```env
   # Database
   MONGODB_URL=mongodb://root:example@localhost:27017/auth_db?authSource=admin

   # JWT Configuration
   JWT_PRIVATE_KEY="-----BEGIN PRIVATE KEY-----\n...\n-----END PRIVATE KEY-----"
   JWT_PUBLIC_KEY="-----BEGIN PUBLIC KEY-----\n...\n-----END PUBLIC KEY-----"
   JWT_KID=2025-11
   JWT_ALGORITHM=RS256
   ACCESS_TOKEN_EXPIRE_MINUTES=15
   REFRESH_TOKEN_EXPIRE_DAYS=7

   # Regional Settings
   DEFAULT_COUNTRY_CODE=+237
   ```

4. **Generate RSA Keys** (if not provided):
   ```bash
   cd keys
   make generate-keys
   ```

5. **Start MongoDB**:
   ```bash
   docker-compose up -d mongodb
   ```

6. **Run the service**:
   ```bash
   make dev
   # or: uv run uvicorn app.main:app --port 5000 --reload
   ```

The service will be available at `http://localhost:5000`

## 📡 API Endpoints

### Authentication Routes

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/register-email` | Register with email |
| POST | `/register-phone` | Register with phone number |
| POST | `/login` | User login |
| POST | `/refresh` | Refresh access token |
| POST | `/logout` | Logout current session |
| POST | `/logout-all` | Logout all sessions |
| GET | `/me` | Get current user info |
| GET | `/public-key` | Get JWT public key (for gateway) |

### Profile Routes

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/profile` | Create user profile |
| GET | `/profile` | Get user profile |
| PUT | `/profile` | Update user profile |

### Session Routes

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/sessions` | List user sessions |
| DELETE | `/sessions/{session_id}` | Revoke specific session |

### Admin Routes

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/admin/users` | List all users |
| GET | `/admin/users/{user_id}` | Get specific user |
| PUT | `/admin/users/{user_id}` | Update user (admin) |

## 🔐 JWT Token Structure

### Access Token Payload
```json
{
  "sub": "user_id",
  "session_id": "session_uuid",
  "roles": ["user", "admin"],
  "jti": "token_uuid",
  "iat": 1234567890,
  "exp": 1234567890,
  "type": "access"
}
```

### Refresh Token Payload
```json
{
  "sub": "user_id",
  "session_id": "session_uuid",
  "jti": "refresh_uuid",
  "iat": 1234567890,
  "exp": 1234567890,
  "type": "refresh"
}
```

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `MONGODB_URL` | MongoDB connection string | Required |
| `JWT_PRIVATE_KEY` | RSA private key for signing | Required |
| `JWT_PUBLIC_KEY` | RSA public key for verification | Required |
| `JWT_KID` | Key ID for rotation | `2025-11` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access token expiry | `15` |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh token expiry | `7` |
| `DEFAULT_COUNTRY_CODE` | Default country code | `+237` |

## 🧪 Development

### Running Tests
```bash
# Run all tests
uv run pytest

# Run with coverage
uv run pytest --cov=app
```

### Code Quality
```bash
# Format code
uv run black app/

# Lint code
uv run flake8 app/

# Type checking
uv run mypy app/
```

### Database Management

**Create Admin User**:
```bash
uv run python create_admin.py
```

**Database Indexes**:
Indexes are automatically created on startup via the lifespan context.

## 🐳 Docker Deployment

### Build Image
```bash
make build
# or: docker build . -t auth_service
```

### Run with Docker Compose
```bash
docker-compose up -d
```

## 🔐 Security Considerations

1. **Key Management**: Store RSA keys securely, rotate regularly
2. **Environment Variables**: Never commit `.env` files
3. **CORS**: Configure CORS properly for production
4. **Rate Limiting**: Implement rate limiting for auth endpoints
5. **Input Validation**: All inputs are validated via Pydantic schemas
6. **Password Security**: Passwords are hashed with bcrypt

## 🔌 Gateway Integration

The service provides a `/public-key` endpoint for gateway services to verify JWT tokens:

**Response Format**:
```json
{
  "public_key": "-----BEGIN PUBLIC KEY-----\n...\n-----END PUBLIC KEY-----",
  "kid": "2025-11",
  "algorithm": "RS256"
}
```

Gateway services can use this to:
1. Fetch the current public key
2. Verify JWT tokens issued by the auth service
3. Handle key rotation by checking the `kid` field

## 📚 API Documentation

Once running, visit:
- **Swagger UI**: `http://localhost:5000/docs`
- **ReDoc**: `http://localhost:5000/redoc`
- **OpenAPI JSON**: `http://localhost:5000/openapi.json`

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Run quality checks
6. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For support and questions:
- Create an issue in the repository
- Check the API documentation at `/docs`
- Review the configuration section above

---

**Version**: 2.0.0
**FastAPI**: >=0.104.0
**Python**: >=3.12
