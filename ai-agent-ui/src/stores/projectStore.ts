import { defineStore } from 'pinia'
import { ref, computed, watch } from 'vue'
import type { ProjectContext, Conclusion, Correction } from '../types'

const PROJECTS_KEY = 'qunce_projects'
const CURRENT_KEY = 'qunce_current_project_id'

function loadProjects(): Record<string, ProjectContext> {
  try {
    const raw = localStorage.getItem(PROJECTS_KEY)
    return raw ? JSON.parse(raw) : {}
  } catch { return {} }
}

function saveProjects(projects: Record<string, ProjectContext>) {
  try { localStorage.setItem(PROJECTS_KEY, JSON.stringify(projects)) } catch { /* ignore */ }
}

export const useProjectStore = defineStore('project', () => {
  const projects = ref<Record<string, ProjectContext>>(loadProjects())
  const currentProjectId = ref<string | null>(localStorage.getItem(CURRENT_KEY) || null)

  const currentProject = computed(() => {
    if (!currentProjectId.value) return null
    return projects.value[currentProjectId.value] || null
  })

  const projectId = computed(() => currentProjectId.value)
  const projectList = computed(() => Object.values(projects.value))

  function setProject(ctx: ProjectContext) {
    projects.value[ctx.project_id] = ctx
    currentProjectId.value = ctx.project_id
    localStorage.setItem(CURRENT_KEY, ctx.project_id)
    saveProjects(projects.value)
  }

  function switchProject(pid: string) {
    if (projects.value[pid]) {
      currentProjectId.value = pid
      localStorage.setItem(CURRENT_KEY, pid)
    }
  }

  function createNewProject() {
    // 清空当前选择，触发主页显示
    currentProjectId.value = null
    localStorage.removeItem(CURRENT_KEY)
  }

  function addConclusion(conclusion: Conclusion) {
    const p = currentProject.value
    if (p) {
      p.public_conclusions.push(conclusion)
      saveProjects(projects.value)
    }
  }

  function addCorrection(correction: Correction) {
    const p = currentProject.value
    if (p) {
      p.corrections.push(correction)
      saveProjects(projects.value)
    }
  }

  return {
    projects, currentProjectId, currentProject, projectId, projectList,
    setProject, switchProject, createNewProject,
    addConclusion, addCorrection,
  }
})
