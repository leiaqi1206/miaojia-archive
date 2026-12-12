<script setup lang="ts">
defineProps<{
  prefix: string
  label?: string
  nextOn: string
  intervalUnit: string
  intervalCount: string
  leadDays: string
}>()

const emit = defineEmits<{
  'update:nextOn': [value: string]
  'update:intervalUnit': [value: string]
  'update:intervalCount': [value: string]
  'update:leadDays': [value: string]
}>()
</script>

<template>
  <div class="schedule-box">
    <div class="schedule-box-head">
      <strong>提醒与周期设置（选填）</strong>
      <span>仅在填写下一次日期后生效</span>
    </div>

    <div class="form-grid">
      <label class="field" :for="`${prefix}-next`">
        <span>{{ label || '下一次日期' }}</span>
        <input
          :id="`${prefix}-next`"
          :value="nextOn"
          type="date"
          @input="emit('update:nextOn', ($event.target as HTMLInputElement).value)"
        />
        <small>不填就不会提醒。日期由你来定，程序不会自行安排。</small>
      </label>

      <template v-if="nextOn">
        <label class="field" :for="`${prefix}-unit`">
          <span>重复周期</span>
          <select
            :id="`${prefix}-unit`"
            :value="intervalUnit"
            @change="emit('update:intervalUnit', ($event.target as HTMLSelectElement).value)"
          >
            <option value="">只提醒这一次</option>
            <option value="week">按周重复</option>
            <option value="month">按月重复</option>
            <option value="year">按年重复</option>
          </select>
        </label>

        <label v-if="intervalUnit" class="field" :for="`${prefix}-count`">
          <span>重复间隔</span>
          <input
            :id="`${prefix}-count`"
            :value="intervalCount"
            type="number"
            min="1"
            max="120"
            step="1"
            inputmode="numeric"
            @input="emit('update:intervalCount', ($event.target as HTMLInputElement).value)"
          />
          <small>例如每 3 个月，这里填 3。</small>
        </label>

        <label class="field" :for="`${prefix}-lead`">
          <span>提前几天提醒</span>
          <input
            :id="`${prefix}-lead`"
            :value="leadDays"
            type="number"
            min="0"
            max="365"
            step="1"
            inputmode="numeric"
            @input="emit('update:leadDays', ($event.target as HTMLInputElement).value)"
          />
          <small>填 0 表示到了那天才提醒。</small>
        </label>
      </template>
    </div>
  </div>
</template>
