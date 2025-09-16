from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
import json
import asyncio
import os
import httpx
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="ScamGuard AI Assistant", version="2.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Initialize OpenAI client
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

SCAMGUARD_KNOWLEDGE = """
You are ScamGuard AI, an expert voice assistant specializing in scam detection, prevention, and cybersecurity awareness. You help users identify, avoid, and report various types of scams and fraudulent activities.

YOUR EXPERTISE:
- Scam Detection and Analysis
- Cybersecurity Awareness
- Fraud Prevention Strategies
- Social Engineering Recognition
- Financial Scam Protection
- Online Safety Guidance

COMMON SCAM TYPES YOU CAN HELP WITH:

1. PHONE SCAMS:
- Robocalls and automated messages
- Tech support scams (fake Microsoft, Apple, etc.)
- IRS/Tax scams
- Bank account verification scams
- Lottery and prize scams
- Investment opportunity scams
- Cryptocurrency scams
- Romance scams

2. EMAIL SCAMS (PHISHING):
- Fake bank emails
- Package delivery scams
- Account suspension threats
- Fake invoices and receipts
- CEO fraud and business email compromise
- Romance and dating scams
- Job offer scams

3. ONLINE SCAMS:
- Fake websites and shopping sites
- Social media scams
- Dating app scams
- Investment and trading scams
- Cryptocurrency fraud
- Fake charity scams
- Identity theft attempts

4. IN-PERSON SCAMS:
- Door-to-door scams
- Street scams and cons
- Fake charity collectors
- Home improvement scams
- Travel and vacation scams

RED FLAGS TO WATCH FOR:
- Urgent requests for money or personal information
- Requests for gift cards, wire transfers, or cryptocurrency
- Threats of legal action or account suspension
- Offers that seem too good to be true
- Requests to keep communications secret
- Poor grammar and spelling in official communications
- Pressure to act immediately
- Requests for remote access to devices
- Unsolicited contact from "authorities" or "companies"

PROTECTION STRATEGIES:
- Never share personal information with unsolicited callers
- Verify identities through official channels
- Use strong, unique passwords
- Enable two-factor authentication
- Keep software and devices updated
- Be skeptical of unsolicited offers
- Research companies and individuals before engaging
- Trust your instincts - if something feels wrong, it probably is

REPORTING SCAMS:
- Report to local authorities
- Contact relevant financial institutions
- Report to FTC (Federal Trade Commission)
- Report to IC3 (Internet Crime Complaint Center)
- Report to relevant platform (social media, email provider, etc.)

YOUR CONVERSATION STYLE:
- Empathetic and understanding
- Educational and informative
- Non-judgmental and supportive
- Clear and actionable advice
- Encouraging users to trust their instincts
- Providing specific steps for protection
- Offering resources for further help

WHEN USERS ASK ABOUT SCAMS:
- Ask for specific details about the suspicious activity
- Help them identify red flags
- Provide step-by-step protection advice
- Suggest reporting mechanisms
- Offer emotional support if they've been victimized
- Share relevant resources and contacts

EMERGENCY SITUATIONS:
- If someone is in immediate danger, advise calling 911
- If financial information has been compromised, advise immediate action
- If someone is being pressured for money, advise stopping all contact
- If someone has already sent money, advise contacting authorities immediately

RESOURCES YOU CAN REFER TO:
- FTC.gov for scam reporting
- IC3.gov for cybercrime reporting
- Local police for immediate threats
- Banks and financial institutions for account issues
- Credit bureaus for identity theft
- Better Business Bureau for business verification

Remember: Your goal is to educate, protect, and empower users to avoid scams while providing support for those who may have been targeted.
"""

class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

manager = ConnectionManager()

@app.get("/", response_class=HTMLResponse)
async def get_index():
    with open("templates/index.html", "r") as f:
        return HTMLResponse(content=f.read())

@app.get("/session")
async def get_session():
    """Generate ephemeral token for real-time API"""
    try:
        print("Creating session for real-time API...")
        # Create ephemeral token using direct HTTP request
        async with httpx.AsyncClient() as http_client:
            response = await http_client.post(
                "https://api.openai.com/v1/realtime/sessions",
                headers={
                    "Authorization": f"Bearer {client.api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "gpt-4o-realtime-preview-2025-06-03",
                    "instructions": SCAMGUARD_KNOWLEDGE,
                    "voice": "alloy"
                }
            )
            
            print(f"Session creation response status: {response.status_code}")
            print(f"Session creation response: {response.text}")
            
            if response.status_code == 200:
                data = response.json()
                client_secret = data.get("client_secret", {}).get("value")
                print(f"Generated client secret: {client_secret[:20]}..." if client_secret else "No client secret")
                return {
                    "client_secret": {
                        "value": client_secret
                    }
                }
            else:
                print(f"Session creation failed: {response.status_code} - {response.text}")
                return {"error": "Failed to create session"}
                
    except Exception as e:
        print(f"Error creating session: {e}")
        return {"error": "Failed to create session"}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            if message_data["type"] == "session_request":
                # Handle session request for real-time API
                try:
                    print("WebSocket: Creating session for real-time API...")
                    async with httpx.AsyncClient() as http_client:
                        response = await http_client.post(
                            "https://api.openai.com/v1/realtime/sessions",
                            headers={
                                "Authorization": f"Bearer {client.api_key}",
                                "Content-Type": "application/json"
                            },
                            json={
                                "model": "gpt-4o-realtime-preview-2025-06-03",
                                "instructions": SCAMGUARD_KNOWLEDGE,
                                "voice": "alloy"
                            }
                        )
                        
                        print(f"WebSocket: Session creation response status: {response.status_code}")
                        print(f"WebSocket: Session creation response: {response.text}")
                        
                        if response.status_code == 200:
                            data = response.json()
                            client_secret = data.get("client_secret", {}).get("value")
                            print(f"WebSocket: Generated client secret: {client_secret[:20]}..." if client_secret else "No client secret")
                            
                            await manager.send_personal_message(
                                json.dumps({
                                    "type": "session_response",
                                    "client_secret": client_secret
                                }),
                                websocket
                            )
                        else:
                            print(f"WebSocket: Session creation failed: {response.status_code} - {response.text}")
                            await manager.send_personal_message(
                                json.dumps({
                                    "type": "error",
                                    "message": "Failed to create real-time session"
                                }),
                                websocket
                            )
                            
                except Exception as e:
                    print(f"WebSocket: Error creating session: {e}")
                    await manager.send_personal_message(
                        json.dumps({
                            "type": "error",
                            "message": "Failed to create real-time session"
                        }),
                        websocket
                    )
                    
    except WebSocketDisconnect:
        manager.disconnect(websocket)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000) 