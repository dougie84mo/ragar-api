from beanie import Document, Indexed
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4

# Enums
class GameProviderLegacy(str, Enum):
    """Legacy enum for backward compatibility - deprecated, use GameProvider Document instead"""
    DESTINY2 = "DESTINY2"
    POE = "POE"
    POE2 = "POE2"
    DIABLO4 = "DIABLO4"
    DIABLO2 = "DIABLO2"
    WOW = "WOW"
    BATTLENET = "BATTLENET"  # Battle.net platform for Blizzard games
    STEAM = "STEAM"          # Steam platform
    EPIC = "EPIC"            # Epic Games platform
    MINECRAFT = "MINECRAFT"

class UserRole(str, Enum):
    USER = "USER"
    ADMIN = "ADMIN"
    MODERATOR = "MODERATOR"

class AuthMethod(str, Enum):
    EMAIL = "email"
    GOOGLE = "google"
    APPLE = "apple"
    FACEBOOK = "facebook"
    STEAM = "steam"
    DISCORD = "discord"

class SkillLevel(str, Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    EXPERT = "expert"

class PlayStyle(str, Enum):
    CASUAL = "casual"
    COMPETITIVE = "competitive"
    HARDCORE = "hardcore"

class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"

class MessageType(str, Enum):
    GENERAL = "GENERAL"
    BUILD = "BUILD"
    LORE = "LORE"
    STRATEGY = "STRATEGY"
    PROGRESSION = "PROGRESSION"

class BuildDifficulty(str, Enum):
    BEGINNER = "Beginner"
    INTERMEDIATE = "Intermediate"
    ADVANCED = "Advanced"
    EXPERT = "Expert"

class SourceType(str, Enum):
    WIKI = "WIKI"
    OFFICIAL = "OFFICIAL"
    COMMUNITY = "COMMUNITY"
    REDDIT = "REDDIT"
    GUIDE = "GUIDE"

class KnowledgeCategory(str, Enum):
    BUILD = "BUILD"
    LORE = "LORE"
    MECHANICS = "MECHANICS"
    STRATEGY = "STRATEGY"
    PATCH_NOTES = "PATCH_NOTES"
    GUIDE = "GUIDE"

class TrainingDataType(str, Enum):
    VISUAL = "VISUAL"           # Screenshots, UI examples
    DATASET = "DATASET"         # JSON/CSV data files
    CODE = "CODE"              # Code examples, snippets
    DOCUMENTATION = "DOCUMENTATION"  # Markdown docs, guides
    MODEL = "MODEL"            # ML model checkpoints
    EMBEDDING = "EMBEDDING"    # Vector embeddings
    EVALUATION = "EVALUATION"  # Test data, benchmarks

class ContentCategory(str, Enum):
    AUTH = "auth"
    INVENTORY = "inventory" 
    GAMEPLAY = "gameplay"
    CHARACTER = "character"
    UI = "ui"
    ENDGAME = "endgame"
    API = "api"
    MECHANICS = "mechanics"

class PipelineType(str, Enum):
    INGESTION = "ingestion"
    EMBEDDING = "embedding"
    EVALUATION = "evaluation"
    INFERENCE = "inference"
    TRAINING = "training"

class PipelineStatus(str, Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    PAUSED = "paused"

class ProviderType(str, Enum):
    PLATFORM = "platform"        # Steam, Xbox, PlayStation, Epic
    GAME_COMPANY = "game_company" # Bungie, Grinding Gear Games, Blizzard
    API_SERVICE = "api_service"   # Third-party data providers

class ConnectionType(str, Enum):
    OAUTH2 = "oauth2"
    OAUTH21_PKCE = "oauth21_pkce"
    OPENID = "openid"
    API_KEY = "api_key"
    MANUAL = "manual"
    DISABLED = "disabled"

# Embedded Models
class OAuthProvider(BaseModel):
    id: Optional[str] = None
    email: Optional[str] = None
    username: Optional[str] = None
    connected_at: Optional[datetime] = None

class NotificationPreferences(BaseModel):
    email: bool = True
    push: bool = False
    game_updates: bool = True
    build_recommendations: bool = True

class PrivacyPreferences(BaseModel):
    profile_visible: bool = True
    share_game_stats: bool = False

class Preferences(BaseModel):
    notifications: NotificationPreferences = Field(default_factory=NotificationPreferences)
    privacy: PrivacyPreferences = Field(default_factory=PrivacyPreferences)

class SecuritySettings(BaseModel):
    """User security settings"""
    two_factor_enabled: bool = False
    password_last_changed: Optional[datetime] = None
    login_notifications: bool = True

class NotificationSettings(BaseModel):
    """Comprehensive notification preferences"""
    email_notifications: bool = True
    push_notifications: bool = True
    sms_notifications: bool = False
    game_updates: bool = True
    weekly_digest: bool = False
    marketing_emails: bool = False
    sound_enabled: bool = True

class CommunicationSettings(BaseModel):
    """Email and SMS settings"""
    email_address: Optional[str] = None  # For display only, actual email is on User model
    phone_number: Optional[str] = None
    sms_enabled: bool = False

class SubscriptionSettings(BaseModel):
    """Subscription and billing settings"""
    subscription_tier: str = "free"  # free, casual_gamer, daily_gamer, hardcore_gamer
    auto_renew: bool = True
    billing_cycle: str = "monthly"  # monthly, yearly
    # New subscription details
    max_collections: int = 5  # Default for free tier
    token_limit: int = 2000   # Default for free tier
    max_connections: int = 0  # Default for free tier
    current_period_start: Optional[datetime] = None
    current_period_end: Optional[datetime] = None
    cancel_at_period_end: bool = False
    stripe_subscription_id: Optional[str] = None
    stripe_customer_id: Optional[str] = None
    
    # Scheduled subscription changes (for downgrades/cancellations)
    scheduled_tier_change: Optional[str] = None  # Tier to change to at period end
    scheduled_billing_cycle_change: Optional[str] = None  # Billing cycle to change to at period end
    scheduled_change_date: Optional[datetime] = None  # When the change will take effect
    
    # Subscription status
    subscription_status: str = "active"  # active, past_due, canceled, incomplete, trialing

class PrivacySettings(BaseModel):
    """Privacy and data sharing settings"""
    profile_visibility: str = "public"  # public, friends, private
    data_sharing: bool = False
    analytics_opt_out: bool = False

class UserSettings(BaseModel):
    """Comprehensive user settings"""
    security: SecuritySettings = Field(default_factory=SecuritySettings)
    notifications: NotificationSettings = Field(default_factory=NotificationSettings)
    communication: CommunicationSettings = Field(default_factory=CommunicationSettings)
    subscription: SubscriptionSettings = Field(default_factory=SubscriptionSettings)
    privacy: PrivacySettings = Field(default_factory=PrivacySettings)
    # General settings
    theme: str = "dark"  # light, dark, system
    language: str = "English"
    timezone: str = "UTC"

class Profile(BaseModel):
    """User profile information"""
    display_name: Optional[str] = None
    avatar: Optional[str] = None  # Primary avatar URL (medium size)
    avatar_thumb: Optional[str] = None  # Thumbnail (150x150)
    avatar_full: Optional[str] = None  # Full size (800x800)
    biography: Optional[str] = None
    favorite_class: Optional[str] = None
    playstyle: Optional[str] = None
    timezone: Optional[str] = None
    location: Optional[str] = None
    website: Optional[str] = None
    social_links: Dict[str, str] = Field(default_factory=dict)  # e.g., {"twitter": "...", "twitch": "..."}
    profile_banner: Optional[str] = None  # Banner/header image URL

class GamingProfile(BaseModel):
    """Gaming-specific profile information"""
    favorite_game: Optional[str] = None  # Primary favorite game (single)
    favorite_games: List[str] = Field(default_factory=list)  # List of favorite games
    platforms: List[str] = Field(default_factory=list)  # Gaming platforms: ["PC", "PlayStation", "Xbox", etc.]
    skill_level: SkillLevel = SkillLevel.BEGINNER
    playstyle: PlayStyle = PlayStyle.CASUAL
    gaming_hours_per_week: Optional[int] = None
    preferred_genres: List[str] = Field(default_factory=list)  # ["RPG", "FPS", "Strategy", etc.]
    achievements: List[str] = Field(default_factory=list)  # User's gaming achievements/milestones
    streaming_platforms: List[str] = Field(default_factory=list)  # ["Twitch", "YouTube", etc.]

class GameProgress(BaseModel):
    game: GameProviderLegacy
    level: Optional[int] = None
    playtime_hours: Optional[int] = None
    completed_content: List[str] = Field(default_factory=list)
    current_goals: List[str] = Field(default_factory=list)
    last_updated: datetime = Field(default_factory=datetime.now)

class Equipment(BaseModel):
    slot: Optional[str] = None
    name: Optional[str] = None
    rarity: Optional[str] = None
    stats: List[str] = Field(default_factory=list)
    alternatives: List[str] = Field(default_factory=list)

class Skill(BaseModel):
    name: Optional[str] = None
    points: Optional[int] = None
    description: Optional[str] = None
    priority: Optional[int] = None

class BuildStats(BaseModel):
    damage: Optional[int] = None
    defense: Optional[int] = None
    utility: Optional[int] = None
    complexity: Optional[int] = None

class BuildRating(BaseModel):
    user_id: str
    rating: int = Field(ge=1, le=5)

class RAGSource(BaseModel):
    title: Optional[str] = None
    url: Optional[str] = None
    relevance_score: Optional[float] = None
    content_type: Optional[str] = None
    last_updated: Optional[datetime] = None

class PatchChange(BaseModel):
    category: Optional[str] = None
    item: Optional[str] = None
    change: Optional[str] = None
    impact: Optional[str] = None

class LatestPatch(BaseModel):
    version: Optional[str] = None
    release_date: Optional[datetime] = None
    highlights: List[str] = Field(default_factory=list)
    changes: List[PatchChange] = Field(default_factory=list)

# Document Models (MongoDB Collections)
class GameConnection(Document):
    user_id: str
    # Store canonical game identifier (uuid from Game.game_id)
    game_id: str
    # Convenience slug for display/queries
    game_slug: Optional[str] = None
    # Optional user-visible platform/channel (e.g., "playstation", "xbox", "steam")
    platform: Optional[str] = None
    connection_id: Optional[str] = None
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    token_type: Optional[str] = None
    # Preferred field for token expiry
    expires_at: Optional[datetime] = None
    # Kept for backward compatibility if previously stored
    token_expires_at: Optional[datetime] = None
    user_profile: Dict[str, Any] = Field(default_factory=dict)
    characters: List[Dict[str, Any]] = Field(default_factory=list)
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.now)
    last_updated: datetime = Field(default_factory=datetime.now)
    last_sync: Optional[datetime] = None

    def is_token_expired(self) -> bool:
        """Return True if the access token is expired (uses expires_at or token_expires_at)."""
        now = datetime.now(timezone.utc)
        if self.expires_at:
            # Ensure timezone-aware comparison
            exp = self.expires_at if self.expires_at.tzinfo else self.expires_at.replace(tzinfo=timezone.utc)
            return exp <= now
        if self.token_expires_at:
            exp = (
                self.token_expires_at
                if self.token_expires_at.tzinfo
                else self.token_expires_at.replace(tzinfo=timezone.utc)
            )
            return exp <= now
        return False

    def get_safe_data(self) -> Dict[str, Any]:
        """Return connection data safe for API responses (excludes sensitive info)"""
        return {
            "id": str(self.id),
            "user_id": self.user_id,
            "game_id": self.game_id,
            "platform": self.platform,
            "game_slug": self.game_slug,
            "connection_id": self.connection_id,
            "user_profile": self.user_profile,
            "characters": self.characters,
            "is_active": self.is_active,
            "is_token_expired": self.is_token_expired(),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "last_updated": self.last_updated.isoformat() if self.last_updated else None,
            "last_sync": self.last_sync.isoformat() if self.last_sync else None,
            # GraphQL camelCase aliases expected by client
            "gameId": self.game_id,
            "gameSlug": self.game_slug,
            "userProfile": self.user_profile,
            "isActive": self.is_active,
            "isTokenExpired": self.is_token_expired(),
            "connectedAt": self.created_at.isoformat() if self.created_at else None,
            "lastSync": self.last_sync.isoformat() if self.last_sync else None,
        }

    class Settings:
        name = "game_connections"
        indexes = ["user_id", "game_id"]

class GameCollectionEntry(BaseModel):
    """Enhanced game collection entry with metadata for personalized AI interactions"""
    game_id: str  # Game UUID from Game.game_id
    date_added: datetime = Field(default_factory=datetime.now)
    personal_notes: Optional[str] = None
    user_prompt_name: Optional[str] = None  # How user wants to be addressed in this game's chat
    is_active: bool = True  # Allow soft deletion
    priority: int = 1  # 1-5 priority level for AI focus
    
class User(Document):
    username: Indexed(str, unique=True)
    email: Indexed(str, unique=True)
    password: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    role: UserRole = UserRole.USER
    # Game collection with enhanced metadata for personalized AI interactions
    collected_games: List[GameCollectionEntry] = Field(default_factory=list)
    # Deprecated: favorited_games kept for backward compatibility during migration
    favorited_games: List[str] = Field(default_factory=list)
    email_verified: bool = False
    email_verification_token: Optional[str] = None
    password_reset_token: Optional[str] = None
    password_reset_expires: Optional[datetime] = None
    failed_login_attempts: int = 0
    account_locked: bool = False
    lock_until: Optional[datetime] = None
    auth_method: AuthMethod = AuthMethod.EMAIL
    is_active: bool = True
    profile: Profile = Field(default_factory=Profile)
    gaming_profile: GamingProfile = Field(default_factory=GamingProfile)
    preferences: Preferences = Field(default_factory=Preferences)
    settings: UserSettings = Field(default_factory=UserSettings)
    oauth_providers: Dict[str, OAuthProvider] = Field(default_factory=dict)
    game_progress: List[GameProgress] = Field(default_factory=list)
    # Quick map of linked games: { game_id (uuid): game_connection_id (mongo str) }
    linked_games: Dict[str, str] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.now)
    last_login: Optional[datetime] = None

    def get_safe_data(self) -> Dict[str, Any]:
        """Return user data safe for API responses (excludes sensitive info)"""
        # Helper function to safely serialize datetime
        def safe_datetime_iso(dt):
            if dt is None:
                return None
            # If it's already a string, return as-is
            if isinstance(dt, str):
                return dt
            # If it's a datetime object, convert to ISO format
            if hasattr(dt, 'isoformat'):
                return dt.isoformat()
            # Fallback: convert to string
            return str(dt)
        
        # Serialize Profile with camelCase for GraphQL
        profile_data = None
        if self.profile:
            profile_data = {
                "displayName": self.profile.display_name,
                "avatar": self.profile.avatar,
                "avatarThumb": self.profile.avatar_thumb,
                "avatarFull": self.profile.avatar_full,
                "biography": self.profile.biography,
                "favoriteClass": self.profile.favorite_class,
                "playstyle": self.profile.playstyle,
                "timezone": self.profile.timezone,
                "location": self.profile.location,
                "website": self.profile.website,
                "socialLinks": self.profile.social_links,
                "profileBanner": self.profile.profile_banner
            }
        
        # Serialize GamingProfile with camelCase for GraphQL
        gaming_profile_data = None
        if self.gaming_profile:
            gaming_profile_data = {
                "favoriteGame": self.gaming_profile.favorite_game,
                "favoriteGames": self.gaming_profile.favorite_games,
                "platforms": self.gaming_profile.platforms,
                "skillLevel": self.gaming_profile.skill_level.value if self.gaming_profile.skill_level else None,
                "playstyle": self.gaming_profile.playstyle.value if self.gaming_profile.playstyle else None,
                "gamingHoursPerWeek": self.gaming_profile.gaming_hours_per_week,
                "preferredGenres": self.gaming_profile.preferred_genres,
                "achievements": self.gaming_profile.achievements,
                "streamingPlatforms": self.gaming_profile.streaming_platforms
            }
        
        return {
            "id": str(self.id),
            "username": self.username,
            "email": self.email,
            "firstName": self.first_name,
            "lastName": self.last_name,
            "avatarUrl": self.profile.avatar if self.profile else None,
            "role": self.role.value,
            # Map favorited_games (uuids) to legacy preferredGames for frontend compatibility
            "preferredGames": self.favorited_games,
            # New game collection with enhanced metadata - map field names to GraphQL schema
            "collectedGames": [
                {
                    "gameId": entry.game_id,
                    "dateAdded": entry.date_added.isoformat() if entry.date_added else None,
                    "personalNotes": entry.personal_notes,
                    "userPromptName": entry.user_prompt_name,
                    "isActive": entry.is_active,
                    "priority": entry.priority
                }
                for entry in self.collected_games
            ] if self.collected_games else [],
            "isVerified": self.email_verified,
            "isActive": self.is_active,
            "createdAt": safe_datetime_iso(self.created_at),
            "lastLogin": safe_datetime_iso(self.last_login),
            "linkedGames": self.linked_games,
            # GraphQL-formatted nested objects with camelCase
            "profile": profile_data,
            "gamingProfile": gaming_profile_data,
            # Legacy snake_case for backward compatibility
            "gamingProfiles": self.gaming_profiles if hasattr(self, 'gaming_profiles') else {},
            "preferences": self.preferences.dict() if self.preferences else {},
            # Settings with camelCase for GraphQL
            "settings": {
                "security": {
                    "twoFactorEnabled": self.settings.security.two_factor_enabled,
                    "passwordLastChanged": safe_datetime_iso(self.settings.security.password_last_changed),
                    "loginNotifications": self.settings.security.login_notifications
                },
                "notifications": {
                    "emailNotifications": self.settings.notifications.email_notifications,
                    "pushNotifications": self.settings.notifications.push_notifications,
                    "smsNotifications": self.settings.notifications.sms_notifications,
                    "gameUpdates": self.settings.notifications.game_updates,
                    "weeklyDigest": self.settings.notifications.weekly_digest,
                    "marketingEmails": self.settings.notifications.marketing_emails,
                    "soundEnabled": self.settings.notifications.sound_enabled
                },
                "communication": {
                    "emailAddress": self.settings.communication.email_address or self.email,
                    "phoneNumber": self.settings.communication.phone_number,
                    "smsEnabled": self.settings.communication.sms_enabled
                },
                "subscription": {
                    "subscriptionTier": self.settings.subscription.subscription_tier,
                    "autoRenew": self.settings.subscription.auto_renew,
                    "billingCycle": self.settings.subscription.billing_cycle
                },
                "privacy": {
                    "profileVisibility": self.settings.privacy.profile_visibility,
                    "dataSharing": self.settings.privacy.data_sharing,
                    "analyticsOptOut": self.settings.privacy.analytics_opt_out
                },
                "theme": self.settings.theme,
                "language": self.settings.language,
                "timezone": self.settings.timezone
            } if self.settings else {}
        }

    class Settings:
        name = "users"
        # Unique indexes are now handled by Indexed field types above

class Build(Document):
    name: str
    game: GameProviderLegacy
    character_class: str = Field(alias="class")
    description: str
    difficulty: Optional[BuildDifficulty] = None
    tags: List[str] = Field(default_factory=list)
    equipment: List[Equipment] = Field(default_factory=list)
    skills: List[Skill] = Field(default_factory=list)
    stats: Optional[BuildStats] = None
    guide: Optional[str] = None
    author_id: str
    rating: float = Field(default=0.0, ge=0, le=5)
    votes: int = 0
    ratings: List[BuildRating] = Field(default_factory=list)
    views: int = 0
    favorites: List[str] = Field(default_factory=list)  # List of user IDs
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    class Settings:
        name = "builds"

class Message(BaseModel):
    content: str
    role: MessageRole
    message_type: MessageType = MessageType.GENERAL
    game_context: Optional[GameProviderLegacy] = None
    user_id: Optional[str] = None
    rag_sources: List[RAGSource] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=datetime.now)

class ChatSession(Document):
    user_id: str
    game: GameProviderLegacy
    messages: List[Message] = Field(default_factory=list)
    started_at: datetime = Field(default_factory=datetime.now)
    last_activity: datetime = Field(default_factory=datetime.now)

    class Settings:
        name = "chat_sessions"
        indexes = ["user_id", "game"]

class GameData(Document):
    game: GameProviderLegacy
    current_meta: List[str] = Field(default_factory=list)
    latest_patch: Optional[LatestPatch] = None
    weekly_rotations: List[str] = Field(default_factory=list)
    last_updated: datetime = Field(default_factory=datetime.now)

    class Settings:
        name = "game_data"
        indexes = ["game"]  # Create index on game field

class KnowledgeBase(Document):
    title: str
    content: str
    game: GameProviderLegacy
    category: Optional[KnowledgeCategory] = None
    tags: List[str] = Field(default_factory=list)
    url: Optional[str] = None
    source_type: Optional[SourceType] = None
    last_updated: datetime = Field(default_factory=datetime.now)
    embedding: List[float] = Field(default_factory=list)  # Vector embedding for RAG
    relevance_score: Optional[float] = None
    verified: bool = False
    neural_metadata: Dict[str, Any] = Field(default_factory=dict)

    class Settings:
        name = "knowledge_base"

# ==================== Catalog Models (Admin-managed) ====================

class Platform(Document):
    """Gaming platform (console/pc/mobile/etc.) catalog entry"""
    name: str
    slug: Indexed(str, unique=True)
    manufacturer: Optional[str] = None
    family: Optional[str] = None
    category: Optional[str] = None  # e.g., home_console, pc, mobile, cloud, browser
    generation: Optional[int] = None
    release_year: Optional[int] = None
    discontinued_year: Optional[int] = None
    media: List[str] = Field(default_factory=list)
    official_site_url: Optional[str] = None
    wikipedia_url: Optional[str] = None
    notes: Optional[str] = None
    api_primary_source: Optional[str] = None
    igdb_platform_id: Optional[int] = None
    igdb_slug: Optional[str] = None
    igdb_url: Optional[str] = None
    mobygames_platform_id: Optional[int] = None
    mobygames_url: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    class Settings:
        name = "platforms"
        indexes = ["slug", "category", "manufacturer"]


class GameTag(Document):
    """Game tag taxonomy (Genre/Category)"""
    external_id: int
    name: str
    slug: Indexed(str, unique=True)
    type: str  # 'Genre' | 'Category'

    class Settings:
        name = "game_tags"
        indexes = ["type", "slug"]


class Game(Document):
    """Admin-managed game catalog entry"""
    game_id: Indexed(str, unique=True) = Field(default_factory=lambda: str(uuid4()))
    slug: Indexed(str, unique=True)
    name: str
    short_name: Optional[str] = None
    aliases: List[str] = Field(default_factory=list)
    genre: Optional[str] = None
    category_ids: List[str] = Field(default_factory=list)  # msasf - Multiple categories
    developer: Optional[str] = None
    publisher: Optional[str] = None
    platforms: List[str] = Field(default_factory=list)  # platform slugs
    release_date: Optional[datetime] = None
    early_access_date: Optional[datetime] = None
    status: str = "released"  # announced/alpha/beta/released/sunset
    update_cadence_days: Optional[int] = None
    official_site_url: Optional[str] = None
    community_channels: Dict[str, Any] = Field(default_factory=dict)
    wiki_urls: List[str] = Field(default_factory=list)
    languages: List[str] = Field(default_factory=list)
    data_license: Optional[str] = None
    description: Optional[str] = None
    notes: Optional[str] = None
    
    # Provider relationships - clear separation
    game_company_provider_id: Optional[str] = None              # Single game company (bungie, grinding-gear-games, blizzard)
    platform_provider_ids: List[str] = Field(default_factory=list)  # Multiple platforms [steam, xbox, playstation]
    
    # UPDATED: Enhanced metadata
    franchise: Optional[str] = None                # "Destiny", "Diablo", "Path of Exile"
    series_number: Optional[int] = None            # 2 for "Destiny 2"
    
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    class Settings:
        name = "games"
        indexes = ["slug", "status", "name"]


class GameVersion(Document):
    """Game version/season/expansion catalog"""
    game_slug: str  # references Game.slug
    version: str
    semver_major: Optional[int] = None
    semver_minor: Optional[int] = None
    semver_patch: Optional[int] = None
    build_number: Optional[str] = None
    codename: Optional[str] = None
    season_name: Optional[str] = None
    season_number: Optional[int] = None
    expansion_name: Optional[str] = None
    patch_type: str = "minor"  # major/minor/hotfix/server/balance/content
    status: str = "released"  # planned/released/deprecated
    is_current: bool = False
    release_date: Optional[datetime] = None
    effective_from: Optional[datetime] = None
    effective_to: Optional[datetime] = None
    changelog: Optional[str] = None
    changelog_url: Optional[str] = None
    diff_summary: Dict[str, Any] = Field(default_factory=dict)
    breaking_changes: bool = False
    retrain_required: bool = False
    retriever_index_version: Optional[str] = None
    data_schema_version: Optional[str] = None
    api_schema_version: Optional[str] = None
    api_compat_min: Optional[str] = None
    api_compat_max: Optional[str] = None
    source_urls: List[str] = Field(default_factory=list)
    checksum: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    class Settings:
        name = "game_versions"
        indexes = [
            ["game_slug", "release_date"],
            ["game_slug", "semver_major", "semver_minor", "semver_patch"],
            "status",
        ]

class TrainingDataset(Document):
    """Training dataset with file storage and metadata management"""
    game: GameProviderLegacy
    name: str
    description: str
    data_type: TrainingDataType
    category: ContentCategory
    version: str = "1.0.0"
    file_path: Optional[str] = None  # File storage path
    metadata: Dict[str, Any] = Field(default_factory=dict)
    tags: List[str] = Field(default_factory=list)
    size_bytes: Optional[int] = None
    checksum: Optional[str] = None
    created_by: str  # Admin user ID
    status: str = "active"  # active, archived, processing
    download_count: int = 0
    usage_count: int = 0  # Times used in pipelines
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    class Settings:
        name = "training_datasets"
        indexes = ["game", "data_type", "category", "created_by", "status"]

class TrainingPipeline(Document):
    """ML training pipeline configuration and execution tracking"""
    name: str
    game: GameProviderLegacy
    description: str
    pipeline_type: PipelineType
    configuration: Dict[str, Any] = Field(default_factory=dict)
    datasets: List[str] = Field(default_factory=list)  # TrainingDataset IDs
    status: PipelineStatus = PipelineStatus.DRAFT
    last_run: Optional[datetime] = None
    next_scheduled_run: Optional[datetime] = None
    results: Dict[str, Any] = Field(default_factory=dict)
    metrics: Dict[str, float] = Field(default_factory=dict)
    error_log: List[str] = Field(default_factory=list)
    run_count: int = 0
    success_count: int = 0
    created_by: str
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    class Settings:
        name = "training_pipelines"
        indexes = ["game", "pipeline_type", "status", "created_by"]

class AdminActivity(Document):
    """Audit trail for admin actions on training data"""
    user_id: str
    action: str  # create, update, delete, upload, run_pipeline, download
    resource_type: str  # dataset, pipeline, model, file
    resource_id: Optional[str] = None
    resource_name: Optional[str] = None
    details: Dict[str, Any] = Field(default_factory=dict)
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.now)

    class Settings:
        name = "admin_activities"
        indexes = ["user_id", "action", "resource_type", "timestamp"]

class GameProvider(Document):
    """Game provider/platform catalog for authentication and API management"""
    # Core Identity
    provider_id: Indexed(str, unique=True) = Field(default_factory=lambda: str(uuid4()))
    name: str                              # "Steam", "Bungie", "Grinding Gear Games"
    slug: Indexed(str, unique=True)        # "steam", "bungie", "ggg"
    display_name: str                      # "Steam Platform", "Bungie (Destiny)"
    provider_type: ProviderType
    
    # Business Info
    company_name: Optional[str] = None     # Official company name
    website_url: Optional[str] = None
    support_url: Optional[str] = None
    developer_portal_url: Optional[str] = None
    
    # Connection Configuration
    connection_type: ConnectionType = ConnectionType.DISABLED
    is_active: bool = True
    requires_approval: bool = False        # Some APIs require approval
    
    # OAuth/API Configuration
    oauth_config: Dict[str, Any] = Field(default_factory=dict)
    # Structure: {
    #   "client_id": "...",
    #   "client_secret": "...",
    #   "auth_url": "...",
    #   "token_url": "...",
    #   "user_info_url": "...",
    #   "default_scopes": ["scope1", "scope2"],
    #   "redirect_uris": ["..."],
    #   "api_base_url": "...",
    #   "api_docs_url": "...",
    #   "rate_limits": {...},
    #   "endpoints": {...}
    # }
    
    # API Configuration (separate from OAuth for clarity)
    api_available: bool = False
    api_docs_url: Optional[str] = None
    api_base_url: Optional[str] = None
    api_key: Optional[str] = None  # For API-key based authentication
    default_scopes: List[str] = Field(default_factory=list)  # Default OAuth scopes
    rate_limit_per_hour: Optional[int] = None
    rate_limit_per_minute: Optional[int] = None
    
    # OAuth Endpoints (extracted for easier access)
    auth_url: Optional[str] = None
    token_url: Optional[str] = None
    user_info_url: Optional[str] = None
    redirect_uris: List[str] = Field(default_factory=list)
    
    # Platform-specific
    supported_platforms: List[str] = Field(default_factory=list)  # ["pc", "console", "mobile"]
    regions: List[str] = Field(default_factory=list)             # ["us", "eu", "asia"]
    
    # Metadata
    description: Optional[str] = None
    logo_url: Optional[str] = None
    icon_url: Optional[str] = None
    status_page_url: Optional[str] = None
    
    # Admin fields
    created_by: Optional[str] = None
    notes: Optional[str] = None
    last_tested: Optional[datetime] = None
    test_status: Optional[str] = None      # "working", "issues", "down"
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    class Settings:
        name = "game_providers"
        indexes = ["slug", "provider_type", "connection_type", "is_active"]

class ProviderConnection(Document):
    """Track user connections to game providers/platforms"""
    user_id: str                                   # References User.id
    provider_id: str                               # References GameProvider.provider_id
    connection_name: str                           # "RAGAR Production API"
    
    # Connection details
    connection_type: ConnectionType
    credentials: Dict[str, Any] = Field(default_factory=dict)  # Encrypted storage
    endpoint_base: Optional[str] = None
    
    # Status tracking
    is_active: bool = True
    connected_at: datetime = Field(default_factory=datetime.utcnow)  # When user connected
    last_successful_call: Optional[datetime] = None
    last_error: Optional[str] = None
    error_count: int = 0
    
    # Rate limiting
    requests_today: int = 0
    daily_limit: Optional[int] = None
    requests_per_minute: Optional[int] = None
    
    # Environment
    environment: str = "production"                # "development", "staging", "production"
    
    # Admin
    created_by: Optional[str] = None
    notes: Optional[str] = None
    
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    class Settings:
        name = "provider_connections"
        indexes = ["provider_id", "is_active", "environment"]

# Request/Response Models for API
class GameAuthRequest(BaseModel):
    game_id: GameProviderLegacy
    user_id: str

class GameAuthResponse(BaseModel):
    success: bool
    auth_url: Optional[str] = None
    message: str

class UserRegistrationRequest(BaseModel):
    username: str
    email: str
    password: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    preferred_games: List[GameProviderLegacy] = Field(default_factory=list)

class UserLoginRequest(BaseModel):
    email: str
    password: str

class UserUpdateRequest(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    profile: Optional[Profile] = None
    gaming_profile: Optional[GamingProfile] = None
    preferences: Optional[Preferences] = None
    preferred_games: Optional[List[GameProviderLegacy]] = None 