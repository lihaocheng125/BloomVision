from django.http import JsonResponse
from django.shortcuts import render
from ultralytics import YOLO
import cv2
import numpy as np
import os
from django.core.files.base import ContentFile
from flower_detect.models import DetectRecord
from BloomVision.settings import BASE_DIR
from django.views.decorators.csrf import csrf_exempt


# 全局仅加载一次模型（性能最优）
MODEL_PATH = os.path.join(BASE_DIR, "best.pt")
# model = YOLO(MODEL_PATH)
yolo_model = None
def get_yolo_model():
    global yolo_model
    if not yolo_model:
        yolo_model = YOLO(MODEL_PATH)
    return yolo_model
model = get_yolo_model()
# 和你训练时类别顺序保持一致
CLASS_NAMES = [
    "Common Lanthana", "Hibiscus", "Jatropha", "Marigold", "Rose",
    "champaka", "chitrak", "honeysuckle", "indian mallow",
    "malabar melastome", "shankupushpam", "spider lily", "sunflower"
]


# 渲染摄像头实时识别页面
def camera_page(request):
    return render(request, "camera.html")


# 图片识别核心接口（上传图片/摄像头截图共用）
@csrf_exempt
def detect_api(request):
    if request.method != "POST":
        return JsonResponse({"code": 400, "msg": "仅支持POST请求"})

    img_file = request.FILES.get("file")
    if not img_file:
        return JsonResponse({"code": 400, "msg": "未上传图片文件"})

    # 读取图片二进制送入模型
    img_bytes = img_file.read()
    nparr = np.frombuffer(img_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    # 模型推理，置信度过滤0.3
    results = model(img, conf=0.3)
    result_list = []
    for box in results[0].boxes:
        xyxy = box.xyxy.cpu().numpy()[0].tolist()
        cls_id = int(box.cls)
        conf = float(box.conf)
        result_list.append({
            "x1": round(xyxy[0], 2),
            "y1": round(xyxy[1], 2),
            "x2": round(xyxy[2], 2),
            "y2": round(xyxy[3], 2),
            "class_name": CLASS_NAMES[cls_id],
            "confidence": round(conf, 3)
        })

    # 保存识别记录到MySQL
    DetectRecord.objects.create(
        image=ContentFile(img_bytes, name=img_file.name),
        detect_result=str(result_list)
    )

    return JsonResponse({"code": 200, "data": result_list})
