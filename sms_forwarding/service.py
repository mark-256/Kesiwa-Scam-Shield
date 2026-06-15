import os
import re
from datetime import datetime

import requests
from flask import Flask, jsonify, request


class SMSScamHandler:
    def __init__(self):
        self.api_base = os.getenv("KESIWA_API_BASE", "http://localhost:8000/api/v1").rstrip("/")
        self.shortcode = os.getenv("SMS_SHORTCODE", "1555")
        self.api_username = os.getenv("AFRICASTALKING_USERNAME", "sandbox")
        self.api_key = os.getenv("AFRICASTALKING_API_KEY", "")

        if self.api_key:
            try:
                from africastalking import initialize, SMS

                initialize(username=self.api_username, api_key=self.api_key)
                self.sms = SMS
            except Exception:
                self.sms = None
        else:
            self.sms = None

    def process_incoming_sms(self, message_data):
        sender = message_data.get("from") or message_data.get("sender")
        message_text = message_data.get("text") or ""
        scammer_numbers = re.findall(r"(?:0[17]\d{8}|\+254\d{9})", message_text)

        results = []
        for scammer_number in scammer_numbers:
            response = requests.post(
                f"{self.api_base}/report",
                json={
                    "identifier": scammer_number,
                    "identifier_type": "phone",
                    "scam_type": self.detect_scam_type(message_text),
                    "description": f"Reported via SMS from {sender}: {message_text[:200]}",
                    "reporter_id": sender,
                },
                timeout=10,
            )

            if response.status_code in (200, 201):
                results.append({"number": scammer_number, "status": "reported"})
                self.send_confirmation(sender, scammer_number)
            else:
                results.append({"number": scammer_number, "status": "failed", "error": response.text[:200]})

        return results

    def detect_scam_type(self, message):
        message_lower = message.lower()

        if any(word in message_lower for word in ["invest", "bitcoin", "double", "profit"]):
            return "investment"
        if any(word in message_lower for word in ["sim", "swap", "network error", "deactivated"]):
            return "sim_swap"
        if any(word in message_lower for word in ["pin", "mpesa", "bank", "otp"]):
            return "phishing"
        if any(word in message_lower for word in ["love", "marry", "wife", "husband"]):
            return "romance"
        if any(word in message_lower for word in ["won", "prize", "lottery", "gift"]):
            return "prize"
        return "other"

    def send_confirmation(self, to_number, scammer_number):
        if not to_number or not self.sms:
            return False

        message = (
            f"Thank you for reporting {scammer_number} to Kesiwa. "
            "We have added this number to our scam database. Stay safe! - Kesiwa Anti-Scam"
        )

        try:
            self.sms.send(to=to_number, message=message, sender_id=self.shortcode)
            return True
        except TypeError:
            self.sms.send(message, [to_number], self.shortcode)
            return True
        except Exception:
            return False

    def setup_webhook(self):
        app = Flask(__name__)

        @app.get("/health")
        def health():
            return jsonify({"status": "ok"})

        @app.post("/sms/incoming")
        def handle_incoming_sms():
            data = request.form if request.form else request.get_json(silent=True) or {}
            message_data = {
                "from": data.get("from"),
                "text": data.get("text"),
                "date": data.get("date") or datetime.now().isoformat(),
            }

            results = self.process_incoming_sms(message_data)
            return jsonify({"status": "success", "reports": results}), 200

        return app


if __name__ == "__main__":
    handler = SMSScamHandler()
    app = handler.setup_webhook()
    app.run(host="0.0.0.0", port=int(os.getenv("SMS_SERVICE_PORT", "5001")))
