import re
import numpy as np
from typing import Optional, Dict

try:
    from tensorflow.keras.models import load_model
    from tensorflow.keras.preprocessing.sequence import pad_sequences
    import pickle
    import joblib
    TENSORFLOW_AVAILABLE = True
except ImportError:
    TENSORFLOW_AVAILABLE = False


class ScamDetector:
    def __init__(self):
        self.text_model = None
        self.tokenizer = None
        self.phone_scaler = None
        self.load_models()
        
        self.suspicious_keywords = {
            'investment': [
                'double', 'profit', 'bitcoin', 'crypto', 'million', 'rich', 'wealth',
                'guaranteed', 'roi', 'forex', 'trading signal', 'passive income',
                'financial freedom', 'mining', 'stake', 'dividend', 'compound'
            ],
            'romance': [
                'love', 'dear', 'sweetheart', 'marry', 'relationship', 'friendship',
                'soulmate', 'foreigner', 'army', 'doctor', 'engineer abroad',
                'darling', 'husband', 'wife'
            ],
            'sim_swap': [
                'sim card', 'network error', 'deactivated', 'verify identity',
                'safaricom', 'airtel', 'telkom', 'line suspended', 'sim replacement',
                'network upgrade', 'security update'
            ],
            'phishing': [
                'mpesa', 'bank', 'account suspended', 'verify pin', 'click link',
                'login', 'password', 'otp', 'verify account', 'secure your account',
                'update details', 'identity verification'
            ],
            'prize': [
                'won', 'lottery', 'prize', 'gift card', 'samsung', 'iphone',
                'congratulations', 'winner', 'cash prize', 'grand prize',
                'lucky winner', 'jackpot', 'reward'
            ],
            'employment': [
                'job offer', 'work from home', 'remote job', 'data entry',
                'processing fee', 'training fee', 'registration fee', 'easy money',
                'earn daily', 'recruitment'
            ],
            'mpesa_fraud': [
                'mpesa', 'lipa na mpesa', 'till number', 'paybill', 'refund',
                'overpayment', 'wrong send', 'reversal', 'stk push', 'agent'
            ],
            'extortion': [
                'blackmail', 'threat', 'police', 'court', 'arrest', 'expose',
                'leak', 'photos', 'video', 'pay now', 'settled'
            ]
        }
        
        self.known_scam_prefixes = ['0740', '0741', '0742', '0757', '0758', '0111']
        
    def load_models(self):
        if TENSORFLOW_AVAILABLE:
            try:
                self.text_model = load_model('backend/ml/model.h5')
                with open('models/tokenizer.pkl', 'rb') as f:
                    self.tokenizer = pickle.load(f)
                self.phone_scaler = joblib.load('models/phone_scaler.pkl')
            except Exception:
                self.text_model = None
    
    def predict_from_message(self, message_text: str) -> Dict:
        score = 0.0
        detected_type = None
        
        message_lower = message_text.lower()
        
        for scam_type, keywords in self.suspicious_keywords.items():
            for keyword in keywords:
                if keyword in message_lower:
                    score += 0.2
                    detected_type = scam_type
        
        urgency_phrases = ['immediately', 'urgent', 'now', 'asap', 'today only', 'limited time', 'act fast']
        for phrase in urgency_phrases:
            if phrase in message_lower:
                score += 0.1
        
        if 'pin' in message_lower or 'password' in message_lower or 'otp' in message_lower:
            score += 0.3
        
        if self.text_model and len(message_text) > 10:
            try:
                seq = self.tokenizer.texts_to_sequences([message_text])
                padded = pad_sequences(seq, maxlen=100)
                ml_score = float(self.text_model.predict(padded, verbose=0)[0][0])
                score = (score + ml_score) / 2
            except Exception:
                pass
        
        return {
            'is_scam': score > 0.5,
            'confidence': min(score, 1.0),
            'scam_type': detected_type
        }
    
    def predict_phone_number(self, phone_number: str) -> Dict:
        score = 0.0
        
        for prefix in self.known_scam_prefixes:
            if phone_number.startswith(prefix):
                score += 0.3
        
        if re.search(r'(\d)\1{3,}', phone_number):
            score += 0.2
        
        if re.search(r'(?:[0-9]{10})\d{4,}', phone_number):
            score += 0.15
        
        return {
            'is_scam': score > 0.4,
            'confidence': min(score, 1.0),
            'scam_type': 'investment' if score > 0.4 else None
        }
    
    def predict_url(self, url: str) -> Dict:
        score = 0.0
        
        suspicious_patterns = [
            r'bit\.ly', r'tinyurl', r'free-money', r'win-',
            r'\d{10,}',
            r'login-security', r'verify-account', r'prize', r'gift'
        ]
        
        for pattern in suspicious_patterns:
            if re.search(pattern, url.lower()):
                score += 0.25
        
        if not url.startswith('https'):
            score += 0.2
        
        if len(url) > 75:
            score += 0.15
        
        return {
            'is_scam': score > 0.5,
            'confidence': min(score, 1.0),
            'scam_type': 'phishing' if score > 0.5 else None
        }


detector = ScamDetector()


def predict_scam(identifier: str, identifier_type: str) -> Dict:
    if identifier_type == 'phone':
        result = detector.predict_phone_number(identifier)
    elif identifier_type == 'url':
        result = detector.predict_url(identifier)
    elif identifier_type == 'paybill' or identifier_type == 'till':
        result = detector.predict_from_message(f"Paybill {identifier}")
    else:
        result = detector.predict_from_message(identifier)
    
    result['report_count'] = 0
    return result