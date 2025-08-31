from ariadne import make_executable_schema, gql

# GraphQL type definitions
type_defs = gql("""
    scalar JSON
    scalar DateTime
    
    type Query {
        # User queries
        me: User
        user(id: ID!): User
        
        # Gaming queries  
        supportedGames: [SupportedGame!]!
        allGames: [Game!]!
        
        # Game Provider queries (primary connection management)
        gameProviders(type: String): [GameProvider!]!
        gameProvider(id: ID!): GameProvider
        providerConnections(providerId: String): [ProviderConnection!]!
        userProviderConnections: [ProviderConnection!]!
        
        # Game Tags queries (genres and categories)
        gameTags(type: String): [GameTag!]!
        
        # Game data queries (retrieved through provider connections)
        gameCharacters(providerId: String!, gameSlug: String): GameCharactersResponse
        gamesFromProvider(providerId: String!): [GameFromProvider!]!
    }
    
    type Mutation {
        # Authentication
        register(input: RegisterInput!): AuthResponse!
        login(input: LoginInput!): AuthResponse!
        refreshToken(refreshToken: String!): AuthResponse!
        
        # Provider connection management
        initiateProviderAuth(input: ProviderAuthInput!): ProviderAuthResponse!
        completeProviderAuth(providerId: String!, code: String!, state: String!): ProviderConnection!
        disconnectProvider(providerId: String!): Boolean!
        refreshProviderConnection(providerId: String!): ProviderConnection!
        
        # User management
        updateUserProfile(input: UpdateUserInput!): User!
        updatePreferredGames(gameIds: [String!]!): User!
        
        # Game Provider management
        createGameProvider(input: CreateGameProviderInput!): GameProvider!
        updateGameProvider(id: ID!, input: UpdateGameProviderInput!): GameProvider!
        deleteGameProvider(id: ID!): Boolean!
        testProviderConnection(providerId: String!): ProviderTestResult!
        
        # Provider Connection management
        createProviderConnection(input: CreateProviderConnectionInput!): ProviderConnection!
        updateProviderConnection(id: ID!, input: UpdateProviderConnectionInput!): ProviderConnection!
        deleteProviderConnection(id: ID!): Boolean!
    }
    
    # User types
    type User {
        id: ID!
        email: String!
        username: String!
        firstName: String
        lastName: String
        avatarUrl: String
        preferredGames: [String!]!
        gamingProfiles: JSON
        linkedGames: JSON
        isActive: Boolean!
        isVerified: Boolean!
        createdAt: DateTime!
        lastLogin: DateTime
    }
    
    # Gaming types
    type SupportedGame {
        id: String!
        name: String!
        provider: String!
        description: String
        iconUrl: String
        connectionType: String!
        requiresOAuth: Boolean!
        scopes: [String!]
        slug: String!
        gameId: String
    }
    
    type GameConnection {
        id: ID!
        gameId: String!
        platform: String!
        userProfile: JSON
        characters: [JSON!]
        connectedAt: DateTime!
        lastSync: DateTime
        isActive: Boolean!
        isTokenExpired: Boolean!
    }
    
    type GameCharactersResponse {
        success: Boolean!
        characters: [JSON!]
        error: String
    }
    
    type ProviderAuthResponse {
        success: Boolean!
        authUrl: String
        state: String
        sessionId: String
        providerName: String
        error: String
    }
    
    # Input types
    input RegisterInput {
        email: String!
        username: String!
        password: String!
        firstName: String
        lastName: String
    }
    
    input LoginInput {
        email: String!
        password: String!
    }
    
    input ProviderAuthInput {
        providerId: String!
        redirectUri: String!
        scopes: [String!]
    }
    
    input UpdateUserInput {
        firstName: String
        lastName: String
        avatarUrl: String
    }
    
    # Game Provider types
    type GameFromProvider {
        slug: String!
        name: String!
        providerId: String!
        providerName: String!
        hasActiveConnection: Boolean!
        lastSyncedAt: DateTime
        availableEndpoints: [String!]!
        supportedFeatures: [String!]!
    }
    
    type Game {
        id: ID!
        gameId: String!
        slug: String!
        name: String!
        shortName: String
        description: String
        status: String!
        franchise: String
        seriesNumber: Int
        genre: String
        categoryIds: [String!]!
        gameCompanyProviderId: String
        platformProviderIds: [String!]!
        developer: String
        publisher: String
        platforms: [String!]!
        releaseDate: DateTime
        officialSiteUrl: String
        createdAt: DateTime!
        updatedAt: DateTime!
    }
    
    type GameProvider {
        id: ID!
        providerId: String!
        name: String!
        slug: String!
        displayName: String!
        providerType: String!
        companyName: String
        websiteUrl: String
        supportUrl: String
        developerPortalUrl: String
        connectionType: String!
        isActive: Boolean!
        requiresApproval: Boolean!
        oauthConfig: JSON
        # API Configuration
        apiAvailable: Boolean!
        apiDocsUrl: String
        apiBaseUrl: String
        apiKey: String
        defaultScopes: [String!]!
        rateLimitPerHour: Int
        rateLimitPerMinute: Int
        # OAuth Endpoints
        authUrl: String
        tokenUrl: String
        userInfoUrl: String
        redirectUris: [String!]!
        # Platform Info
        supportedPlatforms: [String!]!
        regions: [String!]!
        description: String
        logoUrl: String
        iconUrl: String
        statusPageUrl: String
        createdBy: String
        notes: String
        lastTested: DateTime
        testStatus: String
        createdAt: DateTime!
        updatedAt: DateTime!
    }

    type GameTag {
        id: ID!
        externalId: Int!
        name: String!
        slug: String!
        type: String!
    }
    
    type ProviderConnection {
        id: ID!
        providerId: String!
        providerName: String!
        providerDisplayName: String!
        connectionName: String!
        connectionType: String!
        endpointBase: String
        isActive: Boolean!
        connectedAt: DateTime!
        lastSuccessfulCall: DateTime
        lastError: String
        errorCount: Int!
        requestsToday: Int!
        dailyLimit: Int
        requestsPerMinute: Int
        environment: String!
        createdBy: String!
        notes: String
        createdAt: DateTime!
        updatedAt: DateTime!
    }
    
    type ProviderTestResult {
        success: Boolean!
        providerId: String!
        responseTime: Int
        statusCode: Int
        error: String
        testedAt: DateTime!
    }
    
    # Game Provider input types
    input CreateGameProviderInput {
        name: String!
        slug: String!
        displayName: String!
        providerType: String!
        companyName: String
        websiteUrl: String
        supportUrl: String
        developerPortalUrl: String
        connectionType: String!
        isActive: Boolean = true
        requiresApproval: Boolean = false
        oauthConfig: JSON
        supportedPlatforms: [String!]
        regions: [String!]
        description: String
        logoUrl: String
        iconUrl: String
        statusPageUrl: String
        notes: String
    }
    
    input UpdateGameProviderInput {
        name: String
        slug: String
        displayName: String
        providerType: String
        companyName: String
        websiteUrl: String
        supportUrl: String
        developerPortalUrl: String
        connectionType: String
        isActive: Boolean
        requiresApproval: Boolean
        oauthConfig: JSON
        supportedPlatforms: [String!]
        regions: [String!]
        description: String
        logoUrl: String
        iconUrl: String
        statusPageUrl: String
        notes: String
    }
    
    input CreateProviderConnectionInput {
        providerId: String!
        connectionName: String!
        connectionType: String!
        credentials: JSON!
        endpointBase: String
        dailyLimit: Int
        requestsPerMinute: Int
        environment: String = "production"
        notes: String
    }
    
    input UpdateProviderConnectionInput {
        connectionName: String
        connectionType: String
        credentials: JSON
        endpointBase: String
        isActive: Boolean
        dailyLimit: Int
        requestsPerMinute: Int
        environment: String
        notes: String
    }
    
    # Response types
    type AuthResponse {
        success: Boolean!
        token: String
        refreshToken: String
        user: User
        error: String
    }
""")

# Export for main.py
__all__ = ["type_defs"] 