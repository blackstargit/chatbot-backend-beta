from typing import Dict, Any, Optional
import requests
import json
from ..core.config import settings

class WhatsAppService:
    """
    Service for handling WhatsApp integration using Meta's Cloud API
    """
    def __init__(self):
        self.api_version = "v18.0"
        self.phone_number_id = None  # Will be populated from webhook payload
        self.access_token = settings.WHATSAPP_WEBHOOK_SECRET
    
    def process_webhook_payload(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process incoming webhook payload from WhatsApp
        
        Args:
            payload: The webhook payload from WhatsApp
            
        Returns:
            Extracted message data
        """
        try:
            # Extract the message from the WhatsApp payload
            entry = payload.get("entry", [{}])[0]
            changes = entry.get("changes", [{}])[0]
            value = changes.get("value", {})
            
            # Store the phone_number_id for sending replies
            metadata = value.get("metadata", {})
            self.phone_number_id = metadata.get("phone_number_id")
            
            # Extract contact information
            contacts = value.get("contacts", [{}])[0]
            profile = contacts.get("profile", {})
            contact_name = profile.get("name", "Unknown")
            wa_id = contacts.get("wa_id")
            
            # Extract message details
            messages = value.get("messages", [{}])[0]
            from_number = messages.get("from")
            message_id = messages.get("id")
            timestamp = messages.get("timestamp")
            
            # Extract message content based on type
            message_type = messages.get("type", "")
            message_content = ""
            
            if message_type == "text":
                message_content = messages.get("text", {}).get("body", "")
            elif message_type == "image":
                message_content = "[Image received]"
            elif message_type == "audio":
                message_content = "[Audio received]"
            elif message_type == "document":
                message_content = "[Document received]"
            else:
                message_content = f"[{message_type} received]"
            
            return {
                "contact": {
                    "name": contact_name,
                    "wa_id": wa_id,
                    "phone": from_number
                },
                "message": {
                    "id": message_id,
                    "content": message_content,
                    "type": message_type,
                    "timestamp": timestamp
                }
            }
        
        except Exception as e:
            return {
                "error": str(e),
                "raw_payload": payload
            }
    
    def send_message(self, to: str, message: str) -> Dict[str, Any]:
        """
        Send a WhatsApp message using the Cloud API
        
        Args:
            to: Recipient's phone number
            message: Message content
            
        Returns:
            API response
        """
        if not self.phone_number_id:
            return {"error": "Phone number ID not set"}
        
        url = f"https://graph.facebook.com/{self.api_version}/{self.phone_number_id}/messages"
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.access_token}"
        }
        
        data = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "text",
            "text": {
                "body": message
            }
        }
        
        try:
            response = requests.post(url, headers=headers, data=json.dumps(data))
            return response.json()
        except Exception as e:
            return {"error": str(e)}
    
    def verify_webhook(self, mode: str, token: str, challenge: str) -> Dict[str, Any]:
        """
        Verify WhatsApp webhook subscription
        
        Args:
            mode: Mode parameter from the request
            token: Token parameter from the request
            challenge: Challenge parameter from the request
            
        Returns:
            Verification response
        """
        # Verify that the callback URL belongs to us
        if mode == "subscribe" and token == settings.WHATSAPP_WEBHOOK_SECRET:
            return {
                "status": "success",
                "challenge": challenge
            }
        else:
            return {
                "status": "error",
                "message": "Verification failed"
            }

# Create a singleton instance
whatsapp_service = WhatsAppService()
