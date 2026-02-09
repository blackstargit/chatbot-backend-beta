# NoForm.ai Clone - Backend

This is the backend component of the NoForm.ai Clone project, providing a FastAPI-based API with LightRAG for document processing and retrieval, Supabase for database and vector storage, and WhatsApp integration.

## Features

- **RAG Engine**: LightRAG (Python + FastAPI)
- **Database & Vector Store**: Supabase
- **Chat API**: Process queries with context from documents
- **Widget Configuration API**: Manage chatbot widget settings
- **Chat History API**: Store and retrieve chat conversations
- **Analytics API**: Track and analyze chat interactions
- **WhatsApp Integration**: Process messages from WhatsApp Cloud API

## Setup

### Prerequisites

- Python 3.9+
- Supabase account
- OpenAI API key
- PostHog account (optional)
- WhatsApp Business API access (optional)

### Installation

1. Clone the repository:
   ```
   git clone https://github.com/yourusername/noforn.ai-clone.git
   cd noforn.ai-clone/backend
   ```

2. Create a virtual environment:
   ```
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:
   ```
   pip install -r requirements.txt
   ```

4. Create a `.env` file with your configuration:
   ```
   SECRET_KEY=your-secret-key-for-jwt
   SUPABASE_URL=your-supabase-url
   SUPABASE_KEY=your-supabase-key
   OPENAI_API_KEY=your-openai-api-key
   POSTHOG_API_KEY=your-posthog-api-key
   POSTHOG_HOST=https://app.posthog.com
   WHATSAPP_WEBHOOK_SECRET=your-whatsapp-webhook-secret
   ```

### Database Setup

1. Create the following tables in Supabase:

   - `chat_messages`: Store chat messages
   - `leads`: Store lead information
   - `api_keys`: Store API keys
   - `widget_configs`: Store widget configurations
   - `document_embeddings`: Store document embeddings

2. Create a PostgreSQL function for similarity search:

   ```sql
   CREATE OR REPLACE FUNCTION match_documents(
     query_embedding vector,
     match_threshold float,
     match_count int
   )
   RETURNS TABLE (
     id text,
     content text,
     metadata jsonb,
     similarity float
   )
   LANGUAGE plpgsql
   AS $$
   BEGIN
     RETURN QUERY
     SELECT
       document_embeddings.id,
       document_embeddings.content,
       document_embeddings.metadata,
       1 - (document_embeddings.embedding <=> query_embedding) AS similarity
     FROM document_embeddings
     WHERE 1 - (document_embeddings.embedding <=> query_embedding) > match_threshold
     ORDER BY similarity DESC
     LIMIT match_count;
   END;
   $$;
   ```

## Running the Application

```
python run.py
```

The API will be available at `http://localhost:8000`.

## API Documentation

Once the server is running, you can access the API documentation at:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## API Endpoints

### Authentication

- `POST /api/auth/token`: Get an access token
- `POST /api/auth/register`: Register a new user
- `POST /api/auth/api-key`: Create a new API key

### Chat

- `POST /api/chat/message`: Process a chat message
- `GET /api/chat/history/{session_id}`: Get chat history
- `POST /api/chat/lead`: Capture lead information

### Widget

- `GET /api/widget/config/{widget_id}`: Get widget configuration
- `POST /api/widget/config`: Create widget configuration
- `PUT /api/widget/config/{widget_id}`: Update widget configuration
- `GET /api/widget/snippet/{widget_id}`: Get widget embed snippet

### History

- `GET /api/history/sessions`: Get list of chat sessions
- `GET /api/history/sessions/{session_id}`: Get session history
- `DELETE /api/history/sessions/{session_id}`: Delete session history

### Analytics

- `GET /api/analytics/dashboard`: Get analytics dashboard
- `GET /api/analytics/events`: Get analytics events

### WhatsApp

- `GET /api/whatsapp/webhook`: Verify WhatsApp webhook
- `POST /api/whatsapp/webhook`: Process WhatsApp webhook
- `POST /api/whatsapp/send`: Send WhatsApp message

## WhatsApp Integration

To test the WhatsApp integration, you can use the following curl command:

```bash
curl -X POST https://your-api-url/api/whatsapp/webhook -H "Content-Type: application/json" -d '{
  "object": "whatsapp_business_account",
  "entry": [
    {
      "id": "562375706884756",
      "changes": [
        {
          "field": "messages",
          "value": {
            "messaging_product": "whatsapp",
            "metadata": {
              "display_phone_number": "+15551554942",
              "phone_number_id": "646524231876206"
            },
            "contacts": [
              {
                "profile": { "name": "Test User" },
                "wa_id": "1234567890"
              }
            ],
            "messages": [
              {
                "from": "1234567890",
                "id": "wamid.ID",
                "timestamp": "1610227200",
                "text": { "body": "Hello bot!" },
                "type": "text"
              }
            ]
          }
        }
      ]
    }
  ]
}'
```

## License

[MIT License](LICENSE)
