from ultralytics import YOLO
import os

model = YOLO("yolov8n.pt")

source = "raw_images"
save_dir = "auto_labels"

results = model.predict(source=source, save=True, save_txt=True, conf=0.25, project=save_dir)
