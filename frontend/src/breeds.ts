export const COMMON_CAT_BREEDS = [
  '中华田园猫（橘猫/狸花/三花/奶牛/玄猫等）',
  '英国短毛猫',
  '美国短毛猫',
  '布偶猫',
  '金渐层',
  '银渐层',
  '加菲猫（异国短毛猫）',
  '缅因猫',
  '暹罗猫',
  '波斯猫',
  '苏格兰折耳猫',
  '德文卷毛猫',
  '无毛猫（斯芬克斯）',
  '俄国蓝猫',
  '挪威森林猫',
  '孟加拉豹猫',
  '阿比西尼亚猫',
  '孟买猫',
  '曼基康矮脚猫',
  '混血 / 串串',
] as const

export const CUSTOM_BREED_VALUE = '__custom__'

export function isPresetBreed(value: string): boolean {
  return (COMMON_CAT_BREEDS as readonly string[]).includes(value)
}
