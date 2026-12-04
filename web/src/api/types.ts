import type { components } from './schema'

type Schemas = components['schemas']

export type Board = Schemas['Board']
export type Bay = Schemas['BayRead']
export type Order = Schemas['OrderRead']
export type OrderEvent = Schemas['EventRead']
export type Metrics = Schemas['Metrics']
export type ErrorBody = Schemas['ErrorBody']
export type Stage = Schemas['Stage']
export type PartsStatus = Schemas['PartsStatus']
export type Specialty = Schemas['Specialty']

// Same order as the board's columns.
export const STAGES = ['intake', 'in_bay', 'qa_alignment', 'ready_pickup'] as const satisfies readonly Stage[]

export type TransitionRequest = Schemas['TransitionRequest']
export type OrderUpdate = Schemas['OrderUpdate']
export type ChecklistItem = Schemas['ChecklistItem']
export type OrderCreate = Schemas['OrderCreate']
export type VinDecode = Schemas['VinDecode']
export type Role = Schemas['Role']
export type DemoSession = Schemas['DemoSession']
