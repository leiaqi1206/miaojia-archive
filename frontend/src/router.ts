import { ref } from 'vue'

export type View = 'home' | 'list' | 'form' | 'detail' | 'login' | 'register'

export const view = ref<View>('home')
export const selectedId = ref('')
export const editingId = ref('')

export function syncRoute() {
  const path = window.location.hash.replace(/^#/, '') || '/'
  const editMatch = path.match(/^\/cats\/([^/]+)\/edit$/)
  const detailMatch = path.match(/^\/cats\/([^/]+)$/)
  if (path === '/register') view.value = 'register'
  else if (path === '/login') view.value = 'login'
  else if (path === '/cats/new') {
    // 这个地址永远是一份空白的新档案；保存后的后退地址会换成 /cats/<id>/edit。
    view.value = 'form'
    editingId.value = ''
  } else if (editMatch) {
    view.value = 'form'
    editingId.value = decodeURIComponent(editMatch[1])
  } else if (detailMatch) {
    view.value = 'detail'
    selectedId.value = decodeURIComponent(detailMatch[1])
  } else if (path === '/cats') view.value = 'list'
  else {
    view.value = 'home'
    selectedId.value = ''
  }
}

export function navigate(path: string) {
  if (window.location.hash === `#${path}`) syncRoute()
  else window.location.hash = path
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

export function startNewCat() {
  editingId.value = ''
  navigate('/cats/new')
}
