"""
ChromaDB Memory Tool for Frappe Copilot

This tool provides persistent memory operations using ChromaDB with local vector embeddings
via sentence-transformers. Replaces the MongoDB-based memory system.

Features:
- Local vector embeddings (sentence-transformers)
- Semantic similarity search
- Namespace-based isolation (per user)
- No cloud dependencies
- Actions: record, retrieve, list, get, delete
"""

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from strands import tool
import time
import uuid
from datetime import datetime, timezone
from typing import Dict, Optional, List, Any
import os
import logging

logger = logging.getLogger(__name__)

# Configuration
DEFAULT_EMBEDDING_MODEL = 'all-MiniLM-L6-v2'  # 384 dimensions, fast and accurate
DEFAULT_CHROMA_PATH = "/home/frappe/frappe-bench/apps/copilot/chroma_db"
DEFAULT_COLLECTION_NAME = "memories"

# Initialize ChromaDB client and embedding model (singleton pattern)
_chroma_client = None
_embedding_model = None


def get_chroma_client():
    """Get or create ChromaDB persistent client"""
    global _chroma_client
    if _chroma_client is None:
        # Ensure directory exists
        os.makedirs(DEFAULT_CHROMA_PATH, exist_ok=True)
        _chroma_client = chromadb.PersistentClient(path=DEFAULT_CHROMA_PATH)
        logger.info(f"ChromaDB client initialized at {DEFAULT_CHROMA_PATH}")
    return _chroma_client


def get_embedding_model():
    """Get or create sentence transformer model"""
    global _embedding_model
    if _embedding_model is None:
        _embedding_model = SentenceTransformer(DEFAULT_EMBEDDING_MODEL)
        logger.info(f"Embedding model loaded: {DEFAULT_EMBEDDING_MODEL}")
    return _embedding_model


def _generate_memory_id() -> str:
    """Generate unique memory ID"""
    timestamp = int(time.time() * 1000)
    unique_id = str(uuid.uuid4())[:8]
    return f"mem_{timestamp}_{unique_id}"


def _record_memory(
    namespace: str,
    content: str,
    metadata: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Record a new memory with vector embedding
    
    Args:
        namespace: User/namespace identifier for isolation
        content: Text content to store
        metadata: Optional additional metadata
        
    Returns:
        Dict with status and memory_id
    """
    try:
        client = get_chroma_client()
        model = get_embedding_model()
        
        # Get or create collection
        collection = client.get_or_create_collection(
            name=DEFAULT_COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"}
        )
        
        # Generate memory ID and embedding
        memory_id = _generate_memory_id()
        embedding = model.encode(content).tolist()
        
        # Prepare metadata
        memory_metadata = {
            "namespace": namespace,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "content_length": len(content)
        }
        if metadata:
            memory_metadata.update(metadata)
        
        # Store in ChromaDB
        collection.add(
            ids=[memory_id],
            embeddings=[embedding],
            documents=[content],
            metadatas=[memory_metadata]
        )
        
        logger.info(f"Memory recorded: {memory_id} for namespace {namespace}")
        
        return {
            "status": "success",
            "content": [{
                "text": f"Memory stored successfully with ID: {memory_id}"
            }],
            "memory_id": memory_id
        }
        
    except Exception as e:
        logger.error(f"Error recording memory: {e}", exc_info=True)
        return {
            "status": "error",
            "content": [{
                "text": f"Failed to record memory: {str(e)}"
            }]
        }


def _retrieve_memories(
    namespace: str,
    query: str,
    max_results: int = 10,
    min_similarity: float = 0.0
) -> Dict[str, Any]:
    """
    Retrieve memories using semantic search
    
    Args:
        namespace: User/namespace identifier for isolation
        query: Search query text
        max_results: Maximum number of results to return
        min_similarity: Minimum similarity threshold (0-1, lower is more similar)
        
    Returns:
        Dict with status and list of memories
    """
    try:
        client = get_chroma_client()
        model = get_embedding_model()
        
        # Get collection
        collection = client.get_or_create_collection(
            name=DEFAULT_COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"}
        )
        
        # Generate query embedding
        query_embedding = model.encode(query).tolist()
        
        # Search with namespace filter
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=max_results,
            where={"namespace": namespace}
        )
        
        # Format results
        memories = []
        if results['ids'] and len(results['ids'][0]) > 0:
            for i in range(len(results['ids'][0])):
                # ChromaDB returns distance (lower is better)
                # For cosine similarity: similarity = 1 - distance
                distance = results['distances'][0][i]
                
                # Apply similarity threshold
                if distance <= (1 - min_similarity):
                    memory = {
                        "memory_id": results['ids'][0][i],
                        "content": results['documents'][0][i],
                        "metadata": results['metadatas'][0][i],
                        "similarity_score": 1 - distance,  # Convert to similarity
                        "distance": distance
                    }
                    memories.append(memory)
        
        logger.info(f"Retrieved {len(memories)} memories for namespace {namespace}")
        
        return {
            "status": "success",
            "content": [{
                "json": {
                    "memories": memories,
                    "total": len(memories),
                    "query": query
                }
            }]
        }
        
    except Exception as e:
        logger.error(f"Error retrieving memories: {e}", exc_info=True)
        return {
            "status": "error",
            "content": [{
                "text": f"Failed to retrieve memories: {str(e)}"
            }]
        }


def _list_memories(
    namespace: str,
    max_results: int = 20,
    offset: int = 0
) -> Dict[str, Any]:
    """
    List all memories for a namespace
    
    Args:
        namespace: User/namespace identifier for isolation
        max_results: Maximum number of results to return
        offset: Offset for pagination
        
    Returns:
        Dict with status and list of memories
    """
    try:
        client = get_chroma_client()
        
        # Get collection
        collection = client.get_or_create_collection(
            name=DEFAULT_COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"}
        )
        
        # Get all memories for namespace
        results = collection.get(
            where={"namespace": namespace},
            limit=max_results,
            offset=offset
        )
        
        # Format results
        memories = []
        if results['ids']:
            for i in range(len(results['ids'])):
                memory = {
                    "memory_id": results['ids'][i],
                    "content": results['documents'][i],
                    "metadata": results['metadatas'][i]
                }
                memories.append(memory)
        
        logger.info(f"Listed {len(memories)} memories for namespace {namespace}")
        
        return {
            "status": "success",
            "content": [{
                "json": {
                    "memories": memories,
                    "total": len(memories),
                    "offset": offset
                }
            }]
        }
        
    except Exception as e:
        logger.error(f"Error listing memories: {e}", exc_info=True)
        return {
            "status": "error",
            "content": [{
                "text": f"Failed to list memories: {str(e)}"
            }]
        }


def _get_memory(
    namespace: str,
    memory_id: str
) -> Dict[str, Any]:
    """
    Get a specific memory by ID
    
    Args:
        namespace: User/namespace identifier for isolation
        memory_id: ID of the memory to retrieve
        
    Returns:
        Dict with status and memory data
    """
    try:
        client = get_chroma_client()
        
        # Get collection
        collection = client.get_or_create_collection(
            name=DEFAULT_COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"}
        )
        
        # Get memory by ID with namespace filter
        results = collection.get(
            ids=[memory_id],
            where={"namespace": namespace}
        )
        
        if not results['ids'] or len(results['ids']) == 0:
            return {
                "status": "error",
                "content": [{
                    "text": f"Memory not found: {memory_id}"
                }]
            }
        
        memory = {
            "memory_id": results['ids'][0],
            "content": results['documents'][0],
            "metadata": results['metadatas'][0]
        }
        
        logger.info(f"Retrieved memory {memory_id} for namespace {namespace}")
        
        return {
            "status": "success",
            "content": [{
                "json": memory
            }]
        }
        
    except Exception as e:
        logger.error(f"Error getting memory: {e}", exc_info=True)
        return {
            "status": "error",
            "content": [{
                "text": f"Failed to get memory: {str(e)}"
            }]
        }


def _delete_memory(
    namespace: str,
    memory_id: str
) -> Dict[str, Any]:
    """
    Delete a specific memory by ID
    
    Args:
        namespace: User/namespace identifier for isolation
        memory_id: ID of the memory to delete
        
    Returns:
        Dict with status
    """
    try:
        client = get_chroma_client()
        
        # Get collection
        collection = client.get_or_create_collection(
            name=DEFAULT_COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"}
        )
        
        # Verify memory exists and belongs to namespace
        results = collection.get(
            ids=[memory_id],
            where={"namespace": namespace}
        )
        
        if not results['ids'] or len(results['ids']) == 0:
            return {
                "status": "error",
                "content": [{
                    "text": f"Memory not found or access denied: {memory_id}"
                }]
            }
        
        # Delete memory
        collection.delete(ids=[memory_id])
        
        logger.info(f"Deleted memory {memory_id} for namespace {namespace}")
        
        return {
            "status": "success",
            "content": [{
                "text": f"Memory deleted successfully: {memory_id}"
            }]
        }
        
    except Exception as e:
        logger.error(f"Error deleting memory: {e}", exc_info=True)
        return {
            "status": "error",
            "content": [{
                "text": f"Failed to delete memory: {str(e)}"
            }]
        }


@tool
def chroma_memory(
    action: str,
    namespace: Optional[str] = "default",
    content: Optional[str] = None,
    query: Optional[str] = None,
    memory_id: Optional[str] = None,
    max_results: Optional[int] = 10,
    offset: Optional[int] = 0,
    metadata: Optional[Dict[str, Any]] = None,
    min_similarity: Optional[float] = 0.0
) -> Dict[str, Any]:
    """
    Memory operations using ChromaDB with vector embeddings
    
    This tool provides persistent memory storage and retrieval using semantic search.
    All memories are isolated by namespace (typically user ID).
    
    Actions:
    - record: Store a new memory with vector embedding
    - retrieve: Search memories semantically using a query
    - list: List all memories for the namespace
    - get: Get a specific memory by ID
    - delete: Remove a memory by ID
    
    Args:
        action: The operation to perform (record/retrieve/list/get/delete)
        namespace: User/namespace identifier for isolation (default: "default")
        content: Text content to store (required for record)
        query: Search query text (required for retrieve)
        memory_id: Memory ID (required for get/delete)
        max_results: Maximum number of results (default: 10)
        offset: Offset for pagination in list (default: 0)
        metadata: Additional metadata dict (optional for record)
        min_similarity: Minimum similarity threshold 0-1 (default: 0.0)
        
    Returns:
        Dict with status and operation-specific data
        
    Examples:
        # Record a memory
        chroma_memory(
            action="record",
            namespace="user123",
            content="User prefers dark mode UI",
            metadata={"category": "preference"}
        )
        
        # Search memories
        chroma_memory(
            action="retrieve",
            namespace="user123",
            query="user interface preferences",
            max_results=5
        )
        
        # List all memories
        chroma_memory(
            action="list",
            namespace="user123",
            max_results=20
        )
        
        # Get specific memory
        chroma_memory(
            action="get",
            namespace="user123",
            memory_id="mem_1234567890_abc123"
        )
        
        # Delete memory
        chroma_memory(
            action="delete",
            namespace="user123",
            memory_id="mem_1234567890_abc123"
        )
    """
    
    # Validate inputs
    if not action:
        return {
            "status": "error",
            "content": [{
                "text": "Action is required. Valid actions: record, retrieve, list, get, delete"
            }]
        }
    
    action = action.lower()
    
    # Validate namespace
    if not namespace:
        namespace = "default"
    
    # Route to appropriate function
    if action == "record":
        if not content:
            return {
                "status": "error",
                "content": [{
                    "text": "Content is required for record action"
                }]
            }
        return _record_memory(namespace, content, metadata)
        
    elif action == "retrieve":
        if not query:
            return {
                "status": "error",
                "content": [{
                    "text": "Query is required for retrieve action"
                }]
            }
        return _retrieve_memories(namespace, query, max_results, min_similarity)
        
    elif action == "list":
        return _list_memories(namespace, max_results, offset)
        
    elif action == "get":
        if not memory_id:
            return {
                "status": "error",
                "content": [{
                    "text": "Memory ID is required for get action"
                }]
            }
        return _get_memory(namespace, memory_id)
        
    elif action == "delete":
        if not memory_id:
            return {
                "status": "error",
                "content": [{
                    "text": "Memory ID is required for delete action"
                }]
            }
        return _delete_memory(namespace, memory_id)
        
    else:
        return {
            "status": "error",
            "content": [{
                "text": f"Invalid action: {action}. Valid actions: record, retrieve, list, get, delete"
            }]
        }
