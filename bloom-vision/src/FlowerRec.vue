<template>

  <div class="page-wrap">
    <!-- 网站标题 -->
    <h1 class="title">镜观群芳</h1>

    <!-- 切换Tab标签 -->
    <div class="tab-group">
      <div
        class="tab-item"
        :class="{ active: activeTab === 'camera' }"
        @click="switchTab('camera')"
      >
        📷 实时摄像识别
      </div>
      <div
        class="tab-item"
        :class="{ active: activeTab === 'upload' }"
        @click="switchTab('upload')"
      >
        🖼️ 图片上传识别
      </div>
    </div>

    <!-- 核心展示卡片 -->
    <div class="card-box">
      <!-- 1. 实时摄像模块 -->
      <div v-show="activeTab === 'camera'" class="camera-wrap">
        <div class="video-box">
          <video ref="videoRef" id="video" autoplay playsinline muted></video>
          <canvas ref="canvasRef" id="canvas"></canvas>
        </div>
        <button class="btn" @click="openCamera">开启摄像头</button>
      </div>

      <!-- 2. 图片上传模块 -->
      <div v-show="activeTab === 'upload'" class="upload-wrap">
        <!-- 拖拽上传区域 -->
        <div
          class="upload-area"
          @dragover.prevent="dragOver"
          @dragleave="dragLeave"
          @drop.prevent="onDrop"
          :class="{ dragActive: isDrag }"
        >
          <p>拖拽图片到此处 / 点击上传花卉图片</p>
          <input
            type="file"
            accept="image/*"
            @change="onFileChange"
            class="file-input"
          />
        </div>
        <!-- 上传图片预览 -->
        <div v-if="previewImg" class="preview-box">
          <img :src="previewImg" alt="花卉预览" />
          <canvas ref="uploadCanvasRef"></canvas>
        </div>
      </div>
    </div>

    <!-- 共用识别结果面板 -->
    <div class="result-panel" v-if="resultText">
      <h3>识别结果</h3>
      <p>{{ resultText }}</p>
    </div>
  </div>
</template>

<script setup>

import { ref } from 'vue'
import axios from 'axios'
let timer = null
const flowerMap = {
  "Common Lanthana": "马缨丹",
  "Hibiscus": "木槿",
  "Jatropha": "麻风树",
  "Marigold": "万寿菊",
  "Rose": "玫瑰",
  "champaka": "黄玉兰",
  "chitrak": "白花丹",
  "honeysuckle": "金银花",
  "indian mallow": "白背黄花稔",
  "malabar melastome": "野牡丹",
  "shankupushpam": "蓝星花",
  "spider lily": "彼岸花",
  "sunflower": "向日葵"
}
// Tab状态
const activeTab = ref('camera')
// 摄像头DOM
const videoRef = ref(null)
const canvasRef = ref(null)
// 上传图片相关
const uploadCanvasRef = ref(null)
const previewImg = ref('')
const isDrag = ref(false)
// 识别结果
const resultText = ref('')

// 切换Tab
const switchTab = (tab) => {
  activeTab.value = tab
  resultText.value = ''

  // 切到上传页：彻底关掉摄像头和定时识别
  if (tab === 'upload') {
    // 1. 停止每秒识别的循环
    if (timer) {
      clearInterval(timer)
      timer = null
    }
    // 2. 关闭摄像头，摄像头灯就灭了
    const video = videoRef.value
    if (video && video.srcObject) {
      video.srcObject.getTracks().forEach(track => track.stop())
      video.srcObject = null
    }
  }
}
// ========== 摄像头逻辑 ==========
const openCamera = async () => {
  // 防止重复点击，先清掉旧的定时任务
  if (timer) {
    clearInterval(timer)
    timer = null
  }

  try {
    const stream = await navigator.mediaDevices.getUserMedia({ video: true })
    const video = videoRef.value
    video.srcObject = stream

    video.onloadedmetadata = () => {
      const canvas = canvasRef.value
      canvas.width = video.videoWidth
      canvas.height = video.videoHeight
      const ctx = canvas.getContext('2d')

      // 每1秒截取画面传给后端识别
      timer = setInterval(() => {
        // 修复1：切走摄像头Tab就不执行识别
        if (activeTab.value !== 'camera') return

        ctx.drawImage(video, 0, 0, canvas.width, canvas.height)

        canvas.toBlob(async (blob) => {
          // 修复2：请求回来再检查一次，避免结果覆盖上传的内容
          if (activeTab.value !== 'camera') return

          const formData = new FormData()
          formData.append('file', blob, 'frame.jpg')
          try {
            const res = await axios.post('/api/detect/', formData)
            const data = res.data
            if (data.code === 200 && data.data.length>0) {
              const item = data.data[0]
              const cnName = flowerMap[item.class_name] || item.class_name
              resultText.value = `识别花卉：${cnName} | 置信度：${(item.confidence * 100).toFixed(1)}%`
            } else {
              resultText.value = "未识别到花卉"
            }
          } catch (e) {
            resultText.value = "实时识别请求失败"
          }
        }, 'image/jpeg')
      }, 1000)
    }
  } catch (err) {
    resultText.value = "摄像头开启失败，请授予相机权限"
  }
}// ========== 图片上传拖拽逻辑 ==========
const dragOver = () => isDrag.value = true
const dragLeave = () => isDrag.value = false
const onDrop = (e) => {
  isDrag.value = false
  const file = e.dataTransfer.files[0]
  if (file) handleFile(file)
}
const onFileChange = (e) => {
  const file = e.target.files[0]
  if (file) handleFile(file)
}
// 处理图片文件
const handleFile = async (file) => {
  if (!file.type.startsWith('image/')) {
    resultText.value = "请上传图片文件"
    return
  }
  // 清空旧数据
  previewImg.value = ''
  resultText.value = '识别中...'

  // 1. 生成预览图
  const reader = new FileReader()
  reader.readAsDataURL(file)
  reader.onload = (ev) => {
    previewImg.value = ev.target.result
  }

  // 2. 构造表单，传给Django后端
  const formData = new FormData()
  formData.append('file', file)

  try {
    const res = await axios.post('/api/detect/', formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    })
    const data = res.data
    if (data.code === 200 && data.data.length > 0) {
      // 拼接识别结果
      const item = data.data[0]
      const cnName = flowerMap[item.class_name] || item.class_name
      resultText.value = `识别花卉：${cnName} | 置信度：${(item.confidence * 100).toFixed(1)}%`
      // 这里可以拿到x1/y1/x2/y2，在canvas绘制方框
    } else {
      resultText.value = "未识别到花卉"
    }
  } catch (err) {
    resultText.value = "识别失败，请检查后端服务是否启动"
    console.error(err)
  }
}
</script>

<style scoped>
/* 全局页面基础 */
.page-wrap {
  max-width: 700px;
  margin: 40px auto;
  padding: 0 20px;
  font-family: "Microsoft YaHei", serif;
}
.title {
  text-align: center;
  color: #333;
  font-weight: normal;
}

/* Tab切换标签 */
.tab-group {
  display: flex;
  gap: 8px;
  margin: 24px 0;
}
.tab-item {
  flex: 1;
  text-align: center;
  padding: 12px 0;
  border-radius: 12px;
  background: #f5f5f5;
  cursor: pointer;
  transition: all 0.3s;
}
.tab-item.active {
  background: #d7f0e6;
  color: #0d7048;
}

/* 主卡片容器 */
.card-box {
  border: 1px solid #e5e5e5;
  border-radius: 16px;
  padding: 24px;
  box-shadow: 0 2px 12px rgba(0,0,0,0.06);
}

/* 摄像头布局（你之前的CSS改造） */
.camera-wrap .video-box {
  position: relative;
  width: 100%;
}
.camera-wrap video {
  width: 100%;
  display: block;
  border: 1px #999 solid;
  border-radius: 8px;
}
.camera-wrap canvas {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  pointer-events: none;
}
.btn {
  margin-top: 16px;
  padding: 10px 24px;
  border: none;
  border-radius: 8px;
  background: #28a770;
  color: white;
  cursor: pointer;
}

/* 上传区域样式 */
.upload-area {
  border: 2px dashed #ccc;
  border-radius: 12px;
  padding: 60px 20px;
  text-align: center;
  color: #666;
  transition: 0.3s;
  position: relative;
}
.upload-area.dragActive {
  border-color: #28a770;
  background: #f0faf6;
}
.file-input {
  position: absolute;
  width: 100%;
  height: 100%;
  left: 0;
  top: 0;
  opacity: 0;
  cursor: pointer;
}
.preview-box {
  margin-top: 20px;
  position: relative;
}
.preview-box img {
  width: 100%;
  border-radius: 8px;
}
.preview-box canvas {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  pointer-events: none;
}

/* 识别结果面板 */
.result-panel {
  margin-top: 20px;
  padding: 16px;
  background: #f8fbf9;
  border-radius: 12px;
  border: 1px solid #d7f0e6;
}
.result-panel h3 {
  margin: 0 0 8px;
  color: #0d7048;
  font-size: 16px;
}
</style>