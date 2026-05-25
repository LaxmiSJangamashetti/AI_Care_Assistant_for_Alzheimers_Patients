import os
import cv2
import numpy as np
import pickle
from config import Config

def train_face_recognizer():
    faces_dir = os.path.join(Config.DATA_DIR, 'faces')
    if not os.path.exists(faces_dir):
        print("No faces dataset found. Run capture_faces.py first.")
        return

    # Use default LBPH parameters — threshold is handled in the recognizer code
    recognizer = cv2.face.LBPHFaceRecognizer_create()
    
    current_id = 0
    label_ids = {}
    x_train = []
    y_labels = []

    for root, dirs, files in os.walk(faces_dir):
        for file in files:
            if file.endswith("png") or file.endswith("jpg"):
                path = os.path.join(root, file)
                label = os.path.basename(root).replace(" ", "-").lower()
                
                if label not in label_ids:
                    label_ids[label] = current_id
                    current_id += 1
                
                id_ = label_ids[label]
                
                pil_image = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
                if pil_image is None:
                    print(f"Warning: Could not read {path}, skipping.")
                    continue
                # Apply histogram equalization to match recognition pipeline
                pil_image = cv2.equalizeHist(pil_image)
                image_array = np.array(pil_image, "uint8")
                # Ensure consistent size
                if image_array.shape != (200, 200):
                    image_array = cv2.resize(image_array, (200, 200))
                x_train.append(image_array)
                y_labels.append(id_)
    if not x_train:
        print("No training images found.")
        return
    print(f"Training face recognizer with {len(x_train)} images...")
    print(f"Labels found: {label_ids}")
    recognizer.train(x_train, np.array(y_labels))
    # Save the model
    model_path = os.path.join(Config.MODELS_DIR, 'face_model.yml')
    labels_path = os.path.join(Config.MODELS_DIR, 'face_labels.pkl')
    recognizer.save(model_path)
    # Invert label dictionary to save id -> name
    inv_labels = {v: k for k, v in label_ids.items()}
    with open(labels_path, 'wb') as f:
        pickle.dump(inv_labels, f)
    print(f"\n[OK] Face model saved to {model_path}")
    print(f"[OK] Labels saved to {labels_path}")
    print(f"[OK] Trained on {len(x_train)} images for {len(label_ids)} person(s): {list(label_ids.keys())}")
    print(f"\nYou can now start the app with 'python app.py' and the camera will recognize the trained faces.")
if __name__ == "__main__":
    train_face_recognizer()
