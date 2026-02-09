import asyncio
import os
from lightrag import LightRAG, QueryParam
from lightrag.llm.openai import openai_embed, gpt_4o_mini_complete
from lightrag.kg.shared_storage import initialize_pipeline_status

# Set your OpenAI API key
os.environ["OPENAI_API_KEY"] = os.getenv("OPENAI_API_KEY")

# Create working directory
WORKING_DIR = "./logs"
os.makedirs(WORKING_DIR, exist_ok=True)

async def test_document_processing():
    # Initialize LightRAG, pointing its LLM model to openai_complete_if_cache
    rag = LightRAG(
        working_dir=WORKING_DIR,
        embedding_func=openai_embed,
        llm_model_func=gpt_4o_mini_complete
    )
    
    # Initialize all underlying vector stores / caches
    await rag.initialize_storages()

    # Initialize pipeline status to ensure `history_messages` exists
    await initialize_pipeline_status()
    
    try:
        # Load a sample document (make sure test_document.txt exists)
        with open("data/test_document.txt", "r", encoding="utf-8") as f:
            content = f.read()
        
        # Insert the full document into the RAG index
        print("Processing document...")
        await rag.ainsert(content)
        
        # Run a sample query
        print("\nTesting query...")
        query = "What is NoForm.ai?"
        response = await rag.aquery(
            query,
            param=QueryParam(mode="naive")
        )
        
        print(f"\nQuery: {query}")
        print(f"Response: {response}")
        return True

    except Exception as e:
        print(f"Error: {e}")
        return False

    finally:
        # Clean up storage files
        await rag.finalize_storages()

if __name__ == "__main__":
    success = asyncio.run(test_document_processing())
    if success:
        print("\n✅ LightRAG document processing test passed!")
    else:
        print("\n❌ LightRAG document processing test failed!")
