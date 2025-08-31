# Bungie OAuth Setup for RAGAR

## Overview
This document explains how to set up Destiny 2 authentication through Bungie's OAuth API.

## Required Setup Steps

### 1. Bungie.net Developer Application
1. Go to https://www.bungie.net/en/Application
2. Click "Create New App"
3. Fill out application details:
   - **App Name**: RAGAR Gaming AI
   - **Website**: https://ai-gamer.pro
   - **Application Status**: Private
   - **OAuth Client Type**: Confidential
   - **Redirect URL**: `https://ai-gamer.pro/auth/gaming/destiny2`
   - **Scope**: Read your Destiny 2 information (ReadUserData)
   - **Origin Header**: https://ai-gamer.pro

### 2. Environment Variables
Add these to your `.env` file:

```bash
# Bungie API Configuration
BUNGIE_API_KEY=your-api-key-here
BUNGIE_CLIENT_ID=your-client-id-here
BUNGIE_CLIENT_SECRET=your-client-secret-here
```

### 3. OAuth Flow Details

#### Bungie's Two-Step OAuth Flow:
1. **JoinUp Page**: `https://www.bungie.net/en/User/JoinUp`
   - User selects their gaming platform (PlayStation, Xbox, Steam, etc.)
   - Bungie handles platform linking

2. **OAuth Authorize**: `https://www.bungie.net/en/OAuth/Authorize`
   - Standard OAuth 2.0 authorization code flow
   - Supports PKCE for enhanced security

#### Parameters:
- **client_id**: Your Bungie application client ID
- **response_type**: `code`
- **state**: Session identifier for security
- **scope**: `ReadUserData` (for character data access)
- **bru**: Bungie Redirect URI pointing to OAuth/Authorize endpoint

## Testing with DIM's Configuration
For development/testing, you can use DIM's client ID: `13672`

**Note**: This is only for understanding the flow. In production, you MUST use your own Bungie application credentials.

## API Endpoints

### Authentication Flow:
1. **Initiate**: `POST /api/auth/gaming/destiny2/initiate`
2. **Callback**: `POST /api/auth/gaming/destiny2/callback` 

### Bungie API Endpoints:
- **OAuth Token**: `https://www.bungie.net/Platform/App/OAuth/Token/`
- **User Info**: `https://www.bungie.net/Platform/User/GetMembershipsForCurrentUser/`
- **Character Data**: `https://www.bungie.net/Platform/Destiny2/{membershipType}/Profile/{destinyMembershipId}/`

## Required Headers
All Bungie API requests require:
- **Authorization**: `Bearer {access_token}`
- **X-API-Key**: `{your_bungie_api_key}`

## Rate Limiting
Bungie enforces strict rate limits:
- **25 requests per second** per application
- **25,000 requests per hour** per application

## Security Notes
- Always use HTTPS in production
- Validate state parameter to prevent CSRF attacks
- Store tokens securely (encrypted at rest)
- Implement proper token refresh logic
- Never expose client secrets in frontend code

## Resources
- [Bungie API Documentation](https://bungie-net.github.io/)
- [Bungie OAuth Guide](https://github.com/Bungie-net/api/wiki/OAuth-Documentation)
- [Destiny Item Manager (DIM)](https://destinyitemmanager.com/) - Reference implementation