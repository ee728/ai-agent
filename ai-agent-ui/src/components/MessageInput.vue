<template>
  <div class="input-area">
    <input
      type="file"
      ref="fileInputRef"
      accept="image/*"
      multiple
      style="display: none"
      @change="handleFileUpload"
    />
    <button class="upload-btn" @click="triggerFileUpload" title="上传图片">
      <i class="fas fa-image"></i>
    </button>
    <input
      v-model="text"
      type="text"
      :placeholder="placeholder"
      @keydown.enter="send"
    />
    <button @click="send" :disabled="!text.trim()" :style="{ background: primaryColor }">
      <i class="fas fa-paper-plane"></i>
    </button>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'

const props = defineProps<{
  placeholder: string
  primaryColor: string
}>()

const emit = defineEmits<{
  (e: 'send-text', text: string): void
  (e: 'send-image', imageBase64: string): void
}>()

const text = ref('')
const fileInputRef = ref<HTMLInputElement | null>(null)

const triggerFileUpload = () => {
  fileInputRef.value?.click()
}

const handleFileUpload = (event: Event) => {
  const input = event.target as HTMLInputElement
  if (!input.files) return
  const files = Array.from(input.files)
  files.forEach((file) => {
    const reader = new FileReader()
    reader.onload = (e) => {
      const result = e.target?.result as string
      emit('send-image', result)
    }
    reader.readAsDataURL(file)
  })
  input.value = ''
}

const send = () => {
  const t = text.value.trim()
  if (t) {
    emit('send-text', t)
    text.value = ''
  }
}
</script>

<style scoped>
/* 保留原始尺寸：内边距、字体大小等不变 */
.input-area {
  background: var(--md-sys-color-surface-container-high);
  border-radius: 40px;
  padding: 6px 6px 6px 20px;
  display: flex;
  align-items: center;
  gap: 6px;
  border: 1px solid var(--md-sys-color-outline-variant);
  box-shadow: var(--md-sys-elevation-1);
  transition: border-color 0.25s, box-shadow 0.25s, background 0.25s;
  flex-shrink: 0;
}
.input-area:focus-within {
  border-color: var(--md-sys-color-primary);
  box-shadow: 0 0 0 2px rgba(103, 80, 164, 0.2), var(--md-sys-elevation-2);
  background: var(--md-sys-color-surface);
}
.input-area input {
  flex: 1;
  border: none;
  background: transparent;
  padding: 12px 0;
  font-size: 15px;
  font-weight: 500;
  color: var(--md-sys-color-on-surface);
  outline: none;
  font-family: 'Inter', sans-serif;
  min-width: 0;
}
.input-area input::placeholder {
  color: var(--md-sys-color-on-surface-variant);
  font-weight: 400;
}
.input-area button {
  width: 44px;
  height: 44px;
  border: none;
  border-radius: 30px;
  background: v-bind(primaryColor);
  color: white;
  font-size: 18px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: all 0.2s;
  box-shadow: var(--md-sys-elevation-2);
  flex-shrink: 0;
}
.input-area button:hover:not(:disabled) {
  transform: scale(1.05);
  box-shadow: var(--md-sys-elevation-3);
}
.input-area button:active:not(:disabled) {
  transform: scale(0.95);
}
.input-area button:disabled {
  opacity: 0.4;
  cursor: not-allowed;
  box-shadow: none;
}
.input-area .upload-btn {
  background: transparent;
  color: var(--md-sys-color-on-surface-variant);
  box-shadow: none;
  width: 40px;
  height: 40px;
  font-size: 20px;
}
.input-area .upload-btn:hover {
  background: var(--md-sys-color-surface-container-highest);
  color: var(--md-sys-color-on-surface);
  transform: scale(1.1);
}
</style>