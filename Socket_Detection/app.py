import streamlit as st
from ultralytics import YOLO
import cv2
from PIL import Image
import numpy as np

st.set_page_config(page_title="YOLO Object Detection", layout="centered")
st.title("🔍 Socket Detection Web App")

# Load model
model = YOLO("runs/detect/train/weights/best.pt")

uploaded_file = st.file_uploader("Upload an image", type=["jpg", "png", "jpeg"])

if uploaded_file is not None:
    image = Image.open(uploaded_file)
    st.image(image, caption="Uploaded Image", use_container_width=True)

    img_array = np.array(image)

    results = model(img_array)

    result_img = results[0].plot()

    st.image(result_img, caption="Detected Objects", use_container_width=True)

    st.success("Detection Complete!")