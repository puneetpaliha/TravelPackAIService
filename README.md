# AI Trip Posting System

An intelligent conversational AI service that allows users to post travel trips by describing them in natural language. The system uses OpenAI's GPT models to understand user intent, extract structured data, and seamlessly integrate with your backend.

## 🎯 Features

- **Natural Language Processing**: Users describe trips conversationally
- **Intent Detection**: Automatically identifies trip posting requests
- **Data Extraction**: Parses and structures trip information
- **Multi-turn Conversations**: Maintains context across exchanges
- **Validation & Enhancement**: Validates locations, dates, and trip details
- **Geocoding**: Distance calculations and location validation
- **Backend Integration**: Seamlessly posts to your backend API
- **Error Handling**: Graceful error management and recovery
- **Production Ready**: Logging, rate limiting, and error handling

## 📋 Quick Start

### 1. Prerequisites

- Python 3.8+
- OpenAI API key (get from https://platform.openai.com/api-keys)
- Backend API running (or configure the URL)

### 2. Setup

```bash
# Clone or navigate to project directory
cd d:\TravelPack\ai-service

# Create Python virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On Mac/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create .env file
copy .env.example .env

# Edit .env and add your OpenAI API key
# OPENAI_API_KEY=sk-your-key-here
```

### 3. Run the Service

```bash
# Start AI service with auto-reload (development)
uvicorn app:app --reload --host 127.0.0.1 --port 8000

# Or run the quick start test
python quick_start.py
```

### 4. Test with Examples

```bash
# Run comprehensive test suite
python test_trip_posting.py

# Or use the test script with individual endpoints
curl -X POST http://localhost:8000/converse \
  -H "Content-Type: application/json" \
  -d '{
    "user_message": "I am traveling from Delhi to Mumbai on Dec 15 with a car",
    "conversation_id": null
  }'
```

## 📁 Project Structure

```
ai-service/
├── app.py                          # Main FastAPI application
├── enhanced_trip_validator.py      # Trip data validation
├── geocoding_service.py            # Location & distance calculations
├── test_trip_posting.py            # Comprehensive test suite
├── quick_start.py                  # Quick start guide & checks
├── requirements.txt                # Python dependencies
├── .env.example                    # Environment template
├── AI_TRIP_POSTING_GUIDE.md       # Complete setup guide
├── API_DOCUMENTATION.md            # API reference
└── README.md                       # This file
```

## 🚀 Usage Example

### Simple Python Usage

```python
import requests

# Step 1: Send user message to AI
response = requests.post('http://localhost:8000/converse', json={
    "user_message": "I'm traveling from Delhi to Mumbai on Dec 15. I have 50kg space and charge 100 per kg.",
    "conversation_id": None
})

data = response.json()

# Step 2: Check if trip was detected
if data['should_post'] and data['action'] == 'post_trip':
    # Step 3: Post to backend
    post_response = requests.post('http://localhost:8000/post-trip', json={
        "userId": "traveler_123",
        "tripData": data['parsed']
    })
    
    result = post_response.json()
    if result['success']:
        print(f"Trip posted! ID: {result['tripId']}")
```

### JavaScript/Frontend Usage

```javascript
async function postTrip(userMessage) {
    const response = await fetch('http://localhost:8000/converse', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
            user_message: userMessage,
            conversation_id: null
        })
    });
    
    const data = await response.json();
    
    if (data.should_post && data.action === 'post_trip') {
        const postResp = await fetch('http://localhost:8000/post-trip', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                userId: currentUserId,
                tripData: data.parsed
            })
        });
        
        const result = await postResp.json();
        console.log('Trip posted:', result.tripId);
    }
}
```

## 📚 API Endpoints

### POST /converse

Process user message and detect trip posting intent.

**Request:**
```json
{
  "user_message": "I'm traveling from Delhi to Mumbai",
  "conversation_id": null
}
```

**Response:**
```json
{
  "conversation_id": "conv_1702194012456",
  "assistant_text": "Great! I'll help you post your trip...",
  "parsed": {
    "intent": "post_trip",
    "start_location": "Delhi",
    "end_location": "Mumbai",
    ...
  },
  "action": "post_trip",
  "should_post": true
}
```

### POST /post-trip

Post extracted trip data to backend.

**Request:**
```json
{
  "userId": "traveler_123",
  "tripData": {
    "intent": "post_trip",
    "start_location": "Delhi",
    ...
  }
}
```

**Response:**
```json
{
  "success": true,
  "tripId": "trip_abc123",
  "message": "Trip posted successfully!"
}
```

See [API_DOCUMENTATION.md](./API_DOCUMENTATION.md) for complete API reference.

## 🧪 Testing

### Quick Start Test
```bash
python quick_start.py
```
Validates environment, connectivity, and runs basic tests.

### Comprehensive Test Suite
```bash
python test_trip_posting.py
```
Runs all test scenarios including multi-turn conversations and backend integration.

### Manual Testing
```bash
# Test conversation endpoint
curl -X POST http://localhost:8000/converse \
  -H "Content-Type: application/json" \
  -d '{"user_message": "I am traveling from Delhi to Mumbai", "conversation_id": null}'

# Test trip posting
curl -X POST http://localhost:8000/post-trip \
  -H "Content-Type: application/json" \
  -d '{"userId": "user1", "tripData": {...}}'
```

## 🔧 Configuration

### Environment Variables

```env
# Required
OPENAI_API_KEY=sk-your-api-key

# Optional (with defaults)
LLM_MODEL=gpt-4o-mini              # Model for conversation
PARSER_MODEL=gpt-4o-mini           # Model for data parsing
BACKEND_URL=http://localhost:5000  # Backend API URL
AI_SERVICE_HOST=127.0.0.1          # Service host
AI_SERVICE_PORT=8000               # Service port
ENVIRONMENT=development            # development or production
```

See `.env.example` for all available options.

## 📖 Documentation

- **[AI_TRIP_POSTING_GUIDE.md](./AI_TRIP_POSTING_GUIDE.md)** - Complete setup, architecture, and advanced features
- **[API_DOCUMENTATION.md](./API_DOCUMENTATION.md)** - API endpoints, examples, and error handling
- **[enhanced_trip_validator.py](./enhanced_trip_validator.py)** - Validation and quality scoring
- **[geocoding_service.py](./geocoding_service.py)** - Location services and calculations

## 🎓 Example Scenarios

### Scenario 1: Simple Trip

```
User: "I'm traveling from Delhi to Mumbai on Dec 15"
AI: "Great! I've noted your route. Can you tell me about your vehicle and pricing?"
User: "I have a car with 50kg space and charge 100 per kg"
AI: "Perfect! Your trip is ready to post"
```

### Scenario 2: Detailed Trip

```
User: "I'm driving from Bangalore to Hyderabad on January 5. 
       I have a Tesla Model S with 60kg capacity. 
       I charge 120 per kg. It's a comfortable AC ride."
AI: "Excellent! Your trip details are complete and ready to post"
```

### Scenario 3: Clarification

```
User: "I'm going from Noida to Jaipur"
AI: "I'd like to confirm a few details:
     1. When are you departing?
     2. What vehicle do you have?
     3. How much space is available?"
```

## ⚙️ Advanced Features

### Multi-turn Conversations
Maintains context across multiple messages for natural interactions.

### Data Validation
- Location validation and geocoding
- Date format normalization
- Price and weight validation
- Trip route validation

### Quality Scoring
Calculates data completeness score to ensure all necessary fields are collected.

### Distance Calculations
- Haversine formula for accurate distances
- Travel time estimation by transport type
- Cost projection

### Error Handling
- Graceful fallbacks
- Detailed error messages
- Retry mechanisms

## 🔒 Security Considerations

### Development
- API key stored in `.env` (never committed)
- CORS disabled by default
- No authentication required

### Production
- Enable CORS only for trusted origins
- Implement API key authentication
- Use HTTPS only
- Set up rate limiting
- Enable logging and monitoring

See [AI_TRIP_POSTING_GUIDE.md](./AI_TRIP_POSTING_GUIDE.md) for production setup.

## 🐛 Troubleshooting

### "OpenAI API key not configured"
- Set `OPENAI_API_KEY` in `.env` file
- Get key from https://platform.openai.com/api-keys

### "Cannot connect to service"
- Ensure service is running: `uvicorn app:app --reload`
- Check service URL: default is `http://127.0.0.1:8000`

### "Backend connection error"
- Check `BACKEND_URL` in `.env`
- Verify backend service is running
- Check network connectivity

### "JSON parsing fails"
- Ensure user input is clear and includes relevant details
- Try with more complete information
- Check LLM logs for parse errors

### "Rate limited by OpenAI"
- Implement exponential backoff
- Upgrade OpenAI API plan
- Check usage at https://platform.openai.com/usage

See [AI_TRIP_POSTING_GUIDE.md](./AI_TRIP_POSTING_GUIDE.md) for more troubleshooting.

## 📈 Performance Tips

1. **Use caching** for frequently requested locations
2. **Batch requests** when processing multiple trips
3. **Optimize prompts** for faster LLM responses
4. **Monitor rate limits** and adjust accordingly
5. **Use async** for concurrent requests

## 🚢 Deployment

### Development
```bash
uvicorn app:app --reload --host 127.0.0.1
```

### Production
```bash
# Using Gunicorn (Linux/Mac)
gunicorn -w 4 -k uvicorn.workers.UvicornWorker app:app --bind 0.0.0.0:8000

# Using Hypercorn
hypercorn app:app --bind 0.0.0.0:8000
```

See [AI_TRIP_POSTING_GUIDE.md](./AI_TRIP_POSTING_GUIDE.md) for production deployment details.

## 📝 License

This project is part of the TravelPack ecosystem.

## 🤝 Support

For issues, questions, or contributions:
1. Check the documentation in the repo
2. Review test examples in `test_trip_posting.py`
3. Run `quick_start.py` to diagnose issues

## 🎯 Roadmap

- [ ] Multi-language support
- [ ] Voice input integration
- [ ] Advanced ML-based pricing suggestions
- [ ] Real-time trip tracking
- [ ] Mobile app integration
- [ ] Analytics dashboard
- [ ] A/B testing for prompts

---

**Built with ❤️ for TravelPack**
