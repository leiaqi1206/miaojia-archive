export type Family = {
  id: string
  name: string
  catCount: number
  createdAt: string
  updatedAt: string
}

export type Cat = {
  id: string
  familyId?: string
  familyName?: string
  name: string
  photo: string
  breed: string
  birthday: string
  gender: string
  weight: number | null
  personality: string
  notes: string
  createdAt: string
  updatedAt: string
}

export type User = { id: string; username: string; nickname?: string }

export type Completion = { completedOn: string }

export type ScheduleFields = {
  nextOn: string | null
  intervalUnit: 'week' | 'month' | 'year' | null
  intervalCount: number | null
  anchorDay: number | null
  leadDays: number
  completions: Completion[]
}

export type DatedCare = ScheduleFields & {
  id: string
  catId: string
  item: string
  givenOn: string
  notes: string
}

export type VisitRecord = {
  id: string
  catId: string
  visitedOn: string
  symptoms: string
  diagnosis: string
  medication: string
  followUpOn: string | null
  intervalUnit: 'week' | 'month' | 'year' | null
  intervalCount: number | null
  anchorDay: number | null
  leadDays: number
  completions: Completion[]
}

export type DietRecord = {
  id: string
  catId: string
  recordedOn: string
  food: string
  amount: number
  unit: 'g' | 'ml' | '份'
  notes: string
}

export type WeightRecord = {
  id: string
  catId: string
  recordedOn: string
  valueKg: number
  unit: 'kg'
}

export type Reminder = {
  id: string
  catId: string
  catName: string
  catBirthday: string
  familyId?: string
  familyName?: string
  sourceKind: 'vaccine' | 'deworm' | 'visit'
  sourceId: string
  title: string
  nextOn: string
  leadDays: number
  status: 'upcoming' | 'overdue'
}

export type ScheduleInput = {
  nextOn: string
  intervalUnit: string
  intervalCount: string
  leadDays: string
}
