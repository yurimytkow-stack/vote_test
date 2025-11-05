# America's Got Talent Voting System

A secure, fraud-resistant voting system built with FastAPI (Python) backend and React frontend in a monorepo structure.

## Project Structure

```
.
├── backend/          # FastAPI backend application
│   ├── app/
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── routes/
│   │   └── utils/
│   ├── main.py
│   └── requirements.txt
├── frontend/         # React frontend application
│   ├── src/
│   │   ├── components/
│   │   ├── services/
│   │   └── App.jsx
│   ├── package.json
│   └── vite.config.js
└── DESIGN.md         # Design document

```

## Features

- **Secure Voting**: Device-based vote tracking with fingerprinting
- **Fraud Detection**: Multi-factor risk assessment with CAPTCHA/SMS verification
- **Rate Limiting**: IP-based rate limiting to prevent abuse
- **Vote Constraints**: One vote per candidate per device, max 3 votes per device
- **Simple UI**: Minimal, clean voting interface

## Prerequisites

- Python 3.8+
- Node.js 18+
- npm or yarn

## Setup Instructions

### Backend Setup

1. Navigate to the backend directory:
```bash
cd backend
```

2. Create a virtual environment (recommended):
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Run the backend server:
```bash
python main.py
```

The API will be available at `http://localhost:8000`

### Frontend Setup

1. Navigate to the frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

3. Start the development server:
```bash
npm run dev
```

The frontend will be available at `http://localhost:3000`

## API Endpoints

### POST /api/vote
Submit a vote for a contestant

**Request Body:**
```json
{
  "candidateLastName": "Smith",
  "deviceToken": "uuid-or-null",
  "deviceFingerprint": "hashed-fingerprint",
  "user_agent": "...",
  "screen_resolution": "1920x1080",
  "timezone": "America/New_York",
  "language": "en-US",
  "platform": "Win32"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Vote recorded successfully",
  "deviceToken": "uuid",
  "votesRemaining": 2
}
```

### GET /api/candidates
Get list of valid candidates

### POST /api/verify-captcha
Verify CAPTCHA challenge

### POST /api/verify-sms
Request SMS verification code

### POST /api/verify-sms-code
Verify SMS code

## Database

The application uses SQLite for data storage. The database file (`voting.db`) will be created automatically in the backend directory on first run.

### Sample Candidates

The database is seeded with sample candidates on initialization:
- John Smith
- Jane Doe
- Michael Johnson
- Sarah Williams

## Configuration

Backend configuration can be customized via environment variables or by editing `backend/app/config.py`:

- `DATABASE_URL`: Database connection string
- `RATE_LIMIT_WINDOW_SECONDS`: Rate limiting window size
- `RATE_LIMIT_MAX_REQUESTS`: Maximum requests per window
- `MAX_VOTES_PER_DEVICE`: Maximum votes allowed per device
- `FRAUD_RISK_SCORE_CAPTCHA`: Risk score threshold for CAPTCHA
- `FRAUD_RISK_SCORE_SMS`: Risk score threshold for SMS verification

## Development Notes

- **CAPTCHA/SMS**: Currently using mock implementations for development. In production, integrate with real providers (Google reCAPTCHA, Twilio, etc.)
- **CORS**: Configured for local development. Adjust CORS settings for production
- **Database**: SQLite is used for simplicity. For production, consider PostgreSQL or MySQL

## Security Features

- Device fingerprinting using SHA-256 hashing
- IP-based rate limiting
- Fraud detection heuristics
- CAPTCHA/SMS verification for high-risk votes
- Input validation and sanitization
- SQL injection prevention (parameterized queries)

## License

MIT

