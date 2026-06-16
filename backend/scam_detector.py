import re
from datetime import datetime
from typing import Dict, List, Optional, Tuple


class ScamDetector:
    def __init__(self):
        self.patterns = {
            "investment": {
                "keywords": [
                    "double your money",
                    "guaranteed returns",
                    "guaranteed profit",
                    "crypto",
                    "bitcoin",
                    "invest",
                    "investment",
                    "profit",
                    "wealth",
                    "millionaire",
                    "passive income",
                    "financial freedom",
                    "trading signal",
                    "forex",
                    "mining",
                    "roi",
                    "compound",
                    "stake",
                    "dividend",
                ],
                "urgency_phrases": [
                    "limited time",
                    "act now",
                    "do not miss out",
                    "exclusive offer",
                    "join today",
                    "today only",
                ],
                "request_patterns": [
                    r"send\s+(?:kes|ksh|kshs|sh|money)\s*\d+",
                    r"deposit\s+(?:kes|ksh|kshs|sh|money)\s*\d+",
                    r"invest\s+(?:kes|ksh|kshs|sh|money)\s*\d+",
                ],
            },
            "sim_swap": {
                "keywords": [
                    "sim card",
                    "network upgrade",
                    "line deactivated",
                    "verify identity",
                    "account suspended",
                    "security update",
                    "renew your line",
                    "sim replacement",
                    "sim registered",
                    "port your number",
                    "change sim",
                    "upgrade sim",
                ],
                "sender_patterns": [
                    r"safaricom",
                    r"telkom",
                    r"airtel",
                    r"network provider",
                ],
                "request_patterns": [
                    r"reply\s+(?:yes|y|1)\b",
                    r"send\s+(?:your\s+)?(?:id|pin|otp|code)",
                ],
            },
            "prize": {
                "keywords": [
                    "won",
                    "winner",
                    "congratulations",
                    "lottery",
                    "prize",
                    "samsung",
                    "iphone",
                    "cash prize",
                    "grand prize",
                    "lucky winner",
                    "draw",
                    "jackpot",
                    "reward",
                ],
                "amount_patterns": [
                    r"\d{5,}",
                    r"(?:kes|ksh|kshs|sh)\s*\d+",
                ],
                "request_patterns": [
                    r"claim\s+(?:your\s+)?(?:prize|reward|gift)",
                    r"processing\s+fee",
                    r"tax\s+fee",
                    r"delivery\s+fee",
                ],
            },
            "romance": {
                "keywords": [
                    "love",
                    "marry",
                    "wife",
                    "husband",
                    "soulmate",
                    "foreigner",
                    "army",
                    "doctor",
                    "engineer abroad",
                    "darling",
                    "sweetheart",
                    "relationship",
                ],
                "request_patterns": [
                    r"send\s+money",
                    r"western\s+union",
                    r"money\s+gram",
                    r"gift\s+card",
                    r"travel\s+ticket",
                    r"visa\s+fee",
                    r"medical\s+bill",
                ],
            },
            "employment": {
                "keywords": [
                    "job offer",
                    "work from home",
                    "remote job",
                    "data entry",
                    "processing fee",
                    "training fee",
                    "registration fee",
                    "recruitment",
                    "easy money",
                    "earn daily",
                ],
                "red_flags": [
                    "pay to apply",
                    "guaranteed job",
                    "no experience needed",
                    "urgent hiring",
                    "salary advance",
                ],
            },
            "mpesa_fraud": {
                "keywords": [
                    "mpesa",
                    "lipa na mpesa",
                    "till number",
                    "paybill",
                    "refund",
                    "overpayment",
                    "wrong send",
                    "reversal",
                    "agent",
                    "stk push",
                ],
                "transaction_patterns": [
                    r"confirmed\.?\s*(?:kes|ksh|kshs|sh)\s*\d+",
                    r"received\s*(?:kes|ksh|kshs|sh)\s*\d+",
                    r"send\s+(?:kes|ksh|kshs|sh)\s*\d+\s+to\s+0\d{9}",
                ],
            },
            "phishing": {
                "keywords": [
                    "account suspended",
                    "verify account",
                    "click link",
                    "login",
                    "password",
                    "pin",
                    "otp",
                    "bank",
                    "update details",
                    "secure your account",
                    "identity verification",
                ],
                "url_patterns": [
                    r"https?://\S+",
                    r"bit\.ly/\S+",
                    r"tinyurl\.com/\S+",
                ],
                "request_patterns": [
                    r"enter\s+(?:your\s+)?(?:pin|password|otp|code)",
                    r"verify\s+(?:your\s+)?(?:account|identity)",
                ],
            },
            "extortion": {
                "keywords": [
                    "blackmail",
                    "threat",
                    "police",
                    "court",
                    "arrest",
                    "expose",
                    "leak",
                    "photos",
                    "video",
                    "pay now",
                    "settled",
                ],
                "request_patterns": [
                    r"pay\s+(?:kes|ksh|kshs|sh|money)\s*\d+\s+(?:now|immediately)",
                    r"or\s+(?:i\s+)?(?:will|we\s+will)\s+(?:expose|report|arrest|leak)",
                ],
            },
        }
        self.compiled_patterns = {}
        for scam_type, data in self.patterns.items():
            self.compiled_patterns[scam_type] = {
                "keywords": [re.compile(k, re.IGNORECASE) for k in data["keywords"]],
                "urgency": [re.compile(p, re.IGNORECASE) for p in data.get("urgency_phrases", [])],
                "amounts": [re.compile(p, re.IGNORECASE) for p in data.get("amount_patterns", [])],
                "requests": [re.compile(p, re.IGNORECASE) for p in data.get("request_patterns", [])],
                "red_flags": [re.compile(p, re.IGNORECASE) for p in data.get("red_flags", [])],
                "urls": [re.compile(p, re.IGNORECASE) for p in data.get("url_patterns", [])],
                "senders": [re.compile(p, re.IGNORECASE) for p in data.get("sender_patterns", [])],
                "transactions": [re.compile(p, re.IGNORECASE) for p in data.get("transaction_patterns", [])],
            }

        self.known_scam_prefixes = ["0740", "0741", "0742", "0757", "0758", "0111"]
        self.tips = {
            "investment": [
                "Never send money to claim guaranteed returns.",
                "Verify investment companies with CMA Kenya.",
                "If it sounds too good to be true, it is likely a scam.",
            ],
            "sim_swap": [
                "Never share your M-Pesa PIN with anyone.",
                "Call your provider immediately if your line goes dead.",
                "Use SIM PIN protection on your phone.",
            ],
            "prize": [
                "Real lotteries do not ask for fees to claim prizes.",
                "Verify with the official company directly.",
                "Never pay to receive a free prize.",
            ],
            "romance": [
                "Never send money to someone you have not met in person.",
                "Reverse image search profile photos.",
                "Be skeptical of quick declarations of love.",
            ],
            "employment": [
                "Legitimate jobs never require upfront payment.",
                "Research companies before sharing documents.",
                "Do not pay registration or training fees without verification.",
            ],
            "mpesa_fraud": [
                "Always verify Paybill numbers on official websites.",
                "Do not trust wrong send claims.",
                "Call the recipient back before sending money.",
            ],
            "phishing": [
                "Do not click suspicious links.",
                "Never enter your PIN, password, or OTP on unknown pages.",
                "Open banking and M-Pesa apps directly from your phone.",
            ],
            "extortion": [
                "Do not pay blackmail demands.",
                "Save all messages and screenshots as evidence.",
                "Report threats to the police immediately.",
            ],
        }

    def detect_scam_from_message(self, message: str) -> Dict:
        if not message:
            return {
                "is_scam": False,
                "confidence": 0,
                "scam_type": None,
                "indicators": [],
                "risk_score": 0,
            }

        message_lower = message.lower()
        scam_scores: Dict[str, int] = {}
        indicators: List[str] = []

        for scam_type, patterns in self.compiled_patterns.items():
            score = 0
            matches: List[str] = []

            for pattern in patterns["keywords"]:
                if pattern.search(message_lower):
                    score += 20
                    matches.append(pattern.pattern)

            for pattern in patterns["urgency"]:
                if pattern.search(message_lower):
                    score += 15
                    matches.append(f"URGENT: {pattern.pattern}")

            for pattern in patterns["amounts"]:
                if pattern.search(message_lower):
                    score += 10
                    matches.append(f"AMOUNT: {pattern.pattern}")

            for pattern in patterns["requests"]:
                if pattern.search(message_lower):
                    score += 25
                    matches.append(f"REQUEST: {pattern.pattern}")

            for pattern in patterns["red_flags"]:
                if pattern.search(message_lower):
                    score += 25
                    matches.append(f"RED FLAG: {pattern.pattern}")

            for pattern in patterns["urls"]:
                if pattern.search(message_lower):
                    score += 20
                    matches.append(f"URL: {pattern.pattern}")

            for pattern in patterns["transactions"]:
                if pattern.search(message_lower):
                    score += 25
                    matches.append(f"TRANSACTION: {pattern.pattern}")

            if score > 0:
                scam_scores[scam_type] = score
                indicators.extend(matches[:3])

        if not scam_scores:
            return {
                "is_scam": False,
                "confidence": 0,
                "scam_type": None,
                "indicators": [],
                "risk_score": 0,
            }

        top_scam = max(scam_scores, key=scam_scores.get)
        confidence = min(scam_scores[top_scam] / 100, 0.95)
        risk_score = min(scam_scores[top_scam], 100)

        return {
            "is_scam": confidence > 0.3,
            "confidence": confidence,
            "scam_type": top_scam,
            "indicators": list(dict.fromkeys(indicators[:5])),
            "risk_score": risk_score,
        }

    def validate_phone_number(self, phone: str) -> Tuple[bool, Optional[str]]:
        clean = re.sub(r"\D", "", phone or "")
        patterns = [
            (r"^07\d{8}$", "07"),
            (r"^01\d{8}$", "01"),
            (r"^2547\d{8}$", "07"),
            (r"^2541\d{8}$", "01"),
        ]

        for pattern, prefix in patterns:
            if re.match(pattern, clean):
                return True, f"{prefix}{clean[-8:]}"

        return False, None

    def validate_paybill(self, paybill: str) -> Tuple[bool, Optional[str]]:
        clean = re.sub(r"\D", "", paybill or "")
        if 5 <= len(clean) <= 7:
            return True, clean
        return False, None

    def extract_phone_numbers(self, text: str) -> List[str]:
        pattern = re.compile(r"(?:\+?254|0)[17]\d{8}")
        return list(set(pattern.findall(text or "")))

    def calculate_risk_level(self, confidence: float, report_count: int) -> str:
        if confidence > 0.7 or report_count > 10:
            return "CRITICAL"
        if confidence > 0.5 or report_count > 5:
            return "HIGH"
        if confidence > 0.3 or report_count > 2:
            return "MEDIUM"
        if report_count > 0:
            return "LOW"
        return "UNKNOWN"

    def get_safety_tips(self, scam_type: str) -> List[str]:
        return self.tips.get(scam_type, [
            "Always verify before sending money.",
            "Never share your PIN or passwords.",
            "Report suspicious activity to the police.",
        ])

    def detect_scam_from_identifier(self, identifier: str, identifier_type: str) -> Dict:
        if identifier_type == "phone":
            is_valid, normalized = self.validate_phone_number(identifier)
            if not is_valid:
                return {
                    "is_scam": False,
                    "confidence": 0,
                    "scam_type": None,
                    "indicators": [],
                    "risk_score": 0,
                    "normalized_identifier": None,
                }

            score = 0
            indicators = []
            if any(normalized.startswith(prefix) for prefix in self.known_scam_prefixes):
                score += 40
                indicators.append("Known suspicious prefix")
            if re.search(r"(\d)\1{3,}", normalized):
                score += 25
                indicators.append("Repeated digit pattern")
            if re.search(r"(?:\d{10})\d{4,}", normalized):
                score += 15
                indicators.append("Long repeated numeric sequence")

            confidence = min(score / 100, 0.95)
            return {
                "is_scam": confidence > 0.3,
                "confidence": confidence,
                "scam_type": "investment" if confidence > 0.3 else None,
                "indicators": indicators,
                "risk_score": min(score, 100),
                "normalized_identifier": normalized,
            }

        if identifier_type in {"paybill", "till"}:
            is_valid, normalized = self.validate_paybill(identifier)
            if not is_valid:
                return {
                    "is_scam": False,
                    "confidence": 0,
                    "scam_type": None,
                    "indicators": [],
                    "risk_score": 0,
                    "normalized_identifier": None,
                }
            return {
                "is_scam": False,
                "confidence": 0,
                "scam_type": None,
                "indicators": [],
                "risk_score": 0,
                "normalized_identifier": normalized,
            }

        message_result = self.detect_scam_from_message(identifier)
        message_result["normalized_identifier"] = identifier
        return message_result


detector = ScamDetector()

# Add more scam patterns
EXTENDED_PATTERNS = {
    'loan_scam': {
        'keywords': [
            'loan approved', 'instant loan', 'no credit check', 'same day loan',
            'registration fee', 'processing fee', 'collateral required',
            'loan offer', 'emergency loan', 'quick cash'
        ],
        'urgency': ['limited time', 'expires today', 'last chance'],
        'risk_multiplier': 1.3
    },
    
    'job_scam': {
        'keywords': [
            'work from home', 'remote position', 'data entry', 'virtual assistant',
            'processing fee', 'training fee', 'startup fee', 'registration fee',
            'guaranteed income', 'easy money', 'no experience'
        ],
        'urgency': ['limited positions', 'apply now', 'immediate start'],
        'risk_multiplier': 1.2
    },
    
    'tech_support_scam': {
        'keywords': [
            'virus detected', 'computer infected', 'windows support',
            'mac support', 'tech support', 'software license',
            'renew subscription', 'security alert', 'hacked account'
        ],
        'urgency': ['immediate action', 'account will be closed', 'suspended'],
        'risk_multiplier': 1.4
    },
    
    'gov_impersonation': {
        'keywords': [
            'kra', 'government', 'official', 'tax refund', 'penalty',
            'kplc', 'nairobi water', 'county government', 'court summons',
            'legal action', 'arrest warrant', 'kenya power'
        ],
        'urgency': ['legal action', 'arrest', 'immediate payment'],
        'risk_multiplier': 1.5
    },
    
    'shopping_scam': {
        'keywords': [
            'clearance sale', 'limited stock', 'flash sale', 'discount code',
            'free shipping', 'price error', 'best deal', 'going out of business'
        ],
        'urgency': ['ending soon', 'last day', 'while supplies last'],
        'risk_multiplier': 1.1
    },
    
    'charity_scam': {
        'keywords': [
            'donation', 'orphanage', 'children\'s home', 'medical appeal',
            'funeral fundraiser', 'prayer request', 'church offering',
            'natural disaster', 'emergency relief'
        ],
        'urgency': ['urgent help needed', 'emergency', 'crisis'],
        'risk_multiplier': 1.2
    },
    
    'crypto_scam': {
        'keywords': [
            'bitcoin', 'ethereum', 'crypto mining', 'cloud mining',
            'investment pool', 'trading signals', 'pump and dump',
            'whale account', 'guaranteed returns', 'staking rewards'
        ],
        'urgency': ['limited slots', 'bonus expires', 'price about to explode'],
        'risk_multiplier': 1.6
    },
    
    'blackmail_scam': {
        'keywords': [
            'compromising photos', 'evidence', 'proof of infidelity',
            'secret recording', 'webcam capture', 'personal information leaked',
            'pay to delete', 'silence payment'
        ],
        'urgency': ['24 hours', 'immediate payment', 'will send to contacts'],
        'risk_multiplier': 1.8
    }
}

# Add machine learning inspired scoring
def calculate_ml_score(self, text: str, scam_type: str) -> float:
    """Calculate a score based on multiple factors"""
    score = 0.0
    
    # Factor 1: Keyword density
    words = text.lower().split()
    keywords = self.patterns.get(scam_type, {}).get('keywords', [])
    keyword_matches = sum(1 for kw in keywords if kw in text.lower())
    score += min(keyword_matches * 0.1, 0.4)
    
    # Factor 2: Urgency words
    urgency_words = ['immediately', 'urgent', 'now', 'today only', 'last chance', 'expires']
    urgency_count = sum(1 for uw in urgency_words if uw in text.lower())
    score += min(urgency_count * 0.1, 0.3)
    
    # Factor 3: Request for money
    money_phrases = ['send money', 'transfer', 'payment', 'fee', 'deposit', 'withdraw']
    score += sum(0.05 for mp in money_phrases if mp in text.lower())
    
    # Factor 4: Length (very short messages are suspicious)
    if len(text) < 20:
        score += 0.1
    
    # Factor 5: Contains phone number
    import re
    if re.search(r'\d{10,}', text):
        score += 0.15
    
    return min(score, 1.0)

# Add to detect_scam_from_message method
def detect_scam_with_ml(self, message: str) -> Dict:
    """Use ML-inspired scoring for detection"""
    base_result = self.detect_scam_from_message(message)
    
    if base_result['is_scam']:
        # Enhance with ML score
        ml_score = self.calculate_ml_score(message, base_result['scam_type'])
        base_result['confidence'] = (base_result['confidence'] + ml_score) / 2
        base_result['ml_score'] = ml_score
    
    return base_result
