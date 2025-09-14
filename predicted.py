import tensorflow as tf
import numpy as np
from tensorflow.keras.preprocessing import image

# Path to saved model
model_path = 'plant_disease_detection_model.h5'

# Load your model
model = tf.keras.models.load_model(model_path)

# Disease classes (must match training classes)
class_names = ['Bacterialblight', 'Brownspot', 'Crown and Root Rot', 'Healthy Wheat', 'Leaf Rust', 'Leafsmut']

def preprocess_image(img_path):
    img = image.load_img(img_path, target_size=(224, 224))  # same size as training
    img_array = image.img_to_array(img)
    img_array = img_array / 255.0  # rescale pixel values
    img_array = np.expand_dims(img_array, axis=0)  # batch dimension
    return img_array

def predict(img_path):
    img = preprocess_image(img_path)
    preds = model.predict(img)
    pred_class_idx = np.argmax(preds, axis=1)[0]
    confidence = preds[0][pred_class_idx]
    print(f"Predicted class: {class_names[pred_class_idx]}")
    print(f"Confidence: {confidence:.4f}")

# Test with your image path
test_image_path = 'path_to_your_test_image.jpg'
predict(test_image_path)