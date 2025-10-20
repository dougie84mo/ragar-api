from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from ariadne import make_executable_schema
from ariadne.asgi import GraphQL
import uvicorn
import logging
from pathlib import Path

from .config import settings
from .graphql.schema import type_defs
from .graphql.resolvers import resolvers
from .db.client import init_database
from .services.rag_service import initialize_rag_system

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

app = FastAPI(
    title="RAGAR Gaming AI Backend",
    description="Relative Augmented Gaming Agent Resource - The ultimate AI companion for gamers",
    version="2.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.frontend_url, 
        "http://localhost:5173",
        "https://ai-gamer.pro",      # Production frontend
        "https://api.ai-gamer.pro",  # Production API (for GraphQL playground)
        "http://localhost:4000",     # Local development
        "http://localhost:5173"      # Vite frontend development port
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# GraphQL context
async def get_graphql_context(request):
    """Create GraphQL context with authenticated user"""
    from .middleware.auth import get_current_user_optional
    from fastapi.security import HTTPBearer
    from fastapi import HTTPException
    
    # Extract Authorization header
    authorization = request.headers.get("Authorization")
    user = None
    
    if authorization and authorization.startswith("Bearer "):
        try:
            token = authorization.split(" ")[1]
            # Get user from token
            from .services.auth_service import AuthService
            auth_service = AuthService()
            user = await auth_service.get_user_from_token(token)
        except Exception as e:
            # Don't fail the request, just log the error
            import logging
            logging.warning(f"Failed to authenticate user in GraphQL context: {e}")
            user = None
    
    return {
        "request": request,
        "user": user,
        "is_authenticated": user is not None
    }

# Create GraphQL schema
schema = make_executable_schema(type_defs, resolvers)
graphql_app = GraphQL(schema, debug=settings.debug, context_value=get_graphql_context)

# Mount GraphQL endpoint
app.mount("/graphql", graphql_app)

# Mount static files for serving uploads
uploads_dir = Path("uploads")
uploads_dir.mkdir(exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# Include upload router
from .routers import upload
app.include_router(upload.router, prefix="/api")

# Include webhook router
from .routes import webhooks
app.include_router(webhooks.router, prefix="/api")

# REST API endpoints for frontend compatibility
from fastapi import HTTPException, Depends, UploadFile, File, Form, Query
from typing import Optional
from fastapi.security import HTTPBearer
from .services.auth_service import AuthService
from .services.user_service import UserService
from .services.game_auth_service import GameAuthService
from .services.admin_training_service import AdminTrainingService
from .services.database_admin_service import DatabaseAdminService
from .db.models import (
    GameProviderLegacy as GameProvider,  # Legacy enum for backward compatibility
    TrainingDataType,
    ContentCategory,
    PipelineType,
    PipelineStatus,
    User,
    Platform,
    GameTag,
    Game,
)
import jwt

security = HTTPBearer()

async def get_current_user(token: str = Depends(security)):
    """Get current user from JWT token"""
    try:
        auth_service = AuthService()
        user_service = UserService()
        payload = jwt.decode(token.credentials, settings.jwt_secret, algorithms=["HS256"])
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token")
        
        user = await user_service.get_user_by_id(user_id)
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        
        return user
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

from pydantic import BaseModel
from typing import Optional

class GameAuthRequest(BaseModel):
    platform: Optional[str] = None
    redirectUrl: Optional[str] = None

@app.post("/api/auth/gaming/{game_id}/initiate")
async def initiate_game_auth(
    game_id: str, 
    request: GameAuthRequest,
    current_user = Depends(get_current_user)
):
    """REST endpoint to initiate game authentication"""
    try:
        game_service = GameAuthService()
        # Use slug-style ids for auth service
        normalized_game_id = game_id.lower()
        result = await game_service.initiate_oauth(
            str(current_user.id), 
            normalized_game_id,
            request.platform
        )
        return {
            "success": True,
            "authUrl": result["auth_url"],
            "state": result["state"],
            "sessionId": result.get("session_id"),
            "flowType": result.get("flow_type"),
            "error": None
        }
    except Exception as e:
        return {
            "success": False,
            "authUrl": None,
            "state": None,
            "error": str(e)
        }

@app.post("/api/auth/gaming/{game_id}/callback")
async def handle_game_auth_callback(game_id: str, current_user = Depends(get_current_user)):
    """REST endpoint to handle OAuth callback from gaming platforms"""
    try:
        game_service = GameAuthService()
        # This will be implemented based on the specific game's OAuth flow
        return {
            "success": True,
            "message": f"Successfully connected to {game_id}",
            "error": None
        }
    except Exception as e:
        return {
            "success": False,
            "message": None,
            "error": str(e)
        }

@app.on_event("startup")
async def startup_event():
    """Initialize all RAGAR systems on startup"""
    logging.info("🔮 RAGAR: Initializing gaming intelligence systems...")
    
    # Initialize database
    try:
        logging.info("🔮 RAGAR: Starting database initialization...")
        await init_database()
        logging.info("✅ RAGAR: Database initialization completed successfully")
    except Exception as e:
        logging.error(f"❌ RAGAR: Database initialization failed: {e}")
        logging.error(f"❌ RAGAR: Error type: {type(e).__name__}")
        import traceback
        logging.error(f"❌ RAGAR: Full traceback: {traceback.format_exc()}")
        # Don't continue - database is required for authentication
        raise e
    
    # Initialize RAG system (RAGAR's brain)
    try:
        await initialize_rag_system()
        logging.info("🧠 RAGAR: Neural gaming intelligence is online!")
    except Exception as e:
        logging.error(f"RAG system initialization failed: {e}")
        logging.info("🔮 RAGAR: Operating in fallback mode")

@app.get("/")
async def root():
    """Root endpoint with RAGAR welcome"""
    return {
        "message": "⚡ RAGAR Gaming AI Backend Online ⚡",
        "description": "Relative Augmented Gaming Agent Resource",
        "version": "2.0.0",
        "status": "Ready to assist with your gaming adventures!",
        "endpoints": {
            "health": "/health",
            "graphql": "/graphql",
            "docs": "/docs"
        }
    }

# ==================== ADMIN TRAINING DATA ENDPOINTS ====================

@app.get("/api/admin/training/datasets")
async def get_training_datasets(
    game: Optional[str] = Query(None),
    data_type: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    limit: int = Query(50),
    offset: int = Query(0),
    current_user = Depends(get_current_user)
):
    """Get training datasets for admin with filtering and pagination"""
    try:
        print(f"🔍 TRAINING API DEBUG: User {current_user.email} requesting datasets")
        print(f"🔍 TRAINING API DEBUG: User role: {current_user.role}")
        print(f"🔍 TRAINING API DEBUG: Params - game:{game}, type:{data_type}, category:{category}, status:{status}")
        
        service = AdminTrainingService()
        
        # Convert string enums if provided
        game_enum = GameProvider(game) if game else None
        data_type_enum = TrainingDataType(data_type) if data_type else None
        category_enum = ContentCategory(category) if category else None
        
        print(f"🔍 TRAINING API DEBUG: Calling service with admin_user_id: {current_user.id}")
        
        result = await service.get_training_datasets(
            admin_user_id=str(current_user.id),
            game=game_enum,
            data_type=data_type_enum,
            category=category_enum,
            status=status,
            limit=limit,
            offset=offset
        )
        
        print(f"🔍 TRAINING API DEBUG: Service returned: {result}")
        return {"success": True, **result}
    except Exception as e:
        print(f"❌ TRAINING API ERROR: {type(e).__name__}: {str(e)}")
        import traceback
        print(f"❌ TRAINING API TRACEBACK: {traceback.format_exc()}")
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/admin/training/datasets")
async def create_training_dataset(
    name: str = Form(...),
    game: str = Form(...),
    data_type: str = Form(...),
    category: str = Form(...),
    description: str = Form(...),
    version: str = Form("1.0.0"),
    tags: str = Form("[]"),  # JSON string of tags array
    metadata: str = Form("{}"),  # JSON string of metadata object
    file: UploadFile = File(...),
    current_user = Depends(get_current_user)
):
    """Upload new training dataset"""
    try:
        import json
        
        service = AdminTrainingService()
        
        # Parse JSON strings
        tags_list = json.loads(tags) if tags else []
        metadata_dict = json.loads(metadata) if metadata else {}
        
        dataset = await service.create_training_dataset(
            admin_user_id=str(current_user.id),
            name=name,
            game=GameProvider(game),
            data_type=TrainingDataType(data_type),
            category=ContentCategory(category),
            description=description,
            file=file,
            version=version,
            tags=tags_list,
            metadata=metadata_dict
        )
        
        return {"success": True, "dataset": dataset.dict()}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.put("/api/admin/training/datasets/{dataset_id}")
async def update_training_dataset(
    dataset_id: str,
    name: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    tags: Optional[str] = Form(None),  # JSON string
    metadata: Optional[str] = Form(None),  # JSON string
    status: Optional[str] = Form(None),
    current_user = Depends(get_current_user)
):
    """Update existing training dataset metadata"""
    try:
        import json
        
        service = AdminTrainingService()
        
        # Parse JSON strings if provided
        tags_list = json.loads(tags) if tags else None
        metadata_dict = json.loads(metadata) if metadata else None
        
        dataset = await service.update_training_dataset(
            admin_user_id=str(current_user.id),
            dataset_id=dataset_id,
            name=name,
            description=description,
            tags=tags_list,
            metadata=metadata_dict,
            status=status
        )
        
        return {"success": True, "dataset": dataset.dict()}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.delete("/api/admin/training/datasets/{dataset_id}")
async def delete_training_dataset(
    dataset_id: str,
    delete_file: bool = Query(True),
    current_user = Depends(get_current_user)
):
    """Delete training dataset and optionally its file"""
    try:
        service = AdminTrainingService()
        
        success = await service.delete_training_dataset(
            admin_user_id=str(current_user.id),
            dataset_id=dataset_id,
            delete_file=delete_file
        )
        
        return {"success": True, "deleted": success}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/admin/training/pipelines")
async def get_training_pipelines(
    game: Optional[str] = Query(None),
    pipeline_type: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    current_user = Depends(get_current_user)
):
    """Get training pipelines with filtering"""
    try:
        service = AdminTrainingService()
        
        # Convert string enums if provided
        game_enum = GameProvider(game) if game else None
        type_enum = PipelineType(pipeline_type) if pipeline_type else None
        status_enum = PipelineStatus(status) if status else None
        
        pipelines = await service.get_training_pipelines(
            admin_user_id=str(current_user.id),
            game=game_enum,
            pipeline_type=type_enum,
            status=status_enum
        )
        
        return {"success": True, "pipelines": pipelines}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/admin/training/pipelines")
async def create_training_pipeline(
    name: str = Form(...),
    game: str = Form(...),
    pipeline_type: str = Form(...),
    description: str = Form(...),
    configuration: str = Form("{}"),  # JSON string
    datasets: str = Form("[]"),  # JSON string of dataset IDs
    current_user = Depends(get_current_user)
):
    """Create new training pipeline"""
    try:
        import json
        
        service = AdminTrainingService()
        
        # Parse JSON strings
        config_dict = json.loads(configuration) if configuration else {}
        datasets_list = json.loads(datasets) if datasets else []
        
        pipeline = await service.create_training_pipeline(
            admin_user_id=str(current_user.id),
            name=name,
            game=GameProvider(game),
            pipeline_type=PipelineType(pipeline_type),
            description=description,
            configuration=config_dict,
            datasets=datasets_list
        )
        
        return {"success": True, "pipeline": pipeline.dict()}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# ==================== ADMIN CATALOG ENDPOINTS ====================

@app.post("/api/admin/catalog/seed/platforms")
async def seed_platforms(current_user = Depends(get_current_user)):
    try:
        if current_user.role != "ADMIN":
            raise HTTPException(status_code=403, detail="Admin access required")

        import json, os
        seed_path = os.path.join(os.path.dirname(__file__), "..", "dataref", "gaming_platforms_seed.json")
        seed_path = os.path.abspath(seed_path)
        with open(seed_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        created = 0
        for item in data:
            slug = item.get("slug")
            if not slug:
                continue
            existing = await Platform.find_one({"slug": slug})
            if existing:
                continue
            await Platform(**item).save()
            created += 1

        return {"success": True, "created": created}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/admin/catalog/seed/tags")
async def seed_game_tags(current_user = Depends(get_current_user)):
    try:
        if current_user.role != "ADMIN":
            raise HTTPException(status_code=403, detail="Admin access required")

        import json, os, re
        seed_path = os.path.join(os.path.dirname(__file__), "..", "dataref", "game_tag_seed.json")
        seed_path = os.path.abspath(seed_path)
        with open(seed_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        def slugify(name: str) -> str:
            s = re.sub(r"[^a-zA-Z0-9\-\s]", "", name).strip().lower().replace(" ", "-")
            return re.sub(r"-+", "-", s)

        created = 0
        for item in data:
            # Build slug from name; seed file lacks slug
            slug = slugify(item.get("name", ""))
            existing = await GameTag.find_one({"slug": slug})
            if existing:
                continue
            tag = GameTag(
                external_id=item.get("id"),
                name=item.get("name"),
                slug=slug,
                type=item.get("type")
            )
            await tag.save()
            created += 1

        return {"success": True, "created": created}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/catalog/platforms")
async def list_platforms(category: Optional[str] = Query(None)):
    try:
        query = {}
        if category:
            query["category"] = category
        platforms = await Platform.find(query).limit(200).to_list()
        return {"success": True, "platforms": [p.dict() | {"id": str(p.id)} for p in platforms]}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/catalog/games")
async def list_games():
    try:
        games = await Game.find({}).limit(200).to_list()
        return {"success": True, "games": [g.dict() | {"id": str(g.id)} for g in games]}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/admin/training/pipelines/{pipeline_id}/run")
async def run_training_pipeline(
    pipeline_id: str,
    parameters: str = Form("{}"),  # JSON string of parameters
    current_user = Depends(get_current_user)
):
    """Execute a training pipeline"""
    try:
        import json
        
        service = AdminTrainingService()
        
        # Parse parameters
        params_dict = json.loads(parameters) if parameters else {}
        
        result = await service.run_training_pipeline(
            admin_user_id=str(current_user.id),
            pipeline_id=pipeline_id,
            parameters=params_dict
        )
        
        return {"success": True, **result}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/admin/analytics")
async def get_admin_analytics(current_user = Depends(get_current_user)):
    """Get comprehensive admin analytics dashboard data"""
    try:
        service = AdminTrainingService()
        analytics = await service.get_admin_analytics(str(current_user.id))
        return {"success": True, "analytics": analytics}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# ==================== USER MANAGEMENT ENDPOINTS ====================

@app.get("/api/user/profile")
async def get_user_profile(current_user = Depends(get_current_user)):
    """Get current user profile and stats"""
    try:
        user_service = UserService()
        stats = await user_service.get_user_stats(str(current_user.id))
        return {"success": True, "user": stats}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/admin/users/{user_id}/role")
async def update_user_role(
    user_id: str,
    new_role: str = Form(...),
    current_user = Depends(get_current_user)
):
    """Update user role (admin only)"""
    try:
        user_service = UserService()
        updated_user = await user_service.update_user_role(
            user_id=user_id,
            new_role=new_role,
            admin_user_id=str(current_user.id)
        )
        
        if not updated_user:
            raise HTTPException(status_code=404, detail="User not found")
        
        return {
            "success": True, 
            "user": {
                "id": str(updated_user.id),
                "username": updated_user.username,
                "email": updated_user.email,
                "role": updated_user.role.value
            }
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# ==================== DATABASE ADMIN ENDPOINTS ====================

@app.post("/api/bootstrap/admin")
async def bootstrap_admin(
    email: str = Form(...),
    password: str = Form(...)
):
    """Bootstrap first admin user - ONLY works when no admins exist"""
    try:
        # Verify password first
        user = await User.find_one({"email": email})
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        auth_service = AuthService()
        if not auth_service.verify_password(password, user.password):
            raise HTTPException(status_code=401, detail="Invalid password")
        
        # Use database admin service for promotion
        db_admin = DatabaseAdminService()
        result = await db_admin.promote_user_to_admin(email)
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/admin/db/users")
async def list_all_users(
    role: Optional[str] = Query(None),
    active_only: bool = Query(True),
    limit: int = Query(50),
    current_user = Depends(get_current_user)
):
    """List users with filtering (admin only)"""
    try:
        # Verify admin access
        if current_user.role != "ADMIN":
            raise HTTPException(status_code=403, detail="Admin access required")
        
        from .db.models import UserRole
        role_enum = UserRole(role) if role else None
        
        db_admin = DatabaseAdminService()
        users = await db_admin.list_users(role=role_enum, active_only=active_only, limit=limit)
        
        return {"success": True, "users": users}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/admin/db/user/{email}")
async def find_user_by_email(
    email: str,
    current_user = Depends(get_current_user)
):
    """Find user by email (admin only)"""
    try:
        # Verify admin access
        if current_user.role != "ADMIN":
            raise HTTPException(status_code=403, detail="Admin access required")
        
        db_admin = DatabaseAdminService()
        user = await db_admin.find_user_by_email(email)
        
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        return {"success": True, "user": user}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/admin/db/user/{email}/promote")
async def promote_user_to_admin(
    email: str,
    current_user = Depends(get_current_user)
):
    """Promote user to admin (admin only)"""
    try:
        # Verify admin access
        if current_user.role != "ADMIN":
            raise HTTPException(status_code=403, detail="Admin access required")
        
        db_admin = DatabaseAdminService()
        result = await db_admin.promote_user_to_admin(email, str(current_user.id))
        
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/admin/db/user/{email}/demote")
async def demote_admin_to_user(
    email: str,
    current_user = Depends(get_current_user)
):
    """Demote admin to user (admin only)"""
    try:
        # Verify admin access
        if current_user.role != "ADMIN":
            raise HTTPException(status_code=403, detail="Admin access required")
        
        db_admin = DatabaseAdminService()
        result = await db_admin.demote_admin_to_user(email, str(current_user.id))
        
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/admin/db/user/{email}/deactivate")
async def deactivate_user(
    email: str,
    current_user = Depends(get_current_user)
):
    """Deactivate user account (admin only)"""
    try:
        # Verify admin access
        if current_user.role != "ADMIN":
            raise HTTPException(status_code=403, detail="Admin access required")
        
        db_admin = DatabaseAdminService()
        result = await db_admin.deactivate_user(email, str(current_user.id))
        
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/admin/db/user/{email}/activate")
async def activate_user(
    email: str,
    current_user = Depends(get_current_user)
):
    """Activate user account (admin only)"""
    try:
        # Verify admin access
        if current_user.role != "ADMIN":
            raise HTTPException(status_code=403, detail="Admin access required")
        
        db_admin = DatabaseAdminService()
        result = await db_admin.activate_user(email, str(current_user.id))
        
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/admin/db/stats")
async def get_system_stats(current_user = Depends(get_current_user)):
    """Get comprehensive system statistics (admin only)"""
    try:
        # Verify admin access
        if current_user.role != "ADMIN":
            raise HTTPException(status_code=403, detail="Admin access required")
        
        db_admin = DatabaseAdminService()
        stats = await db_admin.get_system_stats()
        
        return {"success": True, "stats": stats}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/admin/db/cleanup")
async def cleanup_inactive_tokens(
    days_old: int = Query(30),
    current_user = Depends(get_current_user)
):
    """Clean up inactive tokens and sessions (admin only)"""
    try:
        # Verify admin access
        if current_user.role != "ADMIN":
            raise HTTPException(status_code=403, detail="Admin access required")
        
        db_admin = DatabaseAdminService()
        result = await db_admin.cleanup_inactive_tokens(days_old)
        
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "backend": "python-fastapi",
        "version": "2.0.0",
        "ragar": "⚡ Neural gaming intelligence active ⚡"
    }

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app", 
        host=settings.host, 
        port=settings.port, 
        reload=settings.debug
    ) 