export interface Reference {
  source: string
  page: number
  similarity: number
}

export type StreamEvent =
  | { type: 'refs'; data: Reference[] }
  | { type: 'delta'; content: string }
  | { type: 'done' }

export interface Message {
  role: 'user' | 'assistant'
  content: string
  refs?: Reference[]
}
