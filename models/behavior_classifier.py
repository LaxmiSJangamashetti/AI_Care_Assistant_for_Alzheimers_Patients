import numpy as np
from sklearn.ensemble import RandomForestClassifier
import joblib
import os
from config import Config

class BehaviorMLClassifier:
    def __init__(self):
        self.model_path = os.path.join(Config.MODELS_DIR, 'behavior_ml_model.joblib')
        self.classes = ["Resting", "Normal Activity", "Wandering", "Distress"]
        self.model = self.load_model()

    def load_model(self):
        if os.path.exists(self.model_path):
            return joblib.load(self.model_path)
        else:
            print("ML Model not found. Initializing with a pre-trained structure.")
            return self.train_initial_model()

    def train_initial_model(self):
        # Synthetic training data to get the project started
        # Features: [motion_area, aspect_ratio, motion_duration, intensity]
        X_train = np.array([
            [100, 0.5, 5, 10],   # Resting
            [5000, 0.8, 10, 50],  # Normal
            [15000, 1.2, 70, 80], # Wandering
            [20000, 0.3, 5, 150]  # Distress/Fall
        ])
        y_train = np.array([0, 1, 2, 3])
        
        model = RandomForestClassifier(n_estimators=100, random_state=42)
        model.fit(X_train, y_train)
        
        # Save for future use
        os.makedirs(Config.MODELS_DIR, exist_ok=True)
        joblib.dump(model, self.model_path)
        return model

    def predict(self, area, aspect_ratio, duration, intensity):
        """
        Predict the behavior using the Random Forest Model
        """
        features = np.array([[area, aspect_ratio, duration, intensity]])
        prediction_id = self.model.predict(features)[0]
        confidence = np.max(self.model.predict_proba(features))
        
        return self.classes[prediction_id], confidence
