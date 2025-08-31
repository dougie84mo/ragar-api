import asyncio
import logging
from typing import Dict, List, Optional, Any, Tuple
from openai import AsyncOpenAI
from pinecone import Pinecone
import os
from datetime import datetime

from ..config import settings
from ..db.models import KnowledgeBase, GameData, GameProvider

class NeuralGameIndexManager:
    """
    Advanced AI system for gaming knowledge indexing and cross-game learning.
    Manages Pinecone vector databases and OpenAI embeddings for RAGAR's intelligence.
    """
    
    def __init__(self):
        self.pinecone_initialized = False
        self.pinecone_client = None
        self.openai = None
        self.indexes: Dict[str, Any] = {}
        self.is_initialized = False
        
        # Game-specific index configurations for RAGAR's neural network
        self.game_indexes = {
            'DESTINY2': { 
                'index_name': 'ragar-destiny2',
                'dimensions': 1536,
                'metadata': ['game', 'category', 'class', 'activity_type', 'difficulty']
            },
            'POE': { 
                'index_name': 'ragar-poe',
                'dimensions': 1536,
                'metadata': ['game', 'category', 'league', 'skill_type', 'build_archetype']
            },
            'POE2': { 
                'index_name': 'ragar-poe2',
                'dimensions': 1536,
                'metadata': ['game', 'category', 'class', 'skill_type', 'early_access']
            },
            'DIABLO4': { 
                'index_name': 'ragar-diablo4',
                'dimensions': 1536,
                'metadata': ['game', 'category', 'class', 'season', 'paragon_board']
            },
            'DIABLO2': { 
                'index_name': 'ragar-diablo2',
                'dimensions': 1536,
                'metadata': ['game', 'category', 'class', 'runewords', 'classic_mod']
            },
            'WOW': { 
                'index_name': 'ragar-wow',
                'dimensions': 1536,
                'metadata': ['game', 'category', 'class', 'expansion', 'content_type']
            },
            'MINECRAFT': { 
                'index_name': 'ragar-minecraft',
                'dimensions': 1536,
                'metadata': ['game', 'category', 'redstone', 'building', 'mod_type']
            },
            'GENERAL': { 
                'index_name': 'ragar-gaming-general',
                'dimensions': 1536,
                'metadata': ['genre', 'mechanic_type', 'game_similarity', 'meta_pattern']
            }
        }
    
    async def initialize(self) -> bool:
        """Initialize RAGAR's neural gaming intelligence system"""
        try:
            if not settings.pinecone_api_key or not settings.openai_api_key:
                logging.info('🧠 RAGAR Neural-Net: API keys missing - running in fallback mode')
                logging.info('   Add PINECONE_API_KEY and OPENAI_API_KEY to your .env file')
                return False

            # Initialize OpenAI first
            self.openai = AsyncOpenAI(api_key=settings.openai_api_key)
            
            # Test OpenAI connection
            await self.openai.models.list()
            logging.info('🧠 ✅ RAGAR: OpenAI neural connection established')

            # Initialize Pinecone with v3 API
            try:
                self.pinecone_client = Pinecone(
                    api_key=settings.pinecone_api_key
                )

                # Test connection by listing indexes
                self.pinecone_client.list_indexes()
                logging.info(f'🧠 ✅ RAGAR: Pinecone neural network connected')
                self.pinecone_initialized = True
            except Exception as error:
                logging.info(f'🧠 ⚠️ Pinecone initialization failed: {error}')
                logging.info('🧠 ⚠️ RAGAR: Could not connect to Pinecone')
                logging.info('   Check your PINECONE_API_KEY and PINECONE_ENVIRONMENT in .env')
                logging.info('   Neural-Net will operate without vector search capabilities')
                self.pinecone_initialized = False
                return False

            # Initialize all game-specific neural indexes
            await self.initialize_game_indexes()
            
            self.is_initialized = True
            logging.info('🧠 ✅ RAGAR Neural-Net: All gaming indexes initialized')
            return True
            
        except Exception as error:
            logging.error(f'🧠 ❌ RAGAR Neural-Net initialization failed: {error}')
            logging.info('🧠 ⚠️ RAGAR: Continuing in fallback mode without vector search')
            return False

    async def initialize_game_indexes(self):
        """Initialize all game-specific neural indexes"""
        logging.info('🧠 RAGAR: Initializing game-specific neural indexes...')
        
        for game_key, config in self.game_indexes.items():
            try:
                # Try to connect to existing index
                try:
                    if self.pinecone_client:
                        index = self.pinecone_client.Index(config['index_name'])
                        self.indexes[game_key] = index
                        logging.info(f'🧠 ✅ Connected to {game_key} neural index: {config["index_name"]}')
                except Exception:
                    # Index doesn't exist
                    logging.info(f'🧠 ⚠️ Index {config["index_name"]} not found - create it in Pinecone console')
                    logging.info(f'   Dimensions: {config["dimensions"]}, Metric: cosine')
                    
            except Exception as error:
                logging.info(f'🧠 ⚠️ Could not initialize {game_key} index: {error}')

    async def generate_advanced_embedding(self, content: str, game_context: str, metadata_context: Dict[str, Any] = None) -> List[float]:
        """Generate gaming-optimized embeddings using OpenAI"""
        if not self.openai:
            raise Exception('OpenAI not initialized')

        # Enhanced prompt for gaming-specific embeddings
        enhanced_content = self.enhance_content_for_embedding(content, game_context, metadata_context or {})
        
        try:
            response = await self.openai.embeddings.create(
                model='text-embedding-3-small',
                input=enhanced_content
            )
            return response.data[0].embedding
        except Exception as error:
            logging.error(f'🧠 Embedding generation failed: {error}')
            raise error

    def enhance_content_for_embedding(self, content: str, game_context: str, metadata: Dict[str, Any]) -> str:
        """Add gaming context to improve embedding quality"""
        game_info = self.get_game_context_info(game_context)
        mechanic_info = self.extract_game_mechanics(content, metadata)
        
        return f"""
Game Context: {game_info}
Mechanics: {mechanic_info}
Content: {content}
Category: {metadata.get('category', 'general')}
Difficulty: {metadata.get('difficulty', 'unknown')}
"""

    def get_game_context_info(self, game_context: str) -> str:
        """Get contextual information for each game"""
        game_contexts = {
            'DESTINY2': 'Sci-fi looter shooter, MMO elements, raids, PvP, seasonal content, Guardian classes',
            'POE': 'Action RPG, complex skill system, league mechanics, endgame mapping, currency-based economy',
            'POE2': 'Next-gen Action RPG, enhanced graphics, new skill system, spirit gems, early access',
            'DIABLO4': 'Action RPG, open world, seasonal content, paragon boards, nightmare dungeons',
            'DIABLO2': 'Classic Action RPG, runewords, magic find, character builds, item progression',
            'WOW': 'MMORPG, dungeons, raids, PvP, questing, guild systems, expansions',
            'MINECRAFT': 'Sandbox, building, redstone, mods, survival, creative, multiplayer servers',
            'GENERAL': 'Gaming mechanics, meta-analysis, genre patterns, player psychology'
        }
        return game_contexts.get(game_context, 'Unknown game context')

    def extract_game_mechanics(self, content: str, metadata: Dict[str, Any]) -> str:
        """Extract gaming mechanics from content"""
        mechanics = []
        lower_content = content.lower()
        
        # Common gaming mechanics patterns
        mechanic_patterns = {
            'progression': ['level', 'xp', 'experience', 'progress', 'advancement'],
            'combat': ['damage', 'dps', 'attack', 'defense', 'armor', 'weapon'],
            'economy': ['currency', 'trade', 'market', 'price', 'value', 'cost'],
            'social': ['guild', 'party', 'team', 'multiplayer', 'raid', 'group'],
            'exploration': ['map', 'area', 'zone', 'region', 'world', 'dungeon'],
            'customization': ['build', 'skill', 'talent', 'spec', 'class', 'loadout']
        }
        
        for mechanic, patterns in mechanic_patterns.items():
            if any(pattern in lower_content for pattern in patterns):
                mechanics.append(mechanic)
        
        return ', '.join(mechanics) if mechanics else 'general'

    async def add_knowledge_to_neural_net(self, knowledge: Dict[str, Any]) -> Optional[Any]:
        """Add knowledge to RAGAR's neural network"""
        if not self.is_initialized:
            logging.info('🧠 ⚠️ Neural-Net not initialized')
            return None

        try:
            game_index = self.indexes.get(knowledge['game'])
            general_index = self.indexes.get('GENERAL')
            
            # Generate enhanced embedding
            embedding = await self.generate_advanced_embedding(
                knowledge['content'], 
                knowledge['game'], 
                knowledge
            )

            # Prepare metadata
            metadata = {
                'title': knowledge['title'],
                'game': knowledge['game'],
                'category': knowledge.get('category'),
                'source_type': knowledge.get('source_type'),
                'url': knowledge.get('url', ''),
                'last_updated': datetime.now().isoformat(),
                **self.extract_advanced_metadata(knowledge)
            }

            # Store in game-specific index
            if game_index:
                await game_index.upsert([{
                    'id': f"{knowledge['game']}-{int(datetime.now().timestamp())}-{os.urandom(4).hex()}",
                    'values': embedding,
                    'metadata': metadata
                }])
                logging.info(f'🧠 ✅ Added to {knowledge["game"]} neural index: {knowledge["title"]}')

            # Also store in general gaming index for cross-game learning
            if general_index and self.should_add_to_general_index(knowledge):
                general_metadata = {
                    **metadata,
                    'source_game': knowledge['game'],
                    'cross_game_relevance': self.calculate_cross_game_relevance(knowledge)
                }
                
                await general_index.upsert([{
                    'id': f"general-{int(datetime.now().timestamp())}-{os.urandom(4).hex()}",
                    'values': embedding,
                    'metadata': general_metadata
                }])
                logging.info(f'🧠 ✅ Added to general gaming neural index: {knowledge["title"]}')

            # Store in MongoDB for retrieval
            doc = KnowledgeBase(
                **knowledge,
                embedding=embedding,
                neural_metadata=metadata
            )
            await doc.save()

            return doc
            
        except Exception as error:
            logging.error(f'🧠 Neural-Net knowledge addition failed: {error}')
            raise error

    def extract_advanced_metadata(self, knowledge: Dict[str, Any]) -> Dict[str, Any]:
        """Extract advanced metadata for neural indexing"""
        advanced = {}
        content = knowledge['content'].lower()
        
        # Extract difficulty level
        if any(word in content for word in ['beginner', 'starter']):
            advanced['difficulty'] = 'beginner'
        elif any(word in content for word in ['advanced', 'expert']):
            advanced['difficulty'] = 'advanced'
        elif any(word in content for word in ['endgame', 'hardcore']):
            advanced['difficulty'] = 'expert'
        else:
            advanced['difficulty'] = 'intermediate'
        
        # Extract content type
        if any(word in content for word in ['build', 'loadout']):
            advanced['content_type'] = 'build_guide'
        elif any(word in content for word in ['strategy', 'tactic']):
            advanced['content_type'] = 'strategy_guide'
        elif any(word in content for word in ['lore', 'story']):
            advanced['content_type'] = 'lore'
        else:
            advanced['content_type'] = 'general_info'
        
        return advanced

    def should_add_to_general_index(self, knowledge: Dict[str, Any]) -> bool:
        """Determine if knowledge should be added to general gaming index"""
        general_keywords = [
            'strategy', 'meta', 'pattern', 'mechanic', 'theory', 'psychology',
            'optimization', 'efficiency', 'comparison', 'genre', 'design'
        ]
        
        content_lower = knowledge['content'].lower()
        title_lower = knowledge['title'].lower()
        
        return any(keyword in content_lower or keyword in title_lower for keyword in general_keywords)

    def calculate_cross_game_relevance(self, knowledge: Dict[str, Any]) -> float:
        """Calculate how relevant this knowledge is across different games"""
        universal_concepts = [
            'progression', 'optimization', 'meta', 'strategy', 'teamwork',
            'economy', 'balance', 'difficulty', 'engagement', 'mechanics'
        ]
        
        content = knowledge['content'].lower()
        relevance_score = sum(1 for concept in universal_concepts if concept in content)
        
        return min(relevance_score / len(universal_concepts), 1.0)

    async def search_neural_net(self, query: str, game_context: str, options: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """Search RAGAR's neural network for relevant gaming knowledge"""
        if options is None:
            options = {}
        
        limit = options.get('limit', 5)
        include_general = options.get('include_general', True)
        similarity_threshold = options.get('similarity_threshold', 0.7)
        
        if not self.is_initialized:
            logging.info('🧠 ⚠️ Neural search unavailable')
            return []

        try:
            query_embedding = await self.generate_advanced_embedding(query, game_context)
            results = []

            # Search game-specific index
            game_index = self.indexes.get(game_context)
            if game_index:
                game_results = await game_index.query(
                    vector=query_embedding,
                    top_k=limit,
                    include_metadata=True,
                    filter={'game': game_context}
                )
                results.extend(game_results.matches)

            # Search general gaming index for cross-game insights
            if include_general:
                general_index = self.indexes.get('GENERAL')
                if general_index:
                    general_results = await general_index.query(
                        vector=query_embedding,
                        top_k=limit // 2,
                        include_metadata=True
                    )
                    results.extend(general_results.matches)

            # Sort by relevance and filter by threshold
            filtered_results = [
                match for match in results 
                if match.score >= similarity_threshold
            ]
            
            sorted_results = sorted(filtered_results, key=lambda x: x.score, reverse=True)[:limit]
            
            return [
                {
                    'title': match.metadata.get('title'),
                    'relevance_score': match.score,
                    'content_type': match.metadata.get('category'),
                    'game': match.metadata.get('game'),
                    'cross_game_relevance': match.metadata.get('cross_game_relevance', 0),
                    'url': match.metadata.get('url'),
                    'last_updated': match.metadata.get('last_updated')
                }
                for match in sorted_results
            ]
            
        except Exception as error:
            logging.error(f'🧠 Neural search failed: {error}')
            return []

    async def train_on_game_similarities(self):
        """Future: Implement cross-game learning algorithms"""
        logging.info('🧠 🚀 Training on game similarities - Coming Soon!')

    def get_status(self) -> Dict[str, Any]:
        """Get status of RAGAR's neural gaming intelligence"""
        return {
            'initialized': self.is_initialized,
            'active_indexes': list(self.indexes.keys()),
            'total_indexes': len(self.game_indexes)
        }

# Export singleton instance - RAGAR's neural brain
neural_index_manager = NeuralGameIndexManager() 