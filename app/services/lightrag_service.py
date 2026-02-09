from typing import List, Dict, Any, Optional
import os
import uuid
import asyncio
from lightrag import LightRAG, QueryParam
from lightrag.llm.openai import openai_embed, openai_complete
from ..core.config import settings
from ..db.supabase import supabase

# Create working directory for LightRAG
WORKING_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "working")
os.makedirs(WORKING_DIR, exist_ok=True)

class LightRAGService:
    """
    Service for document processing, embedding, and retrieval using LightRAG
    """
    def __init__(self):
        # Configure OpenAI API key for LightRAG functions
        os.environ["OPENAI_API_KEY"] = settings.OPENAI_API_KEY
        
        # Initialize LightRAG with OpenAI functions
        self.lightrag = LightRAG(
            working_dir=WORKING_DIR,
            embedding_func=openai_embed,
            llm_model_func=openai_complete
        )
        
        # Initialize storages asynchronously
        asyncio.create_task(self.initialize_storages())
    
    async def initialize_storages(self):
        """Initialize LightRAG storages"""
        await self.lightrag.initialize_storages()
    
    async def process_query(self, 
                           query: str, 
                           chat_history: List[Dict[str, str]] = None,
                           session_id: str = None) -> Dict[str, Any]:
        """
        Process a user query using RAG
        
        Args:
            query: User's question or message
            chat_history: Previous messages in the conversation
            session_id: Unique identifier for the chat session
            
        Returns:
            Response with answer and source documents
        """
        # Retrieve relevant documents from Supabase
        documents = await self.get_documents_from_supabase(query)
        
        # Format chat history for context if provided
        formatted_history = []
        if chat_history:
            for msg in chat_history:
                formatted_history.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })
        
        # Generate response using LightRAG with hybrid search mode
        response = await self.lightrag.aquery(
            query=query,
            param=QueryParam(
                mode="hybrid",
                chat_history=formatted_history
            )
        )
        
        # Save the interaction to chat history if session_id is provided
        if session_id:
            # Save user message
            supabase.save_chat_message(
                session_id=session_id,
                message={
                    "role": "user",
                    "content": query
                }
            )
            
            # Save assistant response
            supabase.save_chat_message(
                session_id=session_id,
                message={
                    "role": "assistant",
                    "content": response
                }
            )
        
        # Get sources from LightRAG's internal storage
        sources = await self.get_sources_for_response()
        
        return {
            "answer": response,
            "sources": sources,
            "context_used": len(sources) > 0
        }
        
    async def get_documents_from_supabase(self, query: str) -> List[Dict[str, Any]]:
        """Retrieve relevant documents from Supabase and insert into LightRAG"""
        # Use Supabase for vector search
        supabase_docs = supabase.similarity_search(
            query_embedding=await openai_embed(query),
            match_threshold=0.7,
            limit=5
        )
        
        # Insert documents into LightRAG for processing
        for doc in supabase_docs:
            content = doc["content"]
            metadata = doc.get("metadata", {})
            if isinstance(metadata, str):
                try:
                    import json
                    metadata = json.loads(metadata)
                except:
                    metadata = {"source": metadata}
            
            # Insert document into LightRAG
            await self.lightrag.ainsert(content, metadata=metadata)
            
        return supabase_docs
    
    async def get_sources_for_response(self) -> List[str]:
        """Get sources used for the response from LightRAG"""
        # In a real implementation, you would get this from LightRAG's retrieval info
        # For now, we'll return a placeholder
        return ["Document source information would be retrieved here"]
    
    async def process_document(self, 
                              file_path: str, 
                              metadata: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process a document for RAG
        
        Args:
            file_path: Path to the document file
            metadata: Additional information about the document
            
        Returns:
            Processing results including document ID and chunk count
        """
        # Generate a unique ID for the document
        document_id = str(uuid.uuid4())
        
        # Add document ID to metadata
        full_metadata = {
            **metadata,
            "document_id": document_id
        }
        
        # Read the file content
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
        
        # Insert the document into LightRAG
        await self.lightrag.ainsert(content, metadata=full_metadata)
        
        # Store the document in Supabase as well
        # This is done to maintain compatibility with the existing code
        # and to allow for direct querying from Supabase
        
        # Get chunks from LightRAG's internal storage
        # In a real implementation, you would get this from LightRAG's chunking mechanism
        # For now, we'll use a simple approach
        
        # Store document with embedding in Supabase
        embedding = await openai_embed(content)
        
        stored_chunk = supabase.store_document_embedding(
            document_id=document_id,
            content=content,
            metadata=full_metadata,
            embedding=embedding
        )
        
        return {
            "document_id": document_id,
            "chunk_count": 1,  # Simplified for now
            "status": "processed"
        }

# Create a singleton instance
lightrag_service = LightRAGService()

# Finalize storages when the application shuts down
async def finalize_lightrag():
    """Cleanup function to be called when the application shuts down"""
    if hasattr(lightrag_service, 'lightrag') and lightrag_service.lightrag:
        await lightrag_service.lightrag.finalize_storages()
