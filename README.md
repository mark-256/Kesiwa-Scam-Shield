# Kesiwa

Scam prevention system for Kenya for mobile money, SMS, Telegram, browser, and fintech integrations.

## Components

- **API**: FastAPI backend with PostgreSQL and Redis
- **Bot**: Telegram bot for checking and reporting scams
- **Extension**: Browser extension for detecting scams on websites
- **SMS Forwarding**: Africa's Talking webhook service for SMS scam reports
- **ML**: Scam detection models
- **Fintech API**: Partner endpoints for transaction screening and batch checks

## Quick Start

```bash
# Start all services
docker-compose up -d

# Check all services
docker-compose ps

# View logs
docker-compose logs -f

# Train ML models
cd backend && python ml/train_model.py

# Run API locally
uvicorn backend.api.routes:app --reload

# Run Bot locally
python bot/telegram_bot.py

# Run SMS forwarding locally
cd sms_forwarding
python service.py
```

## Chrome Extension

1. Open Chrome and go to `chrome://extensions/`
2. Enable **Developer mode** in the top right
3. Click **Load unpacked**
4. Select the `extension` folder
5. The extension is installed

## SMS Forwarding

The SMS forwarding service receives forwarded scam SMS messages through an Africa's Talking webhook and reports extracted phone numbers to the Kesiwa API.

Environment variables:

```env
AFRICASTALKING_USERNAME=sandbox
AFRICASTALKING_API_KEY=your_africastalking_api_key
SMS_SHORTCODE=1555
KESIWA_API_BASE=http://localhost:8000/api/v1
```

Webhook endpoint:

```text
POST /sms/incoming
```

Expected Africa's Talking fields:

```text
from
text
date
```

User instructions are available at:

```text
sms_forwarding/instructions.html
```

## API Endpoints

- `POST /api/v1/check` - Check if an identifier is a scam
- `POST /v1/check` - Fintech API alias for `/api/v1/check`
- `POST /api/v1/report` - Report a new scam
- `POST /v1/report` - Fintech API alias for `/api/v1/report`
- `POST /api/v1/batch-check` - Check multiple identifiers
- `POST /v1/batch-check` - Fintech API alias for batch checks
- `POST /api/v1/webhook/kesiwa` - Receive partner scam alerts
- `POST /v1/webhook/kesiwa` - Fintech API alias for partner scam alerts
- `GET /api/v1/stats` - Get scam statistics
- `GET /health` - Health check

## Fintech API Integration Guide

### 1. Get an API key

Contact `api@kesiwa.ke` to request an API key.

### 2. Check a recipient before processing a transaction

```python
import requests

def check_transaction(customer_phone, recipient_phone, amount):
    response = requests.post(
        'https://api.kesiwa.ke/v1/check',
        headers={'X-API-Key': 'your_api_key'},
        json={
            'identifier': recipient_phone,
            'identifier_type': 'phone'
        }
    )

    result = response.json()

    if result['is_scam'] and result['confidence'] > 0.7:
        return {
            'allowed': False,
            'reason': f"Recipient is a known scammer ({result['report_count']} reports)"
        }

    return {'allowed': True}
```

### 3. Batch check existing customers

```python
import requests

def batch_check_customers(customer_numbers):
    response = requests.post(
        'https://api.kesiwa.ke/v1/batch-check',
        headers={'X-API-Key': 'your_api_key'},
        json={
            'identifiers': customer_numbers,
            'identifier_type': 'phone'
        }
    )

    return response.json()
```

### 4. Receive real-time scam alerts

Partners can expose a webhook endpoint and add newly reported identifiers to internal blocklists.

```python
@app.post('/webhook/kesiwa')
def receive_scam_alert():
    data = request.json
    scammer_number = data['identifier']

    add_to_blocklist(scammer_number)
    send_alert(f"New scammer detected: {scammer_number}")

    return {'status': 'received'}
```

## Pricing

- Free for non-profit and community organizations
- KSH 0.10 per API call for commercial partners
- Volume discounts available

## Support

- API status: `status.kesiwa.ke`
- Integration help: `dev@kesiwa.ke`
- Emergency: `+254 700 000 000`
