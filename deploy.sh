#!/bin/bash

# RAGAR Backend Deployment Script
# Deploys to api.ai-gamer.pro server

set -e  # Exit on any error

# Configuration
SERVER_HOST="api.ai-gamer.pro"
SERVER_USER="root"  # Change if different
SSH_KEY="~/.ssh/id_fnm"
REMOTE_DIR="/var/www/ragar-backend"
SERVICE_NAME="ragar-backend"

echo "🚀 RAGAR Backend Deployment Starting..."
echo "📡 Target: $SERVER_HOST"
echo "📂 Remote Directory: $REMOTE_DIR"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to run commands on remote server
run_remote() {
    ssh -i "$SSH_KEY" "$SERVER_USER@$SERVER_HOST" "$1"
}

# Function to copy files to remote server
copy_to_remote() {
    scp -i "$SSH_KEY" -r "$1" "$SERVER_USER@$SERVER_HOST:$2"
}

echo -e "${YELLOW}🔍 Checking server connection...${NC}"
if ! ssh -i "$SSH_KEY" -o ConnectTimeout=10 "$SERVER_USER@$SERVER_HOST" "echo 'Connection successful'"; then
    echo -e "${RED}❌ Cannot connect to server. Check SSH key and server status.${NC}"
    exit 1
fi

echo -e "${GREEN}✅ Server connection established${NC}"

echo -e "${YELLOW}📦 Preparing deployment package...${NC}"

# Create deployment directory if it doesn't exist
run_remote "mkdir -p $REMOTE_DIR"

# Stop existing service (if running)
echo -e "${YELLOW}🛑 Stopping existing service...${NC}"
run_remote "pkill -f 'python.*start_server.py' || true"
run_remote "systemctl stop $SERVICE_NAME || true"

# Backup current deployment (if exists)
echo -e "${YELLOW}💾 Creating backup...${NC}"
run_remote "if [ -d $REMOTE_DIR/app ]; then cp -r $REMOTE_DIR $REMOTE_DIR.backup.$(date +%Y%m%d_%H%M%S); fi"

# Copy application files
echo -e "${YELLOW}📁 Uploading application files...${NC}"
copy_to_remote "app/" "$REMOTE_DIR/"
copy_to_remote "start_server.py" "$REMOTE_DIR/"
copy_to_remote "pyproject.toml" "$REMOTE_DIR/"

# Copy environment file if it exists
if [ -f ".env" ]; then
    echo -e "${YELLOW}⚙️  Uploading environment configuration...${NC}"
    copy_to_remote ".env" "$REMOTE_DIR/"
else
    echo -e "${YELLOW}⚠️  No .env file found. Make sure environment variables are configured on server.${NC}"
fi

# Install Python dependencies
echo -e "${YELLOW}📦 Installing Python dependencies...${NC}"
run_remote "cd $REMOTE_DIR && python3 -m pip install --upgrade pip"
run_remote "cd $REMOTE_DIR && python3 start_server.py --install-only || true"

# Create systemd service file
echo -e "${YELLOW}⚙️  Setting up systemd service...${NC}"
run_remote "cat > /etc/systemd/system/$SERVICE_NAME.service << 'EOF'
[Unit]
Description=RAGAR Gaming AI Backend
After=network.target

[Service]
Type=simple
User=www-data
Group=www-data
WorkingDirectory=$REMOTE_DIR
Environment=PATH=/usr/bin:/usr/local/bin
ExecStart=/usr/bin/python3 $REMOTE_DIR/start_server.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF"

# Set proper permissions
echo -e "${YELLOW}🔐 Setting file permissions...${NC}"
run_remote "chown -R www-data:www-data $REMOTE_DIR"
run_remote "chmod +x $REMOTE_DIR/start_server.py"

# Reload systemd and start service
echo -e "${YELLOW}🔄 Starting service...${NC}"
run_remote "systemctl daemon-reload"
run_remote "systemctl enable $SERVICE_NAME"
run_remote "systemctl start $SERVICE_NAME"

# Check service status
echo -e "${YELLOW}📊 Checking service status...${NC}"
sleep 3

if run_remote "systemctl is-active --quiet $SERVICE_NAME"; then
    echo -e "${GREEN}✅ RAGAR Backend deployed successfully!${NC}"
    echo -e "${GREEN}🌐 Service is running at: https://$SERVER_HOST${NC}"
    echo -e "${GREEN}📋 API Docs: https://$SERVER_HOST/docs${NC}"
    echo -e "${GREEN}🔗 GraphQL: https://$SERVER_HOST/graphql${NC}"
else
    echo -e "${RED}❌ Deployment failed. Checking logs...${NC}"
    run_remote "systemctl status $SERVICE_NAME"
    run_remote "journalctl -u $SERVICE_NAME --no-pager -n 20"
    exit 1
fi

echo -e "${GREEN}🎉 RAGAR Backend deployment completed successfully!${NC}" 