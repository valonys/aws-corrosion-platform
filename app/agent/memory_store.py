"""
Memory store adapter for AgentCore integration
This provides a simple interface for conversation memory and context storage
"""

import json
import boto3
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

class MemoryStore:
    """
    Simple memory store for conversation history and context
    Can be extended to integrate with AgentCore Memory service
    """
    
    def __init__(self, table_name: Optional[str] = None):
        self.table_name = table_name or "corrosion-agent-memory"
        self.dynamodb = boto3.resource('dynamodb') if table_name else None
        self.local_store = {}  # Fallback for local development
    
    def store_conversation(self, session_id: str, messages: List[Dict[str, Any]], 
                          metadata: Optional[Dict[str, Any]] = None) -> bool:
        """Store conversation history with optional metadata"""
        try:
            conversation_data = {
                "session_id": session_id,
                "messages": messages,
                "metadata": metadata or {},
                "timestamp": datetime.now().isoformat(),
                "ttl": int((datetime.now() + timedelta(days=30)).timestamp())  # 30-day TTL
            }
            
            if self.dynamodb and self.table_name:
                table = self.dynamodb.Table(self.table_name)
                table.put_item(Item=conversation_data)
            else:
                # Local fallback
                self.local_store[session_id] = conversation_data
            
            return True
        except Exception as e:
            print(f"Error storing conversation: {str(e)}")
            return False
    
    def retrieve_conversation(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve conversation history by session ID"""
        try:
            if self.dynamodb and self.table_name:
                table = self.dynamodb.Table(self.table_name)
                response = table.get_item(Key={"session_id": session_id})
                return response.get("Item")
            else:
                # Local fallback
                return self.local_store.get(session_id)
        except Exception as e:
            print(f"Error retrieving conversation: {str(e)}")
            return None
    
    def store_context(self, context_key: str, context_data: Dict[str, Any]) -> bool:
        """Store context information (asset data, inspection history, etc.)"""
        try:
            context_item = {
                "context_key": context_key,
                "data": context_data,
                "timestamp": datetime.now().isoformat(),
                "ttl": int((datetime.now() + timedelta(days=90)).timestamp())  # 90-day TTL
            }
            
            if self.dynamodb and self.table_name:
                table = self.dynamodb.Table(self.table_name)
                table.put_item(Item=context_item)
            else:
                # Local fallback
                self.local_store[f"context_{context_key}"] = context_item
            
            return True
        except Exception as e:
            print(f"Error storing context: {str(e)}")
            return False
    
    def retrieve_context(self, context_key: str) -> Optional[Dict[str, Any]]:
        """Retrieve context information by key"""
        try:
            if self.dynamodb and self.table_name:
                table = self.dynamodb.Table(self.table_name)
                response = table.get_item(Key={"context_key": context_key})
                return response.get("Item", {}).get("data")
            else:
                # Local fallback
                item = self.local_store.get(f"context_{context_key}")
                return item.get("data") if item else None
        except Exception as e:
            print(f"Error retrieving context: {str(e)}")
            return None
    
    def search_conversations(self, filter_criteria: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Search conversations based on metadata criteria"""
        try:
            results = []
            
            if self.dynamodb and self.table_name:
                # TODO: Implement DynamoDB scan with filters
                pass
            else:
                # Local fallback - simple filter
                for key, value in self.local_store.items():
                    if key.startswith("context_"):
                        continue
                    
                    metadata = value.get("metadata", {})
                    match = True
                    for filter_key, filter_value in filter_criteria.items():
                        if metadata.get(filter_key) != filter_value:
                            match = False
                            break
                    
                    if match:
                        results.append(value)
            
            return results
        except Exception as e:
            print(f"Error searching conversations: {str(e)}")
            return []
    
    def cleanup_expired(self) -> int:
        """Clean up expired entries (for local store)"""
        if self.dynamodb:
            # DynamoDB TTL handles this automatically
            return 0
        
        current_time = datetime.now().timestamp()
        expired_keys = []
        
        for key, value in self.local_store.items():
            if value.get("ttl", 0) < current_time:
                expired_keys.append(key)
        
        for key in expired_keys:
            del self.local_store[key]
        
        return len(expired_keys)

class AgentCoreMemoryAdapter:
    """
    Adapter for AgentCore Memory service integration
    This is a placeholder for when AgentCore Memory is fully available
    """
    
    def __init__(self, agent_id: str, memory_config: Optional[Dict[str, Any]] = None):
        self.agent_id = agent_id
        self.config = memory_config or {}
        # TODO: Initialize AgentCore Memory client
    
    def store_memory(self, memory_type: str, content: Dict[str, Any]) -> str:
        """Store memory in AgentCore Memory service"""
        # TODO: Implement AgentCore Memory API calls
        pass
    
    def retrieve_memory(self, memory_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve memory from AgentCore Memory service"""
        # TODO: Implement AgentCore Memory API calls
        pass
    
    def search_memories(self, query: str, memory_type: Optional[str] = None) -> List[Dict[str, Any]]:
        """Search memories using semantic search"""
        # TODO: Implement AgentCore Memory search
        pass

# Example usage and configuration
def create_memory_store(environment: str = "local") -> MemoryStore:
    """Factory function to create appropriate memory store"""
    if environment == "production":
        # Use DynamoDB in production
        return MemoryStore(table_name="corrosion-agent-memory-prod")
    elif environment == "development":
        # Use DynamoDB in development
        return MemoryStore(table_name="corrosion-agent-memory-dev")
    else:
        # Use local store for testing
        return MemoryStore()

# Export classes
__all__ = ["MemoryStore", "AgentCoreMemoryAdapter", "create_memory_store"]
