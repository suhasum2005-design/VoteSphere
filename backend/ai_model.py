"""
VoteSphere AI Fraud Detection Module
Uses Isolation Forest algorithm for anomaly / fraud detection
"""

import numpy as np
from sklearn.ensemble import IsolationForest
from datetime import datetime
import sqlite3
import os


class FraudDetector:
    """AI-powered fraud detection using Isolation Forest"""

    def __init__(self):
        self.model = IsolationForest(
            n_estimators=100,
            contamination=0.1,   # assume up to 10% fraudulent
            random_state=42,
            max_samples='auto'
        )
        self.is_trained = False
        self._train_with_synthetic_data()

    def _train_with_synthetic_data(self):
        """Train model with synthetic normal + anomalous data"""
        np.random.seed(42)

        # Normal voting behaviour features
        normal_data = np.column_stack([
            np.random.uniform(0, 2, 800),      # login_attempts (0–2 = normal)
            np.random.uniform(7, 22, 800),     # voting_hour (7 AM – 10 PM)
            np.random.uniform(0, 1, 800),      # same_ip_votes (0–1 = normal)
            np.random.uniform(0, 1, 800),      # vote_frequency (0–1 = normal)
            np.random.uniform(0, 100, 800),    # time_since_registration (days)
        ])

        # Anomalous / fraudulent behaviour
        anomalous_data = np.column_stack([
            np.random.uniform(10, 30, 200),    # high login attempts
            np.random.uniform(0, 5, 200),      # voting at odd hours (midnight)
            np.random.uniform(5, 20, 200),     # many votes from same IP
            np.random.uniform(5, 15, 200),     # very high frequency
            np.random.uniform(0, 1, 200),      # just registered
        ])

        training_data = np.vstack([normal_data, anomalous_data])
        self.model.fit(training_data)
        self.is_trained = True

    def extract_features(self, voter_data):
        """Extract numerical features from voter activity data"""
        features = [
            float(voter_data.get('login_attempts', 1)),
            float(voter_data.get('voting_hour', datetime.now().hour)),
            float(voter_data.get('same_ip_votes', 0)),
            float(voter_data.get('vote_frequency', 0)),
            float(voter_data.get('days_since_registration', 30)),
        ]
        return np.array(features).reshape(1, -1)

    def predict(self, voter_data):
        """
        Predict whether a vote is fraudulent.
        Returns dict with status and confidence score.
        """
        if not self.is_trained:
            return {'status': 'normal', 'fraud_score': 0.0, 'message': 'Model not trained'}

        features = self.extract_features(voter_data)
        prediction = self.model.predict(features)          # -1 = anomaly, 1 = normal
        score = self.model.score_samples(features)[0]      # proximity to normal (lower = more anomalous)

        # Normalize fraud score to 0–100
        fraud_score = max(0, min(100, (-score + 0.5) * 100))

        if prediction[0] == -1:
            status = 'fraud_detected'
            message = 'Suspicious voting behaviour detected'
        else:
            status = 'normal'
            message = 'Voting behaviour appears normal'

        return {
            'status': status,
            'fraud_score': round(fraud_score, 2),
            'message': message,
            'prediction': int(prediction[0])
        }

    def analyze_login_behavior(self, email, ip_address, db_path):
        """Analyze login attempts from DB for a given email/IP"""
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()

            # Count failed logins in last 10 minutes
            cursor.execute("""
                SELECT COUNT(*) FROM login_attempts
                WHERE email = ? AND success = 0
                AND timestamp > datetime('now', '-10 minutes')
            """, (email,))
            failed_attempts = cursor.fetchone()[0]

            # Count votes from same IP
            cursor.execute("""
                SELECT COUNT(*) FROM fraud_logs
                WHERE ip_address = ? AND timestamp > datetime('now', '-1 hour')
            """, (ip_address,))
            same_ip_votes = cursor.fetchone()[0]

            conn.close()

            voter_data = {
                'login_attempts': failed_attempts,
                'voting_hour': datetime.now().hour,
                'same_ip_votes': same_ip_votes,
                'vote_frequency': failed_attempts / max(1, 10),
                'days_since_registration': 30
            }

            return self.predict(voter_data)

        except Exception as e:
            return {'status': 'normal', 'fraud_score': 0.0, 'message': str(e)}


# Global instance
fraud_detector = FraudDetector()


def get_fraud_detector():
    return fraud_detector
