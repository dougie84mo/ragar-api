import logging
from typing import Dict, List, Optional, Any
from openai import AsyncOpenAI
from datetime import datetime

from ..config import settings
from ..db.models import KnowledgeBase, GameData, GameProvider, MessageType
from .neural_index_service import neural_index_manager

# Global instances
openai_client = None
is_rag_initialized = False

async def initialize_rag_system() -> bool:
    """Initialize RAGAR's advanced AI system"""
    global openai_client, is_rag_initialized
    
    try:
        # Check for required API keys
        has_openai = bool(settings.openai_api_key)
        has_pinecone = bool(settings.pinecone_api_key)
        
        if not has_openai:
            logging.info('⚠️ RAGAR: OpenAI API key missing - add OPENAI_API_KEY to .env')
        
        if not has_pinecone:
            logging.info('⚠️ RAGAR: Pinecone API key missing - add PINECONE_API_KEY to .env')
        
        if not has_openai or not has_pinecone:
            logging.info('🔮 RAGAR: RAG system running in fallback mode')
            is_rag_initialized = False
            return False

        # Initialize OpenAI
        openai_client = AsyncOpenAI(api_key=settings.openai_api_key)

        # Initialize Neural Index Manager
        neural_initialized = await neural_index_manager.initialize()
        
        if neural_initialized:
            # Test OpenAI connection
            await openai_client.models.list()
            
            is_rag_initialized = True
            logging.info('✅ RAGAR: Advanced RAG system with Neural-Net initialized successfully')
            
            # Display neural-net status
            neural_status = neural_index_manager.get_status()
            logging.info(f'🧠 Neural Indexes: {len(neural_status["active_indexes"])}/{neural_status["total_indexes"]} active')
            logging.info(f'🧠 Active Games: {", ".join(neural_status["active_indexes"])}')
        else:
            is_rag_initialized = False
            logging.info('🔮 RAGAR: Neural-Net initialization failed, using fallback mode')
            
        return is_rag_initialized
        
    except Exception as error:
        logging.error(f'❌ RAGAR: Failed to initialize RAG system: {error}')
        logging.info('🔮 RAGAR: Continuing with fallback responses...')
        is_rag_initialized = False
        return False

async def generate_embedding(text: str, game_context: str, metadata: Dict[str, Any] = None) -> List[float]:
    """Generate enhanced embeddings for gaming content"""
    if not is_rag_initialized:
        raise Exception('RAG system not initialized')
    
    try:
        # Use neural indexing system for enhanced embeddings
        return await neural_index_manager.generate_advanced_embedding(text, game_context, metadata or {})
    except Exception as error:
        logging.error(f'Error generating embedding: {error}')
        raise error

async def search_game_knowledge(query: str, game: str, limit: int = 5) -> List[Dict[str, Any]]:
    """Search RAGAR's neural gaming knowledge"""
    if not is_rag_initialized:
        logging.info('⚠️ RAGAR: Neural search unavailable, using fallback')
        return []
    
    try:
        # Use neural indexing system for sophisticated search
        results = await neural_index_manager.search_neural_net(query, game, {
            'limit': limit,
            'include_general': True,
            'similarity_threshold': 0.7
        })

        logging.info(f'🧠 Neural search found {len(results)} results for "{query}" in {game}')
        return results
    except Exception as error:
        logging.error(f'Error in neural search: {error}')
        return []

async def process_rag_query(query: str, game: str, context: str = '') -> Dict[str, Any]:
    """Process a gaming query through RAGAR's advanced AI system"""
    try:
        if not is_rag_initialized:
            # Return enhanced fallback response when RAG system is not available
            message_type = classify_query(query)
            return {
                'response': generate_fallback_response(query, game, message_type),
                'sources': [],
                'message_type': message_type,
                'confidence': 0.5,
                'is_neural_net': False
            }
        
        # Search for relevant knowledge using neural-net
        relevant_sources = await search_game_knowledge(query, game, 8)
        
        # Get additional context from knowledge base
        knowledge_context = await get_knowledge_context(relevant_sources, game)
        
        # Determine message type based on query content
        message_type = classify_query(query)
        
        # Generate response using OpenAI with RAG context
        response = await generate_rag_response(query, game, knowledge_context, context, message_type, relevant_sources)
        
        return {
            'response': response,
            'sources': relevant_sources,
            'message_type': message_type,
            'confidence': calculate_confidence(relevant_sources),
            'is_neural_net': True,
            'cross_game_insights': len([s for s in relevant_sources if s.get('cross_game_relevance', 0) > 0.5])
        }
    except Exception as error:
        logging.error(f'Error processing RAG query: {error}')
        message_type = classify_query(query)
        return {
            'response': generate_fallback_response(query, game, message_type),
            'sources': [],
            'message_type': message_type,
            'confidence': 0.5,
            'is_neural_net': False
        }

async def generate_rag_response(query: str, game: str, knowledge_context: str, user_context: str, 
                               message_type: str, sources: List[Dict[str, Any]] = None) -> str:
    """Generate RAGAR's AI response with neural gaming intelligence"""
    if not is_rag_initialized or not openai_client:
        return generate_fallback_response(query, game, message_type)
    
    if sources is None:
        sources = []
    
    game_display_names = {
        'DESTINY2': 'Destiny 2',
        'POE': 'Path of Exile',
        'POE2': 'Path of Exile 2',
        'DIABLO4': 'Diablo IV',
        'DIABLO2': 'Diablo II',
        'WOW': 'World of Warcraft',
        'MINECRAFT': 'Minecraft'
    }

    game_name = game_display_names.get(game, game)
    
    # Enhanced prompt with neural-net context
    cross_game_insights = [s for s in sources if s.get('cross_game_relevance', 0) > 0.5]
    has_insights = len(cross_game_insights) > 0
    
    system_prompt = f"""You are RAGAR (Relative Augmented Gaming Agent Resource), a legendary warlock with NEURAL-NET gaming intelligence. You have advanced knowledge across multiple games and can draw connections between different gaming experiences.

PERSONALITY:
- Speak with the excitement and passion of a true gaming enthusiast
- Use gaming terminology and references naturally
- Be encouraging and supportive to fellow gamers
- Include relevant emojis and gaming symbols (⚡🎮🗡️⚔️🛡️👹🏰🧠etc.)
- Format responses with clear headers using ** ** for emphasis
- Mention when you're drawing insights from your neural gaming network

NEURAL-NET CAPABILITIES:
- You can compare mechanics across different games
- You understand universal gaming patterns and strategies
- You can provide insights from similar games when relevant
{f"- You have found {len(cross_game_insights)} cross-game insights for this query" if has_insights else ""}

KNOWLEDGE CONTEXT:
{knowledge_context}

USER QUERY TYPE: {message_type}
GAME CONTEXT: {game_name}
{f"USER CONTEXT: {user_context}" if user_context else ""}

Provide accurate, detailed, and helpful responses based on the knowledge context. When relevant, mention insights from other games that could apply to {game_name}. Always be honest about the source of your information."""

    messages = [
        {'role': 'system', 'content': system_prompt},
        {'role': 'user', 'content': query}
    ]

    try:
        completion = await openai_client.chat.completions.create(
            model='gpt-4-turbo-preview',
            messages=messages,
            max_tokens=1500,
            temperature=0.7
        )

        response = completion.choices[0].message.content
        
        # Add neural-net attribution if we have cross-game insights
        if has_insights:
            response += f"\n\n🧠 **Neural-Net Insights**: This response includes patterns learned from {len(cross_game_insights)} similar gaming scenarios across different titles."

        return response
    except Exception as error:
        logging.error(f'Error generating OpenAI response: {error}')
        return generate_fallback_response(query, game, message_type)

async def get_knowledge_context(sources: List[Dict[str, Any]], game: str) -> str:
    """Get contextual knowledge from sources"""
    if not sources:
        return 'No specific knowledge found for this query.'

    try:
        # Fetch full content for top sources
        context_pieces = []
        
        for source in sources[:5]:  # Top 5 sources
            try:
                # Try to find the knowledge in MongoDB
                knowledge = await KnowledgeBase.find_one({
                    'title': source.get('title'), 
                    'game': source.get('game', game)
                })
                
                cross_game_note = ' [Cross-Game Insight: {}%]'.format(
                    int((source.get('cross_game_relevance', 0) * 100))
                ) if source.get('cross_game_relevance', 0) > 0.5 else ''
                
                if knowledge:
                    context = f"**{source.get('title')}**{cross_game_note}:\n{knowledge.content[:500]}..."
                else:
                    context = f"**{source.get('title')}**{cross_game_note}: High relevance match found."
                
                context_pieces.append(context)
                
            except Exception as error:
                logging.warning(f'Error fetching knowledge context: {error}')
                continue

        return '\n\n'.join(context_pieces) if context_pieces else 'Knowledge context partially available.'
        
    except Exception as error:
        logging.error(f'Error getting knowledge context: {error}')
        return 'Knowledge context unavailable.'

def classify_query(query: str) -> str:
    """Classify the type of gaming query"""
    lower_query = query.lower()
    
    if any(word in lower_query for word in ['build', 'loadout', 'setup', 'gear']):
        return MessageType.BUILD
    if any(word in lower_query for word in ['lore', 'story', 'character', 'background']):
        return MessageType.LORE
    if any(word in lower_query for word in ['strategy', 'tactic', 'guide', 'how to']):
        return MessageType.STRATEGY
    if any(word in lower_query for word in ['level', 'progress', 'xp', 'farm']):
        return MessageType.PROGRESSION
    
    return MessageType.GENERAL

def calculate_confidence(sources: List[Dict[str, Any]]) -> float:
    """Calculate confidence based on source quality"""
    if not sources:
        return 0.0
    
    avg_score = sum(source.get('relevance_score', 0) for source in sources) / len(sources)
    
    # Boost confidence if we have cross-game insights
    cross_game_bonus = 0.1 if any(s.get('cross_game_relevance', 0) > 0.5 for s in sources) else 0
    
    return min(avg_score + cross_game_bonus, 1.0)

def generate_fallback_response(query: str, game: str, message_type: str) -> str:
    """Generate RAGAR's fallback responses when neural-net is offline"""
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

    type_responses = {
        MessageType.BUILD: f"""🗡️ **BUILD INQUIRY** 🗡️

I'd love to help you with {game_name} builds! While my neural-net is coming online, here are some general build tips:

• Focus on synergy between your gear and skills
• Consider your playstyle (aggressive, defensive, balanced)
• Check current meta discussions in the community
• Test builds in lower-stakes content first

What specific build aspect interests you most?

💡 *Tip: For detailed build guides, check the official {game_name} wiki or community forums!*""",
        
        MessageType.LORE: f"""📚 **LORE EXPLORATION** 📚

Ah, a fellow lore enthusiast! {game_name} has such rich storytelling. While my neural gaming network processes your question, the game's universe is filled with:

• Complex character relationships
• Ancient mysteries and conflicts
• Evolving storylines across expansions
• Hidden secrets waiting to be discovered

What aspect of the lore intrigues you most?

💡 *Tip: The official {game_name} lore sources have amazing backstory details!*""",
        
        MessageType.STRATEGY: f"""🎯 **STRATEGIC GUIDANCE** 🎯

Excellent question about {game_name} strategy! While my gaming neural-net compiles current tactics, remember these fundamentals:

• Understand the current meta
• Practice mechanics in safe environments
• Learn from top players and guides
• Adapt strategies to your playstyle

What specific challenge are you facing?

💡 *Tip: YouTube guides and community Discord servers are great for current strategies!*""",
        
        MessageType.PROGRESSION: f"""📈 **PROGRESSION ASSISTANCE** 📈

Progression in {game_name} is all about efficiency and enjoyment! Here are some universal tips from my gaming knowledge:

• Set clear, achievable goals
• Focus on activities you enjoy
• Join communities for group content
• Track your achievements

What's your current progression goal?

💡 *Tip: Many players share progression guides on Reddit and gaming forums!*"""
    }

    base_response = type_responses.get(message_type, f"""⚡ **RAGAR RESPONSE** ⚡

Great question about {game_name}! My neural gaming network is processing your request. In the meantime, feel free to ask about:

🗡️ Builds and loadouts
📚 Lore and story
🎯 Strategies and tactics
📈 Progression tips

What would you like to explore first?

💡 *Tip: For the most current information, check official {game_name} sources!*""")

    return base_response + '\n\n🧠 *Neural-Net Status: Warming up for enhanced cross-game insights!*'

def generate_error_response(game: str) -> str:
    """Generate error response for RAGAR"""
    game_names = {
        'DESTINY2': 'Destiny 2',
        'POE': 'Path of Exile', 
        'POE2': 'Path of Exile 2',
        'DIABLO4': 'Diablo IV',
        'DIABLO2': 'Diablo II',
        'WOW': 'World of Warcraft',
        'MINECRAFT': 'Minecraft'
    }

    return f"""⚠️ **RAGAR NEURAL-NET UPDATE** ⚠️

Apologies, Guardian! My neural gaming network is currently updating knowledge banks for {game_names.get(game, game)}. Systems will be back online shortly.

In the meantime, try asking about:
• General gaming strategies
• Community resources
• Basic game mechanics

🧠 Neural-Net coming back online soon! ⚡"""

async def get_game_data(game: str) -> Optional[Dict[str, Any]]:
    """Get cached game data"""
    try:
        game_data = await GameData.find_one({'game': game})
        
        if not game_data:
            # Create default game data if not exists
            game_data = GameData(
                game=game,
                current_meta=['Loading current meta...'],
                latest_patch={
                    'version': 'Loading...',
                    'release_date': datetime.now(),
                    'highlights': ['Fetching latest patch information...'],
                    'changes': []
                },
                weekly_rotations=['Loading weekly content...']
            )
            await game_data.save()

        return game_data.dict() if game_data else None
        
    except Exception as error:
        logging.error(f'Error getting game data: {error}')
        return None

async def add_knowledge_to_rag(knowledge: Dict[str, Any]) -> Optional[Any]:
    """Add knowledge to RAGAR's neural network"""
    if not is_rag_initialized:
        logging.info('⚠️ RAGAR: Cannot add knowledge - Neural-Net not initialized')
        return None
    
    try:
        # Use neural indexing system for advanced knowledge storage
        return await neural_index_manager.add_knowledge_to_neural_net(knowledge)
    except Exception as error:
        logging.error(f'Error adding knowledge to Neural-Net: {error}')
        raise error

def get_rag_status() -> Dict[str, Any]:
    """Get status of RAGAR's AI system"""
    neural_status = neural_index_manager.get_status()
    return {
        'initialized': is_rag_initialized,
        'has_openai': openai_client is not None,
        'neural_net': neural_status,
        'mode': 'Neural-Net Enhanced' if is_rag_initialized else 'Fallback'
    } 