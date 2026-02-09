# NoForm.ai Clone - Quick Start Guide

This guide provides the essential steps to get the backend server up and running quickly.

## 1. Set Up Environment

1. Make sure you have Python 3.9+ installed
2. Create and activate a virtual environment:
   ```
   python -m venv noform.venv
   noform.venv\Scripts\activate  # On Windows
   ```
3. Install dependencies:
   ```
   pip install -r requirements.txt
   ```

## 2. Configure Environment Variables

1. Update the `.env` file with your actual credentials:
   ```
   SECRET_KEY=your-secret-key-for-jwt
   SUPABASE_URL=your-supabase-url
   SUPABASE_KEY=your-supabase-key
   OPENAI_API_KEY=your-openai-api-key
   DEFAULT_MODEL=gpt-4
   POSTHOG_API_KEY=your-posthog-api-key
   POSTHOG_HOST=https://app.posthog.com
   WHATSAPP_WEBHOOK_SECRET=your-whatsapp-webhook-secret
   ```

## 3. Set Up Supabase

1. Create a Supabase project if you haven't already
2. Enable the pgvector extension in your Supabase project
3. Run the SQL commands in `setup_supabase.sql` in your Supabase SQL editor to create:
   - Required tables (chat_messages, document_embeddings, leads)
   - Vector similarity search function

## 4. Start the Development Server

```
python run.py
```

The API will be available at `http://localhost:8000` with documentation at:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## 5. Test the API

Use the Swagger UI to test the API endpoints or use tools like Postman or curl.

Example: Test the health check endpoint
```
curl http://localhost:8000/
```

Expected response:
```json
{"status": "ok", "message": "NoForm.ai Clone API is running"}
```
