from supabase import create_client, Client
from ..core.config import settings
from typing import Dict, List, Any, Optional
import json

class SupabaseManager:
    """
    Manager class for Supabase operations including vector storage and retrieval
    """
    def __init__(self):
        self.client = create_client(settings.SUPABASE_URL, settings.SUPABASE_KEY)
        
    def get_client(self) -> Client:
        """Get the Supabase client instance"""
        return self.client
    
    # Chat history methods
    def save_chat_message(self, session_id: str, message: Dict[str, Any]) -> Dict[str, Any]:
        """
        Save a chat message to the database
        
        Args:
            session_id: Unique identifier for the chat session
            message: Message data including role, content, and timestamp
            
        Returns:
            The saved message data
        """
        data = {
            "session_id": session_id,
            "role": message["role"],
            "content": message["content"],
            "timestamp": message.get("timestamp", None)
        }
        
        response = self.client.table("chat_messages").insert(data).execute()
        return response.data[0] if response.data else None
    
    def get_chat_history(self, session_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        """
        Retrieve chat history for a specific session
        
        Args:
            session_id: Unique identifier for the chat session
            limit: Maximum number of messages to retrieve
            
        Returns:
            List of chat messages
        """
        response = self.client.table("chat_messages")\
            .select("*")\
            .eq("session_id", session_id)\
            .order("timestamp", desc=False)\
            .limit(limit)\
            .execute()
            
        return response.data if response.data else []
    
    # Vector operations for RAG
    def store_document_embedding(self, 
                                document_id: str, 
                                content: str, 
                                metadata: Dict[str, Any],
                                embedding: List[float]) -> Dict[str, Any]:
        """
        Store document embedding in the vector store
        
        Args:
            document_id: Unique identifier for the document
            content: Text content of the document or chunk
            metadata: Additional information about the document
            embedding: Vector embedding of the document content
            
        Returns:
            The stored document data
        """
        data = {
            "id": document_id,
            "content": content,
            "metadata": json.dumps(metadata),
            "embedding": embedding
        }
        
        response = self.client.table("document_embeddings").insert(data).execute()
        return response.data[0] if response.data else None
    
    def similarity_search(self, 
                         query_embedding: List[float], 
                         match_threshold: float = 0.7, 
                         limit: int = 5) -> List[Dict[str, Any]]:
        """
        Perform similarity search using vector embeddings
        
        Args:
            query_embedding: Vector embedding of the query
            match_threshold: Minimum similarity score to include in results
            limit: Maximum number of results to return
            
        Returns:
            List of similar documents with their content and metadata
        """
        # Using pgvector's cosine similarity search
        response = self.client.rpc(
            "match_documents",
            {
                "query_embedding": query_embedding,
                "match_threshold": match_threshold,
                "match_count": limit
            }
        ).execute()
        
        return response.data if response.data else []
    
    # Lead capture methods
    def save_lead(self, session_id: str, lead_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Save lead information from chat
        
        Args:
            session_id: Unique identifier for the chat session
            lead_data: Lead information including name, email, etc.
            
        Returns:
            The saved lead data
        """
        data = {
            "session_id": session_id,
            **lead_data
        }
        
        response = self.client.table("leads").insert(data).execute()
        return response.data[0] if response.data else None

# Create a singleton instance
supabase = SupabaseManager()
