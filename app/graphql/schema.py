from ariadne import make_executable_schema, gql

# GraphQL type definitions
type_defs = gql("""
    scalar JSON
    scalar DateTime
    
    type Query {
        # User queries
        me: User
        user(id: ID!): User
        checkUsernameAvailability(username: String!): UsernameCheckResult!
        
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
        googleAuth(input: GoogleAuthInput!): AuthResponse!
        refreshToken(refreshToken: String!): AuthResponse!
        
        # Provider connection management
        initiateProviderAuth(input: ProviderAuthInput!): ProviderAuthResponse!
        completeProviderAuth(providerId: String!, code: String!, state: String!): ProviderConnection!
        disconnectProvider(providerId: String!): Boolean!
        refreshProviderConnection(providerId: String!): ProviderConnection!
        
        # User management
        updateUserProfile(input: UpdateUserInput!): User!
        updatePreferredGames(gameIds: [String!]!): User!
        
        # Settings management
        updateSecuritySettings(input: SecuritySettingsInput!): User!
        updateNotificationSettings(input: NotificationSettingsInput!): User!
        updateCommunicationSettings(input: CommunicationSettingsInput!): User!
        updatePrivacySettings(input: PrivacySettingsInput!): User!
        
        # Subscription management
        upgradeSubscription(input: UpgradeSubscriptionInput!): SubscriptionResponse!
        cancelSubscription: SubscriptionResponse!
        updateBillingCycle(billingCycle: String!): User!
        updateAutoRenew(autoRenew: Boolean!): SubscriptionResponse!
        
        # Payment management
        addPaymentMethod(input: AddPaymentMethodInput!): PaymentMethodResponse!
        removePaymentMethod(paymentMethodId: String!): Boolean!
        setDefaultPaymentMethod(paymentMethodId: String!): Boolean!
        
        # Game Collection management
        addToGameCollection(input: AddToCollectionInput!): User!
        updateGameCollectionEntry(input: UpdateCollectionEntryInput!): User!
        removeFromGameCollection(gameId: String!): User!
        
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
    
    # Game Collection types
    type GameCollectionEntry {
        gameId: String!
        dateAdded: DateTime!
        personalNotes: String
        userPromptName: String
        isActive: Boolean!
        priority: Int!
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
        collectedGames: [GameCollectionEntry!]!
        gamingProfiles: JSON
        linkedGames: JSON
        isActive: Boolean!
        isVerified: Boolean!
        createdAt: DateTime!
        lastLogin: DateTime
        # Extended Profile Fields
        profile: UserProfile
        gamingProfile: UserGamingProfile
        settings: UserSettings
    }
    
    type UserProfile {
        displayName: String
        avatar: String
        avatarThumb: String
        avatarFull: String
        biography: String
        favoriteClass: String
        playstyle: String
        timezone: String
        location: String
        website: String
        socialLinks: JSON
        profileBanner: String
    }
    
    type UserGamingProfile {
        favoriteGame: String
        favoriteGames: [String!]!
        platforms: [String!]!
        skillLevel: String
        playstyle: String
        gamingHoursPerWeek: Int
        preferredGenres: [String!]!
        achievements: [String!]!
        streamingPlatforms: [String!]!
    }
    
    type SecuritySettings {
        twoFactorEnabled: Boolean!
        passwordLastChanged: DateTime
        loginNotifications: Boolean!
    }
    
    type NotificationSettings {
        emailNotifications: Boolean!
        pushNotifications: Boolean!
        smsNotifications: Boolean!
        gameUpdates: Boolean!
        weeklyDigest: Boolean!
        marketingEmails: Boolean!
        soundEnabled: Boolean!
    }
    
    type CommunicationSettings {
        emailAddress: String
        phoneNumber: String
        smsEnabled: Boolean!
    }
    
    type SubscriptionSettings {
        subscriptionTier: String!
        autoRenew: Boolean!
        billingCycle: String!
        # New subscription details
        maxCollections: Int!
        tokenLimit: Int!
        maxConnections: Int!
        currentPeriodStart: DateTime
        currentPeriodEnd: DateTime
        cancelAtPeriodEnd: Boolean!
        stripeSubscriptionId: String
        stripeCustomerId: String
        # Scheduled changes
        scheduledTierChange: String
        scheduledBillingCycleChange: String
        scheduledChangeDate: DateTime
        subscriptionStatus: String!
    }
    
    type PrivacySettings {
        profileVisibility: String!
        dataSharing: Boolean!
        analyticsOptOut: Boolean!
    }
    
    type UserSettings {
        security: SecuritySettings!
        notifications: NotificationSettings!
        communication: CommunicationSettings!
        subscription: SubscriptionSettings!
        privacy: PrivacySettings!
        theme: String!
        language: String!
        timezone: String!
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
        emailOrUsername: String!
        password: String!
    }
    
    input GoogleAuthInput {
        googleToken: String!
    }
    
    input ProviderAuthInput {
        providerId: String!
        redirectUri: String!
        scopes: [String!]
    }
    
    input UpdateUserInput {
        username: String
        firstName: String
        lastName: String
        avatarUrl: String
        # Profile fields
        profile: ProfileInput
        # Gaming profile fields
        gamingProfile: GamingProfileInput
    }
    
    input ProfileInput {
        displayName: String
        avatar: String
        avatarThumb: String
        avatarFull: String
        biography: String
        favoriteClass: String
        playstyle: String
        timezone: String
        location: String
        website: String
        socialLinks: JSON
        profileBanner: String
    }
    
    input GamingProfileInput {
        favoriteGame: String
        favoriteGames: [String!]
        platforms: [String!]
        skillLevel: String
        playstyle: String
        gamingHoursPerWeek: Int
        preferredGenres: [String!]
        achievements: [String!]
        streamingPlatforms: [String!]
    }
    
    input SecuritySettingsInput {
        twoFactorEnabled: Boolean
        loginNotifications: Boolean
    }
    
    input NotificationSettingsInput {
        emailNotifications: Boolean
        pushNotifications: Boolean
        smsNotifications: Boolean
        gameUpdates: Boolean
        weeklyDigest: Boolean
        marketingEmails: Boolean
        soundEnabled: Boolean
    }
    
    input CommunicationSettingsInput {
        emailAddress: String
        phoneNumber: String
        smsEnabled: Boolean
    }
    
    input PrivacySettingsInput {
        profileVisibility: String
        dataSharing: Boolean
        analyticsOptOut: Boolean
    }
    
    # Game Collection input types
    input AddToCollectionInput {
        gameId: String!
        personalNotes: String
        userPromptName: String
        priority: Int = 1
    }
    
    input UpdateCollectionEntryInput {
        gameId: String!
        personalNotes: String
        userPromptName: String
        priority: Int
        isActive: Boolean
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
        isNewUser: Boolean
        generatedUsername: String
    }
    
    type UsernameCheckResult {
        available: Boolean!
        valid: Boolean!
        message: String
        suggestions: [String!]
    }
    
    # Subscription and Payment types
    type SubscriptionTier {
        id: String!
        name: String!
        displayName: String!
        price: Float!
        billingCycle: String!
        maxCollections: Int!
        tokenLimit: Int!
        maxConnections: Int!
        features: [String!]!
        isPopular: Boolean!
        stripePriceId: String
    }
    
    type UpgradeSuggestion {
        id: String!
        name: String!
        displayName: String!
        price: Float!
        features: [String!]!
        isPopular: Boolean!
    }
    
    type CurrentSubscriptionStatus {
        tier: String!
        displayName: String!
        price: Float!
        maxCollections: Int!
        tokenLimit: Int!
        maxConnections: Int!
        features: [String!]!
        autoRenew: Boolean!
        billingCycle: String!
        currentPeriodStart: DateTime
        currentPeriodEnd: DateTime
        cancelAtPeriodEnd: Boolean!
        isActive: Boolean!
        canUpgrade: Boolean!
        upgradeSuggestions: [UpgradeSuggestion!]!
        stripeSubscriptionId: String
        stripeCustomerId: String
        # Scheduled changes
        scheduledTierChange: String
        scheduledChangeDisplayName: String
        scheduledBillingCycleChange: String
        scheduledChangeDate: DateTime
        subscriptionStatus: String!
    }
    
    type PaymentMethod {
        id: String!
        type: String!
        last4: String
        brand: String
        expiryMonth: Int
        expiryYear: Int
        isDefault: Boolean!
        createdAt: DateTime!
    }
    
    type BillingHistory {
        id: String!
        type: String!
        amount: Float!
        amountRefunded: Float
        currency: String!
        status: String!
        description: String
        invoiceUrl: String
        paidAt: DateTime
        createdAt: DateTime!
        refunded: Boolean
        chargeId: String
        reason: String
        receiptNumber: String
        paymentMethod: String
        subscriptionId: String
    }
    
    type SubscriptionResponse {
        success: Boolean!
        subscription: CurrentSubscriptionStatus
        error: String
        requiresPaymentMethod: Boolean
        clientSecret: String
    }
    
    type PaymentMethodResponse {
        success: Boolean!
        paymentMethod: PaymentMethod
        error: String
        clientSecret: String
    }
    
    # Subscription and Payment input types
    input UpgradeSubscriptionInput {
        tierName: String!
        billingCycle: String!
        paymentMethodId: String
    }
    
    input AddPaymentMethodInput {
        paymentMethodId: String!
        setAsDefault: Boolean = false
    }
    
    # Additional queries for subscription and payment
    extend type Query {
        subscriptionTiers: [SubscriptionTier!]!
        userPaymentMethods: [PaymentMethod!]!
        userBillingHistory(limit: Int = 10): [BillingHistory!]!
        currentSubscription: CurrentSubscriptionStatus
    }
""")

# Export for main.py
__all__ = ["type_defs"] 