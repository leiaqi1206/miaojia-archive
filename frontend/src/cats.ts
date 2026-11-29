import { ref } from 'vue'
import { api, ApiError } from './api'
import { currentUser } from './session'
import type { Cat } from './types'

export const cats = ref<Cat[]>([])
export const archiveError = ref('')
export const archiveNotice = ref('')

export async function refreshCats() {
  if (!currentUser.value) {
    cats.value = []
    return
  }
  const requestedFor = currentUser.value.id
  try {
    const loaded = await api<Cat[]>('/api/cats')
    // 请求回来时已经换了账号：丢掉这份结果，不让上一个账号的猫咪出现在新账号里。
    if (currentUser.value?.id === requestedFor) cats.value = loaded
  } catch (error) {
    if (currentUser.value?.id !== requestedFor) return
    archiveError.value = error instanceof ApiError ? error.message : '档案暂时没有读取成功，请稍后再试。'
  }
}
