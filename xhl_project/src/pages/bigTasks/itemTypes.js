export const ITEM_TYPE = Object.freeze({ LOST: 0, FOUND: 1 })
export const ITEM_OPTIONS = [
  { label: '寻物', value: ITEM_TYPE.LOST },
  { label: '招领', value: ITEM_TYPE.FOUND },
]

export const CATEGORY_OPTIONS = [
  ['id_card', '证件卡片'],
  ['keys', '钥匙门禁'],
  ['bag', '包袋钱包'],
  ['umbrella', '雨伞'],
  ['electronics', '电子产品'],
  ['clothing', '衣物'],
  ['accessory', '饰品配件'],
  ['other', '其他'],
].map(([value, label]) => ({ value, label }))
export const categoryLabel = (code) =>
  CATEGORY_OPTIONS.find((row) => row.value === code)?.label || '其他'
