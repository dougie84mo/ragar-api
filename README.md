# RAGAR Gaming AI Backend - Python Edition 🐍🎮

Modern FastAPI backend for the RAGAR gaming AI assistant with neural-network powered gaming intelligence and comprehensive gaming account integration.

## 🎯 Project Objectives

RAGAR (Relative Augmented Gaming Agent Resource) is designed to be the ultimate AI-powered gaming companion that:

- **🧠 Intelligent Game Analysis**: Uses RAG (Retrieval Augmented Generation) with OpenAI GPT-4 and Pinecone vector database for contextual gaming assistance
- **🎮 Multi-Game Integration**: Seamlessly connects with major gaming APIs (Bungie/Destiny 2, Blizzard/Diablo, Steam, Path of Exile)
- **🔐 Secure Authentication**: JWT-based user management with gaming account linking
- **⚡ Real-time Insights**: FastAPI + GraphQL for high-performance, real-time gaming data and recommendations
- **🤖 Neural Learning**: Machine learning capabilities for personalized gaming strategies and cross-game insights

## 🏗️ Architecture

- **FastAPI**: Modern, async web framework for high-performance APIs
- **Ariadne**: Schema-first GraphQL implementation for flexible data queries
- **MongoDB + Beanie**: Document database with modern ODM for gaming data storage
- **Poetry**: Robust dependency management and virtual environment handling
- **Pydantic**: Type-safe configuration and data validation
- **OpenAI + Pinecone**: AI/ML stack for intelligent gaming assistance
- **Redis**: Caching and session management

## 📋 Repository Information

- **Directory**: `/backend`
- **GitHub Repository**: `git@github.com:dougie84mo/ragar-gamer-ai-backend.git`
- **Production Domain**: `api.ai-gamer.pro`
- **Technology Stack**: FastAPI + Python 3.12+ + MongoDB + GraphQL + AI/ML

## 📁 Project Structure

```
backend/
├── app/
│   ├── main.py                    # FastAPI application entry point
│   ├── config.py                  # Environment-based configuration
│   ├── graphql/
│   │   ├── schema.py             # GraphQL type definitions
│   │   └── resolvers.py          # GraphQL resolvers and mutations
│   ├── db/
│   │   ├── client.py             # MongoDB connection and initialization
│   │   └── models.py             # Beanie document models for gaming data
│   ├── services/                  # Business logic services
│   │   ├── auth_service.py       # Authentication and user management
│   │   ├── game_auth_service.py  # Gaming platform authentication
│   │   ├── rag_service.py        # RAG/AI intelligence service
│   │   ├── neural_index_service.py # Vector database operations
│   │   └── chat_service.py       # AI chat and conversation handling
│   ├── middleware/                # Custom middleware components
│   │   └── auth.py               # JWT authentication middleware
│   └── utils/                     # Utility functions and helpers
├── pyproject.toml                 # Poetry configuration and dependencies
├── start_server.py               # Standalone server (no Poetry required)
├── deploy.sh                     # SSH deployment script
├── requirements-core.txt         # Core dependencies for standalone deployment
├── requirements-optional.txt     # Optional ML dependencies
├── Dockerfile                    # Container definition
├── README.md                     # This file
└── SETUP.md                      # Repository setup guide
```

## 🚀 Development Setup

### ⚠️ Important: Use Bash Terminal

**Critical Note**: Poetry and most development commands must be run in **Bash terminal**, not PowerShell on Windows. Use Git Bash, WSL, or similar Unix-compatible shell.

### Option 1: Poetry Development (Recommended)

1. **Install Poetry** (in Bash terminal):
   ```bash
   curl -sSL https://install.python-poetry.org | python3 -
   ```

2. **Install Dependencies**:
   ```bash
   cd backend
   poetry install
   ```

3. **Environment Variables**:
   Copy `.env` file and configure required variables (see Environment Variables section below).

4. **Run Development Server**:
   
   > **🚨 CRITICAL**: Always use **PORT 4000** for local development!
   
   ```bash
   # Using Poetry (preferred for development with hot reload on port 4000)
   poetry run uvicorn app.main:app --reload --host 0.0.0.0 --port 4000
   
   # Alternative: Direct Python execution (no hot reload)
   poetry run python -m app.main
   ```

   ---
   **⚠️ IMPORTANT PORT CONFIGURATION ⚠️**
   - **Local Development**: Always use **PORT 4000** 
   - **Frontend expects**: `http://localhost:4000`
   - **DO NOT use port 8000** for local development
   ---

### Option 2: Standalone Python (No Poetry Required)

Perfect for deployment or when Poetry isn't available:

```bash
# Install core dependencies only
python start_server.py --install-core

# Install all dependencies (including optional ML packages)
python start_server.py --install-all

# Start server
python start_server.py
```

### Option 3: Using Requirements Files

```bash
# Core dependencies only (Windows-safe)
pip install -r requirements-core.txt

# Optional ML dependencies (may fail on some Windows systems)
pip install -r requirements-optional.txt

# Start server
python start_server.py
python start_server.py
```

## 🌐 API Endpoints

### Development (Local)
- **GraphQL Playground**: `http://localhost:4000/graphql`
- **Health Check**: `http://localhost:4000/health`
- **API Documentation**: `http://localhost:4000/docs`
- **Root Info**: `http://localhost:4000/`

### Production
- **GraphQL Playground**: `https://api.ai-gamer.pro/graphql`
- **Health Check**: `https://api.ai-gamer.pro/health`
- **API Documentation**: `https://api.ai-gamer.pro/docs`
- **Root Info**: `https://api.ai-gamer.pro/`

## 🔧 Environment Variables

Create a `.env` file in the backend directory with these variables:

### Development Environment
```env
# Server Configuration
DEBUG=True
HOST=0.0.0.0
PORT=4000
FRONTEND_URL=http://localhost:5173

# Database
MONGODB_URI=your-mongodb-connection-string
DATABASE_NAME=gamer_ai_dev

# Authentication
JWT_SECRET=your-jwt-secret-key
JWT_EXPIRES_IN=7d
JWT_ALGORITHM=HS256

# AI/ML Services
OPENAI_API_KEY=your-openai-api-key
PINECONE_API_KEY=your-pinecone-api-key
PINECONE_ENVIRONMENT=gcp-starter
PINECONE_INDEX_NAME=gamer-ai-knowledge

# Gaming APIs
BUNGIE_API_KEY=your-bungie-api-key
BUNGIE_CLIENT_ID=your-bungie-client-id
BUNGIE_CLIENT_SECRET=your-bungie-client-secret

BLIZZARD_CLIENT_ID=your-blizzard-client-id
BLIZZARD_CLIENT_SECRET=your-blizzard-client-secret

STEAM_API_KEY=your-steam-api-key

EPIC_CLIENT_ID=your-epic-client-id
EPIC_CLIENT_SECRET=your-epic-client-secret

# Optional: Neural Network Configuration
NEURAL_NET_MODEL=gpt-4-turbo-preview
NEURAL_NET_MAX_TOKENS=1500
NEURAL_NET_TEMPERATURE=0.7
NEURAL_SIMILARITY_THRESHOLD=0.7
NEURAL_CROSS_GAME_INSIGHTS=True
NEURAL_TRAINING_ENABLED=True
```

### Production Environment
```env
# Production Frontend URL
FRONTEND_URL=https://ai-gamer.pro

# Production settings
DEBUG=False
HOST=0.0.0.0
PORT=8000

# Database
MONGODB_URI=your-production-mongodb-connection
DATABASE_NAME=gamer_ai_prod

# Use production-grade secrets and API keys
# (Same structure as development but with production values)
```

## 🚀 Deployment

### SSH Deployment to Production

Deploy to `api.ai-gamer.pro` using SSH:

```bash
# Deploy backend only
cd backend
./deploy.sh

# Or deploy everything from project root
./deploy-all.sh backend

# Deploy entire stack (backend + frontend)
./deploy-all.sh
```

### Docker Deployment

```bash
# Build Docker image
docker build -t srv-api .

# Run container (or use docker-compose)
docker run -p 4000:8000 --env-file .env srv-api

# Using Docker Compose (recommended)
docker compose up -d --build


# FUll Docker Rebuild
mkdir -p /srv/api/uploads/avatars
chmod -R 755 /srv/api/uploads
docker compose down
docker compose build --no-cache
docker compose up -d



```

### Service Management (Production)

```bash
# Using Docker Compose
docker compose logs -f api
docker compose restart api

# Or check with Docker directly
docker logs srv-api
docker restart srv-api
```

## 🧪 Testing and Validation

### Health Check
```bash
# Local development
curl http://localhost:4000/health

# Production
curl https://api.ai-gamer.pro/health
```

### GraphQL Query Test
```bash
# Test GraphQL endpoint
curl -X POST http://localhost:4000/graphql \
  -H "Content-Type: application/json" \
  -d '{"query":"query { __typename }"}'
```

## 🛠️ Development Tools

### Code Quality (using Poetry)
```bash
# Code formatting
poetry run black app/
poetry run isort app/

# Type checking
poetry run mypy app/

# Linting
poetry run flake8 app/

# Run tests
poetry run pytest
```

### Dependencies Management
```bash
# Add new dependency
poetry add package-name

# Add development dependency
poetry add --group dev package-name

# Update dependencies
poetry update

# Show dependency tree
poetry show --tree
```

## 🎮 Features Status

### ✅ Core Infrastructure
- FastAPI application with CORS middleware
- MongoDB connection with Beanie ODM
- GraphQL API with Ariadne schema-first approach
- JWT authentication system
- Type-safe configuration with Pydantic
- Modern Python async/await patterns
- Standalone deployment without Poetry
- SSH-based production deployment

### ✅ AI/ML Integration
- OpenAI GPT-4 integration for neural gaming intelligence
- Pinecone vector database for RAG (Retrieval Augmented Generation)
- Neural index service for semantic gaming knowledge
- Cross-game insights and learning capabilities

### ✅ Gaming Platform Integration
- Bungie API integration (Destiny 2)
- Blizzard API integration (Diablo, WoW)
- Steam API integration
- Extensible architecture for additional gaming platforms

### 🔄 In Progress
- Advanced RAG system optimization
- Real-time gaming data streaming
- Enhanced neural learning algorithms
- Comprehensive testing suite

### 📋 Planned
- WebSocket support for real-time updates
- Advanced caching strategies
- Performance monitoring and analytics
- Extended gaming platform support (Epic Games, etc.)

## 🔍 Troubleshooting

### Common Issues

1. **Poetry not found**: Ensure you're using Bash terminal, not PowerShell
2. **Port already in use**: Kill existing process with `pkill -f start_server.py`
3. **Dependencies fail**: Use core dependencies only: `python start_server.py --install-core`
4. **Import errors**: Ensure virtual environment is activated or use standalone script

### Debug Mode

Run with detailed logging:
```bash
DEBUG=True python start_server.py
```

## 📞 Support

- **Documentation**: Review this README and `DEPLOYMENT.md`
- **Logs**: Check application logs for detailed error information
- **Health Check**: Always verify `/health` endpoint is responding
- **Environment**: Ensure all required environment variables are set

---

*RAGAR Gaming AI Backend - Powering the next generation of intelligent gaming assistance* 🧠🎮 