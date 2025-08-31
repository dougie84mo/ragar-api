"""
Admin Training Data Management Service

Handles all admin operations for training data management including:
- Dataset creation, upload, and management
- Pipeline configuration and execution
- Analytics and reporting
- File storage management
- Admin activity logging
"""

from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from pathlib import Path
import os
import hashlib
import json
import asyncio
import aiofiles
from fastapi import UploadFile

from ..db.models import (
    TrainingDataset, 
    TrainingPipeline, 
    AdminActivity, 
    User,
    GameProvider,
    TrainingDataType,
    ContentCategory,
    PipelineType,
    PipelineStatus,
    UserRole,
    Platform,
    GameTag,
    Game,
)
from ..config import settings

class AdminTrainingService:
    """Service for managing training data through admin interface"""
    
    def __init__(self):
        self.storage_base = "training_data"
        self.max_file_size = 100 * 1024 * 1024  # 100MB limit
        
    async def verify_admin_access(self, user_id: str) -> User:
        """Verify user has admin access and return user object"""
        user = await User.get(user_id)
        if not user or user.role != UserRole.ADMIN:
            raise ValueError("Admin access required")
        return user
    
    # ==================== DATASET MANAGEMENT ====================
    
    async def get_training_datasets(
        self, 
        admin_user_id: str,
        game: Optional[GameProvider] = None,
        data_type: Optional[TrainingDataType] = None,
        category: Optional[ContentCategory] = None,
        status: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> Dict[str, Any]:
        """Get training datasets with filtering and pagination"""
        
        # Verify admin access
        await self.verify_admin_access(admin_user_id)
        
        # Build query filters
        query = {}
        if game:
            query["game"] = game
        if data_type:
            query["data_type"] = data_type
        if category:
            query["category"] = category
        if status:
            query["status"] = status
            
        # Get datasets with pagination
        datasets = await TrainingDataset.find(query)\
            .sort("-created_at")\
            .skip(offset)\
            .limit(limit)\
            .to_list()
        
        # Get total count for pagination
        total_count = await TrainingDataset.find(query).count()
        
        # Convert to dict format
        dataset_list = []
        for dataset in datasets:
            dataset_dict = dataset.dict()
            dataset_dict["id"] = str(dataset.id)
            dataset_list.append(dataset_dict)
        
        return {
            "datasets": dataset_list,
            "total_count": total_count,
            "has_more": (offset + limit) < total_count
        }
    
    async def create_training_dataset(
        self,
        admin_user_id: str,
        name: str,
        game: GameProvider,
        data_type: TrainingDataType,
        category: ContentCategory,
        description: str,
        file: UploadFile,
        version: str = "1.0.0",
        tags: List[str] = None,
        metadata: Dict[str, Any] = None
    ) -> TrainingDataset:
        """Create new training dataset with file upload"""
        
        # Verify admin access
        admin_user = await self.verify_admin_access(admin_user_id)
        
        # Validate file
        if file.size > self.max_file_size:
            raise ValueError(f"File size exceeds {self.max_file_size / 1024 / 1024}MB limit")
        
        # Read file data
        file_data = await file.read()
        
        # Generate checksum
        checksum = hashlib.sha256(file_data).hexdigest()
        
        # Check for duplicates by checksum
        existing = await TrainingDataset.find_one({"checksum": checksum})
        if existing:
            raise ValueError(f"File already exists as dataset: {existing.name}")
        
        # Generate file path
        file_extension = file.filename.split('.')[-1] if '.' in file.filename else 'dat'
        safe_name = self._sanitize_filename(name)
        file_path = self._generate_file_path(game, data_type, category, safe_name, version, file_extension)
        
        # Create directory if it doesn't exist
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        
        # Save file
        async with aiofiles.open(file_path, 'wb') as f:
            await f.write(file_data)
        
        # Create database record
        dataset = TrainingDataset(
            name=name,
            game=game,
            data_type=data_type,
            category=category,
            description=description,
            version=version,
            file_path=file_path,
            size_bytes=len(file_data),
            checksum=checksum,
            metadata=metadata or {},
            tags=tags or [],
            created_by=admin_user_id
        )
        
        await dataset.save()
        
        # Log admin activity
        await self._log_admin_activity(
            admin_user_id,
            "create",
            "dataset",
            str(dataset.id),
            name,
            {
                "name": name,
                "game": game.value,
                "type": data_type.value,
                "size_bytes": len(file_data),
                "filename": file.filename
            }
        )
        
        return dataset
    
    async def update_training_dataset(
        self,
        admin_user_id: str,
        dataset_id: str,
        name: Optional[str] = None,
        description: Optional[str] = None,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        status: Optional[str] = None
    ) -> TrainingDataset:
        """Update existing training dataset metadata"""
        
        await self.verify_admin_access(admin_user_id)
        
        dataset = await TrainingDataset.get(dataset_id)
        if not dataset:
            raise ValueError("Dataset not found")
        
        # Update fields
        if name is not None:
            dataset.name = name
        if description is not None:
            dataset.description = description
        if tags is not None:
            dataset.tags = tags
        if metadata is not None:
            dataset.metadata.update(metadata)
        if status is not None:
            dataset.status = status
        
        dataset.updated_at = datetime.now()
        await dataset.save()
        
        # Log activity
        await self._log_admin_activity(
            admin_user_id,
            "update",
            "dataset",
            dataset_id,
            dataset.name,
            {"updated_fields": [k for k, v in locals().items() if v is not None and k not in ['admin_user_id', 'dataset_id', 'dataset']]}
        )
        
        return dataset
    
    async def delete_training_dataset(
        self,
        admin_user_id: str,
        dataset_id: str,
        delete_file: bool = True
    ) -> bool:
        """Delete training dataset and optionally its file"""
        
        await self.verify_admin_access(admin_user_id)
        
        dataset = await TrainingDataset.get(dataset_id)
        if not dataset:
            raise ValueError("Dataset not found")
        
        # Delete file if requested and exists
        if delete_file and dataset.file_path and os.path.exists(dataset.file_path):
            try:
                os.remove(dataset.file_path)
            except Exception as e:
                # Log but don't fail - we still want to delete DB record
                print(f"Warning: Could not delete file {dataset.file_path}: {e}")
        
        # Log activity before deletion
        await self._log_admin_activity(
            admin_user_id,
            "delete",
            "dataset",
            dataset_id,
            dataset.name,
            {"file_deleted": delete_file, "file_path": dataset.file_path}
        )
        
        # Delete from database
        await dataset.delete()
        
        return True
    
    # ==================== PIPELINE MANAGEMENT ====================
    
    async def get_training_pipelines(
        self,
        admin_user_id: str,
        game: Optional[GameProvider] = None,
        pipeline_type: Optional[PipelineType] = None,
        status: Optional[PipelineStatus] = None
    ) -> List[Dict[str, Any]]:
        """Get training pipelines with filtering"""
        
        await self.verify_admin_access(admin_user_id)
        
        query = {}
        if game:
            query["game"] = game
        if pipeline_type:
            query["pipeline_type"] = pipeline_type
        if status:
            query["status"] = status
        
        pipelines = await TrainingPipeline.find(query).sort("-created_at").to_list()
        
        pipeline_list = []
        for pipeline in pipelines:
            pipeline_dict = pipeline.dict()
            pipeline_dict["id"] = str(pipeline.id)
            pipeline_list.append(pipeline_dict)
        
        return pipeline_list
    
    async def create_training_pipeline(
        self,
        admin_user_id: str,
        name: str,
        game: GameProvider,
        pipeline_type: PipelineType,
        description: str,
        configuration: Dict[str, Any],
        datasets: List[str] = None
    ) -> TrainingPipeline:
        """Create new training pipeline"""
        
        await self.verify_admin_access(admin_user_id)
        
        # Validate dataset IDs if provided
        if datasets:
            for dataset_id in datasets:
                dataset = await TrainingDataset.get(dataset_id)
                if not dataset:
                    raise ValueError(f"Dataset not found: {dataset_id}")
        
        pipeline = TrainingPipeline(
            name=name,
            game=game,
            pipeline_type=pipeline_type,
            description=description,
            configuration=configuration,
            datasets=datasets or [],
            created_by=admin_user_id
        )
        
        await pipeline.save()
        
        await self._log_admin_activity(
            admin_user_id,
            "create",
            "pipeline",
            str(pipeline.id),
            name,
            {"game": game.value, "type": pipeline_type.value}
        )
        
        return pipeline
    
    async def run_training_pipeline(
        self,
        admin_user_id: str,
        pipeline_id: str,
        parameters: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Execute a training pipeline"""
        
        await self.verify_admin_access(admin_user_id)
        
        pipeline = await TrainingPipeline.get(pipeline_id)
        if not pipeline:
            raise ValueError("Pipeline not found")
        
        if pipeline.status == PipelineStatus.RUNNING:
            raise ValueError("Pipeline is already running")
        
        # Update pipeline status
        pipeline.status = PipelineStatus.RUNNING
        pipeline.last_run = datetime.now()
        pipeline.run_count += 1
        await pipeline.save()
        
        # Log activity
        await self._log_admin_activity(
            admin_user_id,
            "run_pipeline",
            "pipeline",
            pipeline_id,
            pipeline.name,
            {"parameters": parameters or {}}
        )
        
        # TODO: Implement actual pipeline execution
        # This would integrate with your ML pipeline system
        # For now, simulate completion
        try:
            result = await self._execute_pipeline(pipeline, parameters)
            
            # Update pipeline with results
            pipeline.status = PipelineStatus.COMPLETED
            pipeline.results = result
            pipeline.success_count += 1
            
        except Exception as e:
            pipeline.status = PipelineStatus.FAILED
            pipeline.error_log.append(f"{datetime.now()}: {str(e)}")
        
        await pipeline.save()
        
        return {
            "pipeline_id": pipeline_id,
            "status": pipeline.status.value,
            "started_at": pipeline.last_run,
            "results": pipeline.results
        }
    
    # ==================== ANALYTICS & REPORTING ====================
    
    async def get_admin_analytics(self, admin_user_id: str) -> Dict[str, Any]:
        """Get comprehensive training data analytics for admin dashboard"""
        
        await self.verify_admin_access(admin_user_id)
        
        # Dataset analytics
        total_datasets = await TrainingDataset.find().count()
        
        # Count by game
        datasets_by_game = {}
        for game in GameProvider:
            count = await TrainingDataset.find({"game": game}).count()
            if count > 0:
                datasets_by_game[game.value] = count
        
        # Count by data type
        datasets_by_type = {}
        for data_type in TrainingDataType:
            count = await TrainingDataset.find({"data_type": data_type}).count()
            if count > 0:
                datasets_by_type[data_type.value] = count
        
        # Count by category
        datasets_by_category = {}
        for category in ContentCategory:
            count = await TrainingDataset.find({"category": category}).count()
            if count > 0:
                datasets_by_category[category.value] = count
        
        # Pipeline analytics
        total_pipelines = await TrainingPipeline.find().count()
        pipelines_by_status = {}
        for status in PipelineStatus:
            count = await TrainingPipeline.find({"status": status}).count()
            if count > 0:
                pipelines_by_status[status.value] = count
        
        # Recent activity
        recent_activity = await AdminActivity.find({})\
            .sort("-timestamp")\
            .limit(20)\
            .to_list()
        
        activity_list = []
        for activity in recent_activity:
            activity_dict = activity.dict()
            activity_dict["id"] = str(activity.id)
            activity_list.append(activity_dict)
        
        # Storage usage
        storage_stats = await self._calculate_storage_usage()
        
        return {
            "datasets": {
                "total": total_datasets,
                "by_game": datasets_by_game,
                "by_type": datasets_by_type,
                "by_category": datasets_by_category
            },
            "pipelines": {
                "total": total_pipelines,
                "by_status": pipelines_by_status
            },
            "catalog": {
                "games": await Game.find().count(),
                "platforms": await Platform.find().count(),
                "tags": await GameTag.find().count(),
            },
            "storage": storage_stats,
            "recent_activity": activity_list
        }
    
    # ==================== HELPER METHODS ====================
    
    def _sanitize_filename(self, filename: str) -> str:
        """Sanitize filename for safe storage"""
        import re
        # Remove special characters, keep alphanumeric, hyphens, underscores
        safe = re.sub(r'[^a-zA-Z0-9\-_]', '_', filename)
        return safe[:50]  # Limit length
    
    def _generate_file_path(
        self, 
        game: GameProvider, 
        data_type: TrainingDataType, 
        category: ContentCategory,
        name: str, 
        version: str, 
        extension: str
    ) -> str:
        """Generate organized file path for training data"""
        
        # Map data types to folder structure
        type_folder_map = {
            TrainingDataType.DATASET: "datasets",
            TrainingDataType.VISUAL: "visuals",
            TrainingDataType.CODE: "code-examples",
            TrainingDataType.MODEL: "models",
            TrainingDataType.EMBEDDING: "models/embeddings",
            TrainingDataType.EVALUATION: "evaluation",
            TrainingDataType.DOCUMENTATION: "resources"
        }
        
        type_folder = type_folder_map.get(data_type, "misc")
        
        # Build path
        if data_type == TrainingDataType.DATASET:
            # Datasets are versioned
            path = f"{self.storage_base}/{game.value}/{type_folder}/v{version}/{name}.{extension}"
        elif data_type == TrainingDataType.VISUAL:
            # Visuals are categorized
            path = f"{self.storage_base}/{game.value}/{type_folder}/{category.value}/{name}.{extension}"
        else:
            # Other types use simple structure
            path = f"{self.storage_base}/{game.value}/{type_folder}/{name}.{extension}"
        
        return path
    
    async def _log_admin_activity(
        self,
        user_id: str,
        action: str,
        resource_type: str,
        resource_id: str = None,
        resource_name: str = None,
        details: Dict[str, Any] = None
    ):
        """Log admin activity for audit trail"""
        
        activity = AdminActivity(
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            resource_name=resource_name,
            details=details or {}
        )
        await activity.save()
    
    async def _calculate_storage_usage(self) -> Dict[str, Any]:
        """Calculate storage usage statistics"""
        
        total_size = 0
        total_files = 0
        by_game = {}
        
        # Get all datasets
        datasets = await TrainingDataset.find({}).to_list()
        
        for dataset in datasets:
            if dataset.size_bytes:
                total_size += dataset.size_bytes
                total_files += 1
                
                game = dataset.game.value
                if game not in by_game:
                    by_game[game] = {"size_bytes": 0, "file_count": 0}
                
                by_game[game]["size_bytes"] += dataset.size_bytes
                by_game[game]["file_count"] += 1
        
        return {
            "total_size_bytes": total_size,
            "total_size_mb": round(total_size / 1024 / 1024, 2),
            "total_files": total_files,
            "by_game": by_game
        }
    
    async def _execute_pipeline(
        self, 
        pipeline: TrainingPipeline, 
        parameters: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Execute a training pipeline (placeholder implementation)"""
        
        # TODO: Implement actual pipeline execution based on pipeline.pipeline_type
        # This would integrate with your ML framework (e.g., MLflow, Kubeflow, etc.)
        
        # For now, return a mock result
        import time
        await asyncio.sleep(1)  # Simulate processing
        
        return {
            "status": "completed",
            "processed_datasets": len(pipeline.datasets),
            "execution_time_seconds": 1,
            "artifacts_generated": ["model.pkl", "embeddings.npy"],
            "metrics": {
                "accuracy": 0.95,
                "loss": 0.05
            }
        }