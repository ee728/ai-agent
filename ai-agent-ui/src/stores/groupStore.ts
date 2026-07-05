import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { GroupChatState, RoundOutcome, AdversarialFinding } from '../types'

export const useGroupStore = defineStore('group', () => {
  const groupState = ref<GroupChatState>({
    currentRound: 0,
    speakingOrder: ['clarifier', 'decomposer', 'reviewer', 'planner'],
    currentSpeakerIndex: -1,
    isRunning: false,
    roundOutcomes: [],
  })
  const adversarialFindings = ref<AdversarialFinding[]>([])
  const isComplete = ref(false)

  function addOutcome(outcome: RoundOutcome) { groupState.value.roundOutcomes.push(outcome) }
  function addFinding(finding: AdversarialFinding) { adversarialFindings.value.push(finding) }

  function reset() {
    groupState.value = { currentRound: 0, speakingOrder: ['clarifier', 'decomposer', 'reviewer', 'planner'], currentSpeakerIndex: -1, isRunning: false, roundOutcomes: [] }
    adversarialFindings.value = []
    isComplete.value = false
  }

  return { groupState, adversarialFindings, isComplete, addOutcome, addFinding, reset }
})
