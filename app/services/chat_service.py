import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
from bson import ObjectId

from ..db.models import ChatSession, Message, User, GameProvider, MessageType, MessageRole
from .rag_service import process_rag_query

async def get_chat_sessions(user_id: str, limit: int = 10) -> List[Dict[str, Any]]:
    """Get user's chat sessions"""
    try:
        sessions = await ChatSession.find(
            ChatSession.user_id == user_id
        ).sort(-ChatSession.last_activity).limit(limit).to_list()

        # Convert to dict and populate user info
        sessions_dict = []
        for session in sessions:
            session_dict = session.dict()
            # Try to get user info
            try:
                user = await User.find_one(User.id == ObjectId(user_id))
                if user:
                    session_dict['user'] = {
                        'username': user.username,
                        'display_name': user.profile.display_name or user.username
                    }
            except Exception:
                session_dict['user'] = {'username': 'Unknown', 'display_name': 'Unknown'}
            
            sessions_dict.append(session_dict)

        return sessions_dict
    except Exception as error:
        logging.error(f'Error getting chat sessions: {error}')
        return []

async def get_chat_session_by_id(session_id: str, user_id: str) -> Optional[Dict[str, Any]]:
    """Get specific chat session by ID"""
    try:
        session = await ChatSession.find_one(
            ChatSession.id == ObjectId(session_id),
            ChatSession.user_id == user_id
        )

        if not session:
            return None

        session_dict = session.dict()
        
        # Populate user info
        try:
            user = await User.find_one(User.id == ObjectId(user_id))
            if user:
                session_dict['user'] = {
                    'username': user.username,
                    'display_name': user.profile.display_name or user.username
                }
        except Exception:
            session_dict['user'] = {'username': 'Unknown', 'display_name': 'Unknown'}

        return session_dict
    except Exception as error:
        logging.error(f'Error getting chat session: {error}')
        return None

async def create_chat_session(user_id: str, game: str) -> Optional[Dict[str, Any]]:
    """Create a new RAGAR chat session"""
    try:
        # Create welcome message
        welcome_message = Message(
            content=generate_welcome_message(game),
            role=MessageRole.ASSISTANT,
            message_type=MessageType.GENERAL,
            game_context=game,
            rag_sources=[],
            timestamp=datetime.now()
        )

        session = ChatSession(
            user_id=user_id,
            game=game,
            messages=[welcome_message],
            started_at=datetime.now(),
            last_activity=datetime.now()
        )

        await session.save()
        
        # Get the populated session
        populated_session = await get_chat_session_by_id(str(session.id), user_id)

        logging.info(f'✅ RAGAR: New chat session created for {game}')
        return populated_session
        
    except Exception as error:
        logging.error(f'Error creating chat session: {error}')
        raise error

async def add_message(session_id: str, user_id: str, content: str, message_type: str = MessageType.GENERAL) -> Optional[Dict[str, Any]]:
    """Add message to chat session and get RAGAR's response"""
    try:
        session = await ChatSession.find_one(
            ChatSession.id == ObjectId(session_id),
            ChatSession.user_id == user_id
        )

        if not session:
            raise Exception('Chat session not found')

        # Add user message
        user_message = Message(
            content=content,
            role=MessageRole.USER,
            message_type=message_type,
            game_context=session.game,
            user_id=user_id,
            rag_sources=[],
            timestamp=datetime.now()
        )

        session.messages.append(user_message)
        session.last_activity = datetime.now()
        await session.save()

        # Generate AI response using RAG
        rag_response = await process_rag_query(
            content, 
            session.game, 
            get_context_from_messages(session.messages)
        )

        # Add AI response message
        ai_message = Message(
            content=rag_response['response'],
            role=MessageRole.ASSISTANT,
            message_type=rag_response['message_type'],
            game_context=session.game,
            rag_sources=rag_response.get('sources', []),
            timestamp=datetime.now()
        )

        session.messages.append(ai_message)
        session.last_activity = datetime.now()
        await session.save()

        logging.info(f'✅ RAGAR: Message processed for session {session_id}')
        return ai_message.dict()
        
    except Exception as error:
        logging.error(f'Error adding message: {error}')
        raise error

async def delete_message(session_id: str, message_index: int, user_id: str) -> bool:
    """Delete a message from chat session"""
    try:
        session = await ChatSession.find_one(
            ChatSession.id == ObjectId(session_id),
            ChatSession.user_id == user_id
        )

        if not session:
            raise Exception('Chat session not found')

        if 0 <= message_index < len(session.messages):
            session.messages.pop(message_index)
            session.last_activity = datetime.now()
            await session.save()

            logging.info(f'✅ RAGAR: Message deleted from session {session_id}')
            return True
        else:
            raise Exception('Invalid message index')
            
    except Exception as error:
        logging.error(f'Error deleting message: {error}')
        raise error

async def get_chat_stats(user_id: str) -> Optional[Dict[str, Any]]:
    """Get user's chat statistics"""
    try:
        # Get all user sessions
        sessions = await ChatSession.find(ChatSession.user_id == user_id).to_list()
        
        if not sessions:
            return {
                'total_sessions': 0,
                'total_messages': 0,
                'avg_messages_per_session': 0,
                'last_activity': None,
                'game_breakdown': []
            }

        total_sessions = len(sessions)
        total_messages = sum(len(session.messages) for session in sessions)
        avg_messages = total_messages / total_sessions if total_sessions > 0 else 0
        last_activity = max(session.last_activity for session in sessions)

        # Game breakdown
        game_stats = {}
        for session in sessions:
            game = session.game
            if game not in game_stats:
                game_stats[game] = {'session_count': 0, 'message_count': 0}
            game_stats[game]['session_count'] += 1
            game_stats[game]['message_count'] += len(session.messages)

        game_breakdown = [
            {'game': game, **stats} 
            for game, stats in sorted(game_stats.items(), key=lambda x: x[1]['session_count'], reverse=True)
        ]

        return {
            'total_sessions': total_sessions,
            'total_messages': total_messages,
            'avg_messages_per_session': avg_messages,
            'last_activity': last_activity,
            'game_breakdown': game_breakdown
        }
        
    except Exception as error:
        logging.error(f'Error getting chat stats: {error}')
        return None

async def search_chat_history(user_id: str, query: str, game: Optional[str] = None, limit: int = 10) -> List[Dict[str, Any]]:
    """Search through user's chat history"""
    try:
        # Build search criteria
        search_criteria = [ChatSession.user_id == user_id]
        if game:
            search_criteria.append(ChatSession.game == game)

        sessions = await ChatSession.find(*search_criteria).to_list()
        
        results = []
        query_lower = query.lower()
        
        for session in sessions:
            for i, message in enumerate(session.messages):
                if query_lower in message.content.lower():
                    results.append({
                        'session_id': str(session.id),
                        'game': session.game,
                        'message': message.dict(),
                        'session_started': session.started_at,
                        'message_index': i
                    })
                    
                    if len(results) >= limit:
                        break
            
            if len(results) >= limit:
                break

        # Sort by timestamp (newest first)
        results.sort(key=lambda x: x['message']['timestamp'], reverse=True)
        return results[:limit]
        
    except Exception as error:
        logging.error(f'Error searching chat history: {error}')
        return []

async def export_chat_session(session_id: str, user_id: str) -> Optional[Dict[str, Any]]:
    """Export chat session data"""
    try:
        session = await ChatSession.find_one(
            ChatSession.id == ObjectId(session_id),
            ChatSession.user_id == user_id
        )

        if not session:
            raise Exception('Chat session not found')

        # Get user info
        user = await User.find_one(User.id == ObjectId(user_id))
        username = user.username if user else 'Unknown'

        export_data = {
            'session_id': str(session.id),
            'game': session.game,
            'user': username,
            'started_at': session.started_at,
            'last_activity': session.last_activity,
            'message_count': len(session.messages),
            'messages': [
                {
                    'role': msg.role,
                    'content': msg.content,
                    'message_type': msg.message_type,
                    'timestamp': msg.timestamp,
                    'sources': [
                        {
                            'title': source.title,
                            'relevance_score': source.relevance_score
                        }
                        for source in msg.rag_sources
                    ] if msg.rag_sources else []
                }
                for msg in session.messages
            ]
        }

        return export_data
        
    except Exception as error:
        logging.error(f'Error exporting chat session: {error}')
        raise error

def generate_welcome_message(game: str) -> str:
    """Generate RAGAR's personalized welcome message for each game"""
    game_names = {
        'DESTINY2': 'Destiny 2',
        'POE': 'Path of Exile',
        'POE2': 'Path of Exile 2',
        'DIABLO4': 'Diablo IV',
        'DIABLO2': 'Diablo II',
        'WOW': 'World of Warcraft',
        'MINECRAFT': 'Minecraft'
    }

    game_name = game_names.get(game, game)

    welcome_messages = {
        'DESTINY2': f"""⚡ **RAGAR ONLINE - GUARDIAN PROTOCOL ACTIVATED** ⚡

🚀 Welcome to your {game_name} command center, Guardian! I'm RAGAR, your legendary AI companion ready to guide you through the solar system.

**I can help with:**
🗡️ **Optimal Loadouts** - Best weapons and armor for any activity
🎯 **Raid Strategies** - Mechanics and roles for all encounters  
📈 **Power Leveling** - Efficient progression paths
⚡ **Seasonal Content** - Current activities and rewards
🏆 **Grandmaster Tips** - Conquer the hardest content

Eyes up, Guardian! What would you like to tackle first?""",
        
        'POE': f"""⚡ **RAGAR ONLINE - EXILE PROTOCOL ACTIVATED** ⚡

⚔️ Greetings, Exile! Welcome to your {game_name} sanctuary. I'm RAGAR, here to guide you through the dark and dangerous world of Wraeclast.

**I can help with:**
🗡️ **Build Planning** - League starters and endgame powerhouses
💎 **Currency Strategy** - Efficient farming and trading
🌍 **Atlas Progression** - Map strategies and boss guides
🔮 **Skill Gems** - Optimal support combinations
📊 **League Mechanics** - Current and past league content

Welcome to Wraeclast, Exile. What knowledge do you seek?""",
        
        'DIABLO4': f"""⚡ **RAGAR ONLINE - NEPHALEM PROTOCOL ACTIVATED** ⚡

👹 Welcome, Nephalem! I'm RAGAR, your infernal guide through the world of {game_name}. Together we'll conquer the forces of Hell!

**I can help with:**
🗡️ **Class Builds** - Optimized setups for all classes
🏔️ **Nightmare Dungeons** - Tier strategies and key management
👹 **Boss Encounters** - Mechanics and optimal strategies
📈 **Season Journey** - Efficient completion guides
⚔️ **PvP Combat** - Builds and tactics for player battles

The eternal conflict awaits. What aspect of your journey shall we discuss?""",
        
        'WOW': f"""⚡ **RAGAR ONLINE - AZEROTH PROTOCOL ACTIVATED** ⚡

🏰 For the Horde! For the Alliance! Welcome to your {game_name} war room, Champion! I'm RAGAR, ready to help you dominate Azeroth.

**I can help with:**
🗡️ **Class Optimization** - Specs, rotations, and gear
🏰 **Mythic+ Dungeons** - Routes and seasonal affixes
⚔️ **Raid Encounters** - Strategies for all difficulties
🎯 **PvP Tactics** - Arena and battleground mastery
📈 **Character Progression** - Efficient leveling and gearing

Lok'tar ogar! What adventure calls to you today?""",

        'MINECRAFT': f"""⚡ **RAGAR ONLINE - CRAFTER PROTOCOL ACTIVATED** ⚡

🏗️ Welcome, Builder! I'm RAGAR, your creative companion in the infinite world of {game_name}. Let's craft something amazing!

**I can help with:**
🏗️ **Building Techniques** - From starter houses to massive structures
⚡ **Redstone Contraptions** - Automation and complex machinery
🗺️ **World Exploration** - Biomes, structures, and rare finds
🔮 **Enchanting & Brewing** - Optimal setups and combinations
📦 **Mod Recommendations** - Enhance your gameplay experience

Ready to build your dreams? What project shall we tackle?"""
    }

    return welcome_messages.get(game, f"""⚡ **RAGAR ONLINE** ⚡

Welcome, fellow gamer! I'm RAGAR, your AI gaming companion for {game_name}. Ready to dive into some epic gaming adventures?

Ask me anything about builds, strategies, lore, or mechanics!""")

def get_context_from_messages(messages: List[Message]) -> str:
    """Get context from recent messages for better AI responses"""
    if not messages:
        return ""
    
    # Get last 5 messages for context
    recent_messages = messages[-5:]
    context_parts = []
    
    for msg in recent_messages:
        role = "User" if msg.role == MessageRole.USER else "RAGAR"
        content_preview = msg.content[:200] + "..." if len(msg.content) > 200 else msg.content
        context_parts.append(f"{role}: {content_preview}")
    
    return "\n".join(context_parts) 