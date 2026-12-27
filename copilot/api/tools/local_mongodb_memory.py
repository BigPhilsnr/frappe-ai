"""
Local MongoDB Memory Tool for Copilot Agent

Simplified memory management using local MongoDB without vector embeddings.
Uses text search and timestamps for retrieval.

Key Features:
- Simple text-based storage and retrieval
- Namespace-based isolation
- Automatic timestamps
- No external dependencies (no AWS Bedrock)
- Fast local MongoDB operations

Actions:
- record: Store new memory
- retrieve: Search memories by text
- list: List all memories with pagination
- get: Get specific memory by ID
- delete: Remove memory by ID
"""

import json
import logging
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from pymongo import MongoClient, DESCENDING
from pymongo.collection import Collection
from pymongo.errors import ConnectionFailure

# Set up logging
logger = logging.getLogger(__name__)


class MongoDBMemoryError(Exception):
    """Base exception for MongoDB memory operations."""
    pass


class MongoDBConnectionError(MongoDBMemoryError):
    """Raised when connection to MongoDB fails."""
    pass


class MongoDBMemoryNotFoundError(MongoDBMemoryError):
    """Raised when a memory record is not found."""
    pass


class MongoDBValidationError(MongoDBMemoryError):
    """Raised when parameter validation fails."""
    pass


# Default settings
DEFAULT_MONGODB_URI = "mongodb://localhost:27017/"
DEFAULT_DATABASE_NAME = "copilot_memory"
DEFAULT_COLLECTION_NAME = "memories"
DEFAULT_MAX_RESULTS = 10
DEFAULT_NAMESPACE = "default"

# Response size limits
MAX_RESPONSE_SIZE = 70000
MAX_CONTENT_LENGTH = 12000
MAX_MEMORIES_IN_RESPONSE = 20


class LocalMongoDBMemory:
    """Local MongoDB memory management without vector embeddings."""
    
    def __init__(
        self,
        mongodb_uri: str = DEFAULT_MONGODB_URI,
        database_name: str = DEFAULT_DATABASE_NAME,
        collection_name: str = DEFAULT_COLLECTION_NAME,
        namespace: str = DEFAULT_NAMESPACE
    ):
        """
        Initialize MongoDB memory client.
        
        Args:
            mongodb_uri: MongoDB connection URI (default: mongodb://localhost:27017/)
            database_name: Database name (default: copilot_memory)
            collection_name: Collection name (default: memories)
            namespace: Namespace for isolation (default: default)
        """
        self.mongodb_uri = mongodb_uri
        self.database_name = database_name
        self.collection_name = collection_name
        self.namespace = namespace
        self._client = None
        self._collection = None
    
    def _connect(self) -> Collection:
        """Connect to MongoDB and return collection."""
        if self._collection is not None:
            return self._collection
        
        try:
            self._client = MongoClient(self.mongodb_uri, serverSelectionTimeoutMS=5000)
            # Verify connection
            self._client.admin.command('ping')
            
            db = self._client[self.database_name]
            self._collection = db[self.collection_name]
            
            # Create text index for search
            try:
                self._collection.create_index([("content", "text")])
                self._collection.create_index([("namespace", 1), ("created_at", -1)])
                logger.info(f"Connected to MongoDB: {self.database_name}.{self.collection_name}")
            except Exception as e:
                logger.warning(f"Index creation warning: {e}")
            
            return self._collection
            
        except ConnectionFailure as e:
            raise MongoDBConnectionError(f"Failed to connect to MongoDB: {e}")
        except Exception as e:
            raise MongoDBConnectionError(f"MongoDB connection error: {e}")
    
    def _truncate_content(self, content: str, max_length: int = MAX_CONTENT_LENGTH) -> str:
        """Truncate content if too long."""
        if len(content) <= max_length:
            return content
        return content[:max_length] + "... [truncated]"
    
    def _format_memory(self, memory: Dict[str, Any]) -> Dict[str, Any]:
        """Format memory document for response."""
        formatted = {
            "memory_id": str(memory.get("_id", "")),
            "content": self._truncate_content(memory.get("content", "")),
            "namespace": memory.get("namespace", ""),
            "created_at": memory.get("created_at", ""),
            "updated_at": memory.get("updated_at", ""),
        }
        
        # Include metadata if present
        if "metadata" in memory:
            formatted["metadata"] = memory["metadata"]
        
        return formatted
    
    def record(
        self,
        content: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Store a new memory.
        
        Args:
            content: Memory content to store
            metadata: Optional metadata dictionary
            
        Returns:
            Dict with success status and memory_id
        """
        if not content or not content.strip():
            raise MongoDBValidationError("Content cannot be empty")
        
        collection = self._connect()
        
        # Create memory document
        memory_doc = {
            "_id": str(uuid.uuid4()),
            "content": content.strip(),
            "namespace": self.namespace,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        
        if metadata:
            memory_doc["metadata"] = metadata
        
        try:
            collection.insert_one(memory_doc)
            logger.info(f"Stored memory {memory_doc['_id']} in namespace {self.namespace}")
            
            return {
                "success": True,
                "message": "Memory stored successfully",
                "memory_id": memory_doc["_id"],
                "namespace": self.namespace,
                "created_at": memory_doc["created_at"]
            }
        except Exception as e:
            logger.error(f"Failed to store memory: {e}")
            raise MongoDBMemoryError(f"Failed to store memory: {e}")
    
    def retrieve(
        self,
        query: str,
        max_results: int = DEFAULT_MAX_RESULTS
    ) -> Dict[str, Any]:
        """
        Retrieve memories by text search.
        
        Args:
            query: Search query
            max_results: Maximum results to return (default: 10)
            
        Returns:
            Dict with memories list and metadata
        """
        if not query or not query.strip():
            raise MongoDBValidationError("Query cannot be empty")
        
        collection = self._connect()
        
        try:
            # Use text search if query has multiple words, otherwise substring match
            query_clean = query.strip()
            
            if len(query_clean.split()) > 1:
                # Text search for multi-word queries
                cursor = collection.find(
                    {
                        "$text": {"$search": query_clean},
                        "namespace": self.namespace
                    },
                    {"score": {"$meta": "textScore"}}
                ).sort([("score", {"$meta": "textScore"})]).limit(min(max_results, MAX_MEMORIES_IN_RESPONSE))
            else:
                # Substring match for single words
                cursor = collection.find(
                    {
                        "content": {"$regex": query_clean, "$options": "i"},
                        "namespace": self.namespace
                    }
                ).sort("created_at", DESCENDING).limit(min(max_results, MAX_MEMORIES_IN_RESPONSE))
            
            memories = []
            total_size = 0
            
            for memory in cursor:
                formatted = self._format_memory(memory)
                memory_size = len(json.dumps(formatted))
                
                if total_size + memory_size > MAX_RESPONSE_SIZE:
                    logger.warning(f"Response size limit reached, truncating results")
                    break
                
                memories.append(formatted)
                total_size += memory_size
            
            logger.info(f"Retrieved {len(memories)} memories for query: {query_clean}")
            
            return {
                "success": True,
                "memories": memories,
                "count": len(memories),
                "namespace": self.namespace,
                "query": query_clean
            }
            
        except Exception as e:
            logger.error(f"Failed to retrieve memories: {e}")
            raise MongoDBMemoryError(f"Failed to retrieve memories: {e}")
    
    def list_memories(
        self,
        limit: int = DEFAULT_MAX_RESULTS,
        skip: int = 0
    ) -> Dict[str, Any]:
        """
        List all memories in namespace.
        
        Args:
            limit: Maximum results to return (default: 10)
            skip: Number of results to skip for pagination (default: 0)
            
        Returns:
            Dict with memories list and pagination info
        """
        collection = self._connect()
        
        try:
            # Get total count
            total_count = collection.count_documents({"namespace": self.namespace})
            
            # Get paginated results
            cursor = collection.find(
                {"namespace": self.namespace}
            ).sort("created_at", DESCENDING).skip(skip).limit(min(limit, MAX_MEMORIES_IN_RESPONSE))
            
            memories = []
            total_size = 0
            
            for memory in cursor:
                formatted = self._format_memory(memory)
                memory_size = len(json.dumps(formatted))
                
                if total_size + memory_size > MAX_RESPONSE_SIZE:
                    logger.warning(f"Response size limit reached, truncating results")
                    break
                
                memories.append(formatted)
                total_size += memory_size
            
            logger.info(f"Listed {len(memories)} memories (total: {total_count})")
            
            return {
                "success": True,
                "memories": memories,
                "count": len(memories),
                "total_count": total_count,
                "namespace": self.namespace,
                "skip": skip,
                "limit": limit
            }
            
        except Exception as e:
            logger.error(f"Failed to list memories: {e}")
            raise MongoDBMemoryError(f"Failed to list memories: {e}")
    
    def get(self, memory_id: str) -> Dict[str, Any]:
        """
        Get specific memory by ID.
        
        Args:
            memory_id: Memory ID to retrieve
            
        Returns:
            Dict with memory data
        """
        if not memory_id or not memory_id.strip():
            raise MongoDBValidationError("Memory ID cannot be empty")
        
        collection = self._connect()
        
        try:
            memory = collection.find_one({
                "_id": memory_id.strip(),
                "namespace": self.namespace
            })
            
            if not memory:
                raise MongoDBMemoryNotFoundError(f"Memory {memory_id} not found in namespace {self.namespace}")
            
            formatted = self._format_memory(memory)
            logger.info(f"Retrieved memory {memory_id}")
            
            return {
                "success": True,
                "memory": formatted
            }
            
        except MongoDBMemoryNotFoundError:
            raise
        except Exception as e:
            logger.error(f"Failed to get memory: {e}")
            raise MongoDBMemoryError(f"Failed to get memory: {e}")
    
    def delete(self, memory_id: str) -> Dict[str, Any]:
        """
        Delete memory by ID.
        
        Args:
            memory_id: Memory ID to delete
            
        Returns:
            Dict with success status
        """
        if not memory_id or not memory_id.strip():
            raise MongoDBValidationError("Memory ID cannot be empty")
        
        collection = self._connect()
        
        try:
            result = collection.delete_one({
                "_id": memory_id.strip(),
                "namespace": self.namespace
            })
            
            if result.deleted_count == 0:
                raise MongoDBMemoryNotFoundError(f"Memory {memory_id} not found in namespace {self.namespace}")
            
            logger.info(f"Deleted memory {memory_id}")
            
            return {
                "success": True,
                "message": f"Memory {memory_id} deleted successfully",
                "memory_id": memory_id
            }
            
        except MongoDBMemoryNotFoundError:
            raise
        except Exception as e:
            logger.error(f"Failed to delete memory: {e}")
            raise MongoDBMemoryError(f"Failed to delete memory: {e}")
    
    def close(self):
        """Close MongoDB connection."""
        if self._client:
            self._client.close()
            self._client = None
            self._collection = None
            logger.info("MongoDB connection closed")


# Tool function for Strands integration
def mongodb_memory(
    action: str,
    content: Optional[str] = None,
    query: Optional[str] = None,
    memory_id: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
    mongodb_uri: str = DEFAULT_MONGODB_URI,
    database_name: str = DEFAULT_DATABASE_NAME,
    collection_name: str = DEFAULT_COLLECTION_NAME,
    namespace: str = DEFAULT_NAMESPACE,
    max_results: int = DEFAULT_MAX_RESULTS,
    limit: int = DEFAULT_MAX_RESULTS,
    skip: int = 0
) -> str:
    """
    MongoDB memory management tool.
    
    Args:
        action: Action to perform (record, retrieve, list, get, delete)
        content: Content for record action
        query: Search query for retrieve action
        memory_id: Memory ID for get/delete actions
        metadata: Optional metadata for record action
        mongodb_uri: MongoDB connection URI
        database_name: Database name
        collection_name: Collection name
        namespace: Namespace for isolation
        max_results: Max results for retrieve
        limit: Limit for list action
        skip: Skip for list action pagination
        
    Returns:
        JSON string with operation result
    """
    try:
        memory = LocalMongoDBMemory(
            mongodb_uri=mongodb_uri,
            database_name=database_name,
            collection_name=collection_name,
            namespace=namespace
        )
        
        action = action.lower().strip()
        
        if action == "record":
            if not content:
                raise MongoDBValidationError("Content is required for record action")
            result = memory.record(content, metadata)
        
        elif action == "retrieve":
            if not query:
                raise MongoDBValidationError("Query is required for retrieve action")
            result = memory.retrieve(query, max_results)
        
        elif action == "list":
            result = memory.list_memories(limit, skip)
        
        elif action == "get":
            if not memory_id:
                raise MongoDBValidationError("Memory ID is required for get action")
            result = memory.get(memory_id)
        
        elif action == "delete":
            if not memory_id:
                raise MongoDBValidationError("Memory ID is required for delete action")
            result = memory.delete(memory_id)
        
        else:
            raise MongoDBValidationError(
                f"Invalid action: {action}. Must be one of: record, retrieve, list, get, delete"
            )
        
        memory.close()
        return json.dumps(result, indent=2)
        
    except (MongoDBMemoryError, MongoDBValidationError) as e:
        error_result = {
            "success": False,
            "error": str(e),
            "action": action
        }
        return json.dumps(error_result, indent=2)
    except Exception as e:
        logger.error(f"Unexpected error in mongodb_memory: {e}")
        error_result = {
            "success": False,
            "error": f"Unexpected error: {str(e)}",
            "action": action
        }
        return json.dumps(error_result, indent=2)
