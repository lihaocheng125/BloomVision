from django.urls import path
from . import views

urlpatterns = [
    path("camera/", views.camera_page, name="camera"), # 摄像头页面
    path("api/detect/", views.detect_api, name="detect"), # 识别接口
]