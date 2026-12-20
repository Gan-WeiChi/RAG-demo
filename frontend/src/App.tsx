import { useState, useRef } from 'react'
import { askQuestion } from './api'
import type { Message, Reference } from './types'

function App() {
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const scrollRef = useRef<HTMLDivElement>(null)

  async function send() {
    const question = input.trim()
    if (!question || loading) return

    setInput('')
    setLoading(true)
    setMessages((prev) => [...prev, { role: 'user', content: question }])
    // 先放一条空的助手消息，后面的字逐个往里追加——这就是流式渲染的效果来源。
    setMessages((prev) => [...prev, { role: 'assistant', content: '' }])

    try {
      await askQuestion(question, (event) => {
        if (event.type === 'refs') {
          setMessages((prev) => updateLast(prev, { refs: event.data }))
        } else if (event.type === 'delta') {
          // 每来一个字片段，就追加到最后一条助手消息上。
          // 用函数式更新，保证拿到的是最新状态，不会丢字。
          setMessages((prev) =>
            updateLast(prev, { content: lastContent(prev) + event.content }),
          )
        }
        // 'done' 不做处理，请求自然结束即可。
      })
    } catch (err) {
      setMessages((prev) =>
        updateLast(prev, { content: `出错了：${String(err)}` }),
      )
    } finally {
      setLoading(false)
    }

    // 等 React 渲染完再滚到底部，让最新内容可见。
    setTimeout(() => {
      scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight })
    }, 0)
  }

  return (
    <div className="app">
      <header>
        <h1>RAG 智能问答</h1>
        <p>基于《开窍开悟开智》前 20 页 · 检索增强生成！</p>
      </header>

      <div className="chat" ref={scrollRef}>
        {messages.length === 0 && (
          <div className="empty">问一个问题，比如「这本书主要讲什么？」</div>
        )}
        {messages.map((m, i) => (
          <div key={i} className={`msg ${m.role}`}>
            <div className="role">{m.role === 'user' ? '你' : '助手'}</div>
            <div className="bubble">
              {m.content || (loading && i === messages.length - 1 ? '思考中…' : '')}
              {m.refs && m.refs.length > 0 && <RefList refs={m.refs} />}
            </div>
          </div>
        ))}
      </div>

      <div className="input-bar">
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault()
              send()
            }
          }}
          placeholder="输入问题，Enter 发送，Shift+Enter 换行"
          rows={2}
        />
        <button onClick={send} disabled={loading || !input.trim()}>
          {loading ? '生成中…' : '发送'}
        </button>
      </div>
    </div>
  )
}

function RefList({ refs }: { refs: Reference[] }) {
  return (
    <div className="refs">
      <div className="refs-title">参考来源</div>
      {refs.map((r, i) => (
        <div key={i} className="ref">
          <span>第 {r.page} 页</span>
          <span className="score">相似度 {r.similarity.toFixed(3)}</span>
        </div>
      ))}
    </div>
  )
}

// 只改最后一条消息，用不可变方式返回新数组（React 靠引用变化判断要不要重渲染）。
function updateLast(list: Message[], patch: Partial<Message>): Message[] {
  if (list.length === 0) return list
  const next = [...list]
  next[next.length - 1] = { ...next[next.length - 1], ...patch }
  return next
}

function lastContent(list: Message[]): string {
  return list.length === 0 ? '' : list[list.length - 1].content
}

export default App
