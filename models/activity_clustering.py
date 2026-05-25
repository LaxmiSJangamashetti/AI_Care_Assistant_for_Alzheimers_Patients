from sklearn.cluster import KMeans
import numpy as np
import pickle
import os
from config import Config

class ActivityClustering:
    def __init__(self):
        self.model_path = os.path.join(Config.MODELS_DIR, 'clustering_model.pkl')
        self.model = None
        self.is_trained = False
        self.load_model()

    def load_model(self):
        if os.path.exists(self.model_path):
            with open(self.model_path, 'rb') as f:
                self.model = pickle.load(f)
            self.is_trained = True
            print("Activity clustering model loaded.")
        else:
            print("Activity clustering model not found. Training requires historical data.")

    def train(self, data):
        """
        Train the clustering model on historical activity data.
        data: list of features [hour_of_day, duration_of_movement, etc.]
        """
        if not data or len(data) < 5:
            print("Not enough data to train clustering model.")
            return

        # Simple K-Means to find routine vs non-routine
        self.model = KMeans(n_clusters=2, random_state=42)
        self.model.fit(data)
        self.is_trained = True
        
        with open(self.model_path, 'wb') as f:
            pickle.dump(self.model, f)
            
        print("Activity clustering model trained and saved.")

    def predict_anomaly(self, features):
        """
        Predict if an activity is anomalous based on distance to cluster centers.
        features: [hour_of_day, duration_of_movement, etc.]
        """
        if not self.is_trained or self.model is None:
            return False

        cluster = self.model.predict([features])[0]
        # In a real scenario, you'd calculate distance to cluster center and set a threshold
        # For this prototype, we'll assume cluster 1 is anomalous and 0 is normal (simplification)
        
        return cluster == 1
