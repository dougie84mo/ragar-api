#!/usr/bin/env python3
"""
RAGAR Gaming AI Backend Server Startup Script
Standalone script that doesn't require Poetry
"""

import sys
import os
import subprocess
import logging
from pathlib import Path

# Add the app directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'app'))

def install_core_dependencies():
    """Install only core required dependencies"""
    core_requirements = [
        "fastapi==0.104.1",
        "uvicorn[standard]==0.24.0",
        "motor==3.3.2",
        "beanie==1.23.6",
        "pydantic[email]==2.5.0",
        "pydantic-settings==2.1.0",
        "ariadne==0.21.0",
        "python-jose[cryptography]==3.3.0",
        "passlib[bcrypt]==1.7.4",
        "python-multipart==0.0.6",
        "httpx==0.25.2",
        "aiofiles==23.2.1",
        "python-dotenv==1.0.0",
        "openai==1.3.0",
        "redis==5.0.1"
    ]
    
    print("🔄 Installing core dependencies...")
    for requirement in core_requirements:
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", requirement])
        except subprocess.CalledProcessError as e:
            print(f"⚠️  Warning: Failed to install {requirement}: {e}")
    
    print("✅ Core dependencies installation completed")

def install_optional_dependencies():
    """Install optional dependencies (may fail on some systems)"""
    optional_requirements = [
        "numpy>=1.24.0",
        "pandas>=2.1.0",
        "scikit-learn>=1.3.0",
        "pinecone-client==2.2.4"
    ]
    
    print("🔄 Installing optional dependencies...")
    for requirement in optional_requirements:
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", requirement])
            print(f"✅ Installed {requirement}")
        except subprocess.CalledProcessError as e:
            print(f"⚠️  Optional dependency {requirement} failed to install: {e}")
            print("   (This is non-critical and server will still work)")
    
    print("✅ Optional dependencies installation completed")

def start_server():
    """Start the RAGAR server"""
    try:
        # Import after ensuring dependencies are available
        import uvicorn
        from app.main import app
        from app.config import settings
        
        print("🚀 Starting RAGAR Gaming AI Backend...")
        print(f"🌐 Server will be available at: http://{settings.host}:{settings.port}")
        print(f"📋 API Documentation: http://{settings.host}:{settings.port}/docs")
        print(f"🔗 GraphQL Playground: http://{settings.host}:{settings.port}/graphql")
        
        uvicorn.run(
            "app.main:app",
            host=settings.host,
            port=settings.port,
            reload=settings.debug,
            log_level=settings.log_level.lower()
        )
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("🔄 Attempting to install missing dependencies...")
        install_core_dependencies()
        print("🔄 Please run the script again after dependency installation")
        return 1
    except Exception as e:
        print(f"❌ Error starting server: {e}")
        return 1

def main():
    """Main entry point"""
    print("⚡ RAGAR Gaming AI Backend - Python Edition ⚡")
    print("=" * 50)
    
    # Check if .env file exists
    env_file = Path(".env")
    if not env_file.exists():
        print("⚠️  Warning: .env file not found!")
        print("📝 Please create a .env file with required environment variables")
        print("📖 Check SETUP.md for required environment variables")
    
    # Handle command line arguments
    if len(sys.argv) > 1:
        if sys.argv[1] == "--install-core":
            install_core_dependencies()
            return 0
        elif sys.argv[1] == "--install-optional":
            install_optional_dependencies()
            return 0
        elif sys.argv[1] == "--install-all":
            install_core_dependencies()
            install_optional_dependencies()
            return 0
        elif sys.argv[1] == "--help":
            print("Usage: python start_server.py [options]")
            print("Options:")
            print("  --install-core      Install only core required dependencies")
            print("  --install-optional  Install optional dependencies")
            print("  --install-all       Install all dependencies")
            print("  --help              Show this help message")
            return 0
    
    # Start the server
    return start_server()

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code) 