<template>
  <!-- 渲染你的花卉识别页面 -->
  <FlowerRec />
</template>

<script setup>
// 导入同目录下的 FlowerRec.vue 组件
import FlowerRec from './FlowerRec.vue'

</script>

<style>
/* 全局重置样式，统一页面边距 */
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}
body {
  background: #ffffff;
}
</style>