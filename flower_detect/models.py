from django.db import models

# Create your models here.
# 识别记录表：保存所有上传/摄像头截图识别记录
class DetectRecord(models.Model):
    image = models.ImageField(upload_to="detect_img/") # 图片存入media/detect_img
    detect_result = models.TextField() # 存储识别框、花卉信息
    create_time = models.DateTimeField(auto_now_add=True) # 自动记录识别时间

    class Meta:
        ordering = ["-create_time"] # 最新记录排在前面