import { ref } from 'vue'

export const careRevision = ref(0)

export function touchCare() {
  careRevision.value += 1
}
