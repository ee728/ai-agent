<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import SettingsModal from './components/ui/SettingsModal.vue'

const settingsOpen = ref(false)

function openSettings() { settingsOpen.value = true }
function closeSettings() { settingsOpen.value = false }
function onAuthRequired() { settingsOpen.value = true }

onMounted(() => {
  window.addEventListener('qunce:open-settings', onAuthRequired)
})
onUnmounted(() => {
  window.removeEventListener('qunce:open-settings', onAuthRequired)
})
</script>

<template>
  <div class="app-shell">
    <router-view @open-settings="openSettings" />
    <SettingsModal :open="settingsOpen" @close="closeSettings" />
  </div>
</template>

<style scoped>
.app-shell {
  display: flex;
  height: 100vh;
  width: 100vw;
  overflow: hidden;
}
</style>