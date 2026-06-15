import os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'

import numpy as np
import pickle
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Embedding, LSTM, Dense, Dropout
from tensorflow.keras.preprocessing.text import Tokenizer
from tensorflow.keras.preprocessing.sequence import pad_sequences
from sklearn.preprocessing import StandardScaler
import joblib


def train_text_model():
    scam_messages = [
        "Congratulations! You've won a Samsung phone. Click the link to claim your prize now!",
        "Urgent: Your M-Pesa account has been suspended. Verify your PIN immediately.",
        "Invest in Bitcoin and double your profits in one week! Limited time offer!",
        "I am a wealthy businessman looking for an honest partner. Contact me for investment.",
        "Your SIM card needs verification. Call this number now.",
        "Lottery winner! Send your bank details to claim KSH 500,000.",
        "Free gift cards for you! Just click this link and enter your PIN.",
        "Hello dear, I love you and want to marry you. Send me money for ticket.",
    ]
    
    legit_messages = [
        "Hi, how are you doing today?",
        "The meeting is scheduled for tomorrow at 3pm.",
        "Please call me back when you are free.",
        "I sent you the documents you requested.",
        "Happy birthday! Hope you have a great day.",
        "Your order has been delivered successfully.",
        "Reminder: We have a dentist appointment tomorrow.",
        "Can we reschedule our meeting to next week?",
    ]
    
    texts = scam_messages + legit_messages
    labels = [1] * len(scam_messages) + [0] * len(legit_messages)
    
    tokenizer = Tokenizer(num_words=5000, oov_token="<OOV>")
    tokenizer.fit_on_texts(texts)
    sequences = tokenizer.texts_to_sequences(texts)
    padded = pad_sequences(sequences, maxlen=100, padding='post', truncating='post')
    
    X = np.array(padded)
    y = np.array(labels)
    
    model = Sequential([
        Embedding(5000, 64, input_length=100),
        LSTM(64, return_sequences=False),
        Dropout(0.5),
        Dense(32, activation='relu'),
        Dropout(0.5),
        Dense(1, activation='sigmoid')
    ])
    
    model.compile(loss='binary_crossentropy', optimizer='adam', metrics=['accuracy'])
    model.fit(X, y, epochs=10, batch_size=16, verbose=0)
    
    model.save('backend/ml/model.h5')
    with open('models/tokenizer.pkl', 'wb') as f:
        pickle.dump(tokenizer, f)
    
    print("Text model trained and saved successfully!")


def train_phone_model():
    scaler = StandardScaler()
    dummy_data = np.array([[7, 1, 0], [4, 0, 1], [1, 1, 1]])
    scaler.fit(dummy_data)
    joblib.dump(scaler, 'models/phone_scaler.pkl')
    print("Phone scaler saved!")


def train():
    os.makedirs('models', exist_ok=True)
    train_text_model()
    train_phone_model()
    print("All models trained successfully!")


if __name__ == "__main__":
    train()