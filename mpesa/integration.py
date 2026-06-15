import base64
import json
from datetime import datetime, timedelta
from typing import Dict, Optional

import requests


class MpesaIntegration:
    def __init__(self):
        self.consumer_key = os_environ("MPESA_CONSUMER_KEY", "")
        self.consumer_secret = os_environ("MPESA_CONSUMER_SECRET", "")
        self.passkey = os_environ("MPESA_PASSKEY", "")
        self.shortcode = os_environ("MPESA_SHORTCODE", "174379")
        self.environment = os_environ("MPESA_ENVIRONMENT", "sandbox")
        self.base_url = (
            "https://sandbox.safaricom.co.ke"
            if self.environment == "sandbox"
            else "https://api.safaricom.co.ke"
        )
        self.access_token = None
        self.token_expiry = None

    def get_access_token(self) -> Optional[str]:
        if self.access_token and self.token_expiry and datetime.now() < self.token_expiry:
            return self.access_token

        url = f"{self.base_url}/oauth/v1/generate?grant_type=client_credentials"
        credentials = f"{self.consumer_key}:{self.consumer_secret}"
        encoded = base64.b64encode(credentials.encode()).decode()
        headers = {"Authorization": f"Basic {encoded}"}

        try:
            response = requests.get(url, headers=headers, timeout=10)
            if response.status_code == 200:
                data = response.json()
                self.access_token = data.get("access_token")
                self.token_expiry = datetime.now() + timedelta(seconds=3500)
                return self.access_token
        except Exception as exc:
            print(f"Error getting access token: {exc}")

        return None

    def check_transaction(self, phone_number: str, amount: float, api_url: str) -> Dict:
        try:
            response = requests.post(
                f"{api_url.rstrip('/')}/check",
                json={"identifier": phone_number, "identifier_type": "phone"},
                timeout=5,
            )

            if response.status_code == 200:
                result = response.json()
                report_count = int(result.get("report_count") or 0)
                risk_level = result.get("risk_level") or "HIGH"

                if result.get("is_scam"):
                    return {
                        "allowed": False,
                        "risk": risk_level,
                        "reason": f"This number has been reported {report_count} times",
                        "recommendation": "DO NOT SEND MONEY - This is a known scammer",
                        "warning": self.get_safety_warning(risk_level),
                    }

                if report_count > 0:
                    return {
                        "allowed": report_count <= 3,
                        "risk": "MEDIUM" if report_count <= 3 else "HIGH",
                        "reason": f"This number has {report_count} report(s)",
                        "recommendation": "Verify with the recipient through another channel",
                        "warning": self.get_safety_warning("MEDIUM"),
                    }

                return {
                    "allowed": True,
                    "risk": "LOW",
                    "reason": "No scam reports found",
                    "recommendation": "Still verify before sending large amounts",
                    "warning": self.get_safety_warning("LOW"),
                }
        except Exception as exc:
            print(f"Error checking with Kesiwa: {exc}")

        return {
            "allowed": True,
            "risk": "UNKNOWN",
            "reason": "Unable to verify",
            "recommendation": "Proceed with caution",
            "warning": self.get_safety_warning("UNKNOWN"),
        }

    def simulate_transaction_check(self, phone_number: str, amount: float) -> Dict:
        clean = phone_number.replace("+", "")
        if clean.endswith("99888777") or clean.startswith("0799"):
            return {
                "allowed": False,
                "risk": "CRITICAL",
                "reason": "This number is flagged as a known scammer",
                "recommendation": "DO NOT SEND MONEY",
                "fraud_score": 95,
                "warning": self.get_safety_warning("CRITICAL"),
            }
        if clean.startswith("0722"):
            return {
                "allowed": False,
                "risk": "HIGH",
                "reason": "Multiple scam reports against this number",
                "recommendation": "Verify through alternative contact",
                "fraud_score": 75,
                "warning": self.get_safety_warning("HIGH"),
            }
        if clean.startswith("0744"):
            return {
                "allowed": True,
                "risk": "MEDIUM",
                "reason": "Limited history available",
                "recommendation": "Send a small amount first to verify",
                "fraud_score": 35,
                "warning": self.get_safety_warning("MEDIUM"),
            }

        return {
            "allowed": True,
            "risk": "LOW",
            "reason": "No scam reports found",
            "recommendation": "Transaction appears safe",
            "fraud_score": 5,
            "warning": self.get_safety_warning("LOW"),
        }

    def get_safety_warning(self, risk_level: str) -> str:
        warnings = {
            "CRITICAL": "URGENT: This recipient has been flagged as a confirmed scammer. DO NOT SEND MONEY.",
            "HIGH": "WARNING: This number has multiple scam reports. Strongly advise against sending money.",
            "MEDIUM": "CAUTION: This number has some scam reports. Verify through another channel first.",
            "LOW": "This recipient appears safe. Still verify before sending large amounts.",
            "UNKNOWN": "Unable to verify this number. Proceed with caution.",
        }
        return warnings.get(risk_level, warnings["UNKNOWN"])


def os_environ(name: str, default: str) -> str:
    import os

    return os.getenv(name, default)


if __name__ == "__main__":
    mpesa = MpesaIntegration()
    for number in ["0799888777", "0712345678", "0722333444"]:
        result = mpesa.simulate_transaction_check(number, 1000)
        print(json.dumps({"number": number, "result": result}, indent=2))
