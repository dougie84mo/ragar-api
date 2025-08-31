import asyncio
import sys
import os

# Add the backend directory to Python path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from app.db.client import init_database
from app.db.models import TrainingDataset, TrainingPipeline, AdminActivity

async def check_training_data():
    """Check current training data in the database"""
    
    try:
        await init_database()
        print("🔮 Database initialized successfully")
        
        # Check datasets
        datasets = await TrainingDataset.find().to_list()
        print(f"📊 Training Datasets: {len(datasets)}")
        
        if datasets:
            for dataset in datasets:
                print(f"   - {dataset.name} ({dataset.game.value}, {dataset.data_type.value})")
        
        # Check pipelines  
        pipelines = await TrainingPipeline.find().to_list()
        print(f"⚙️ Training Pipelines: {len(pipelines)}")
        
        # Check admin activity
        activities = await AdminActivity.find().to_list()
        print(f"📝 Admin Activities: {len(activities)}")
        
        if activities:
            print("   Recent activities:")
            for activity in activities[-3:]:  # Last 3
                print(f"   - {activity.action} on {activity.target_type}: {activity.details}")
        
        return len(datasets)
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return 0

if __name__ == "__main__":
    count = asyncio.run(check_training_data())