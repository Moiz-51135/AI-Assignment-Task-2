from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
import json
import asyncio
import os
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

@app.get("/", response_class=HTMLResponse)
async def get_index():
    with open("templates/index.html", "r") as f:
        return HTMLResponse(content=f.read())

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    
    try:
        # Create OpenAI real-time session
        print("WebSocket: Creating session for real-time API...")
        
        session_response = await client.beta.realtime.sessions.create(
            model="gpt-4o-realtime-preview-2025-06-03",
            voice="alloy",
            instructions=SCAMGUARD_KNOWLEDGE,
            input_audio_format="pcm16",
            output_audio_format="pcm16",
            turn_detection={
                "type": "server_vad",
                "threshold": 0.5,
                "prefix_padding_ms": 300,
                "silence_duration_ms": 200,
            }
        )
        
        print(f"WebSocket: Session creation response status: {session_response.status_code}")
        print(f"WebSocket: Session creation response: {session_response.json()}")
        
        if session_response.status_code != 200:
            print(f"WebSocket: Session creation failed: {session_response.status_code} - {session_response.text}")
            await websocket.send_text(json.dumps({
                "type": "error",
                "message": "Failed to create OpenAI session"
            }))
            return
        
        session_data = session_response.json()
        session_id = session_data["id"]
        client_secret = session_data["client_secret"]["value"]
        
        print(f"WebSocket: Generated client secret: {client_secret[:20]}...")
        
        # Connect to OpenAI real-time API
        async with client.beta.realtime.sessions.connect(
            session_id,
            client_secret=client_secret
        ) as openai_ws:
            
            # Forward messages between client and OpenAI
            async def forward_to_openai():
                try:
                    while True:
                        data = await websocket.receive_text()
                        message = json.loads(data)
                        
                        if message["type"] == "audio":
                            # Forward audio data to OpenAI
                            await openai_ws.send({
                                "type": "input_audio_buffer.append",
                                "audio": message["audio"]
                            })
                        elif message["type"] == "audio_buffer.commit":
                            await openai_ws.send({
                                "type": "input_audio_buffer.commit",
                                "timestamp": message.get("timestamp")
                            })
                        elif message["type"] == "conversation.item.create":
                            await openai_ws.send({
                                "type": "conversation.item.create",
                                "item": {
                                    "type": "message",
                                    "role": "user",
                                    "content": message["content"]
                                }
                            })
                        elif message["type"] == "response.create":
                            await openai_ws.send({
                                "type": "response.create",
                                "response": {
                                    "modalities": ["text", "audio"]
                                }
                            })
                        elif message["type"] == "response.delta":
                            await openai_ws.send({
                                "type": "response.delta",
                                "delta": {
                                    "type": "response.delta",
                                    "delta": message["delta"]
                                }
                            })
                        elif message["type"] == "response.done":
                            await openai_ws.send({
                                "type": "response.done",
                                "response": {
                                    "type": "response.done"
                                }
                            })
                            
                except WebSocketDisconnect:
                    print("WebSocket: Client disconnected")
                except Exception as e:
                    print(f"WebSocket: Error in forward_to_openai: {e}")
            
            # Forward messages from OpenAI to client
            async def forward_to_client():
                try:
                    async for event in openai_ws:
                        if event["type"] == "response.audio.delta":
                            await websocket.send_text(json.dumps({
                                "type": "audio",
                                "audio": event["delta"]
                            }))
                        elif event["type"] == "response.text.delta":
                            await websocket.send_text(json.dumps({
                                "type": "text",
                                "text": event["delta"]
                            }))
                        elif event["type"] == "response.done":
                            await websocket.send_text(json.dumps({
                                "type": "response_done"
                            }))
                        elif event["type"] == "error":
                            await websocket.send_text(json.dumps({
                                "type": "error",
                                "message": event["error"]["message"]
                            }))
                            
                except Exception as e:
                    print(f"WebSocket: Error in forward_to_client: {e}")
            
            # Run both forwarding functions concurrently
            await asyncio.gather(
                forward_to_openai(),
                forward_to_client()
            )
            
    except WebSocketDisconnect:
        print("WebSocket: Client disconnected")
    except Exception as e:
        print(f"WebSocket: Error: {e}")
        await websocket.send_text(json.dumps({
            "type": "error",
            "message": str(e)
        }))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)