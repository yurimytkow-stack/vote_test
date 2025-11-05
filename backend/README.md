# Backend - FastAPI Voting System

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Run the server:
```bash
python main.py
```

The API will be available at `http://localhost:8000`

## API Documentation

Once the server is running, visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Database

The SQLite database (`voting.db`) will be created automatically on first run. The database is seeded with sample candidates.

### Seeding Test Data

To add more test data (candidates, device tokens, votes), run:

```bash
python seed_data.py
```

This will add:
- Additional test candidates
- Sample device tokens with different vote counts
- Test votes for various scenarios

## Environment Variables

Create a `.env` file in the backend directory to override default settings:

```
DATABASE_URL=sqlite:///./voting.db
RATE_LIMIT_WINDOW_SECONDS=60
RATE_LIMIT_MAX_REQUESTS=10
MAX_VOTES_PER_DEVICE=3
FRAUD_RISK_SCORE_CAPTCHA=40
FRAUD_RISK_SCORE_SMS=70
```

