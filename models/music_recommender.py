import pandas as pd
import numpy as np
import os
from sklearn.neighbors import NearestNeighbors
from config import Config

class MusicMLRecommender:
    def __init__(self):
        self.library_path = os.path.join(Config.DATA_DIR, 'music_library.csv')
        self.df = None
        self.model = None
        self.mood_map = {
            'happy': 0,
            'calm': 1,
            'confused': 2,
            'anxious': 3,
            'sad': 4
        }
        self.load_data()

    def load_data(self):
        if not os.path.exists(self.library_path):
            print("Music library not found.")
            return

        self.df = pd.read_csv(self.library_path)
        
        # Prepare features for KNN
        # Features: [mood_id, energy, calmness]
        X = self.df[['mood', 'energy', 'calmness']].copy()
        X['mood'] = X['mood'].map(self.mood_map).fillna(1) # Default to calm if unknown
        
        # Train KNN
        self.model = NearestNeighbors(n_neighbors=5, algorithm='auto')
        self.model.fit(X.values)

    def recommend(self, mood='calm', n_recommendations=3):
        if self.df is None or self.model is None:
            return []

        # Define target features based on mood
        # In a real app, these targets could be dynamic based on user history
        mood_id = self.mood_map.get(mood, 1)
        
        # Typical targets for each mood
        targets = {
            'happy': [0, 9, 2],
            'calm': [1, 2, 9],
            'confused': [2, 5, 5],
            'anxious': [3, 1, 9],
            'sad': [4, 3, 7]
        }
        
        target_vector = targets.get(mood, [1, 2, 9]) # Default to calm target
        
        # Find nearest neighbors
        distances, indices = self.model.kneighbors([target_vector], n_neighbors=n_recommendations)
        
        recommendations = []
        for idx in indices[0]:
            row = self.df.iloc[idx]
            recommendations.append({
                'title': row['title'],
                'artist': row['artist'],
                'icon': row['icon'],
                'url': row['url'],
                'mood': row['mood']
            })
            
        return recommendations

# Global instance
music_recommender = MusicMLRecommender()
