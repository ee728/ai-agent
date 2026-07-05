import { createRouter, createWebHashHistory } from 'vue-router'

const router = createRouter({
  history: createWebHashHistory(),
  routes: [
    { path: '/', redirect: '/chat' },
    { path: '/chat', name: 'chat', component: () => import('../views/OneOnOneChat.vue') },
    { path: '/group', name: 'group', component: () => import('../views/GroupChat.vue') },
    { path: '/results', name: 'results', component: () => import('../views/ResultPreview.vue') },
  ],
})

export default router
