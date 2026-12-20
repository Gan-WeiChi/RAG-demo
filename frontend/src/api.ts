import type { StreamEvent } from './types'

/**
 * 流式问答请求。
 *
 * 后端不是一次性返回完整答案，而是边生成边推，每次推一行 JSON：
 *   {"type":"refs","data":[...]}     一开始先给引用的文档片段
 *   {"type":"delta","content":"..."}  然后一个字一个字地给答案
 *   {"type":"done"}                   最后给个结束标记
 *
 * 这里用 fetch 拿到响应体后，不调用 response.json()（那会等全部数据到齐），
 * 而是用 ReadableStream 一块一块地读，读到一部分就立刻交给界面显示。
 */
export async function askQuestion(
  question: string,
  onEvent: (event: StreamEvent) => void,
): Promise<void> {
  const response = await fetch('/api/ask', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question }),
  })

  if (!response.ok) {
    throw new Error(`请求失败：HTTP ${response.status}`)
  }

  // body 是一个可读流；getReader() 拿到读取器，每次 read() 返回一块字节。
  // 注意 response.body 理论上可能为 null，这里断言它存在（正常流式响应一定有）。
  const reader = response.body!.getReader()

  // TextDecoder 把字节解成字符串。中文一个字占 3 个字节，
  // 一块数据可能正好切断在某个字中间——stream:true 会让解码器记住残留字节，
  // 等下一块来了拼上再解，避免中文变乱码。
  const decoder = new TextDecoder('utf-8')

  // buffer 存"收到但还没凑成完整一行"的文字。
  // 网络分块是任意切的：一块里可能有 2.5 行，也可能只有半行。
  // 所以必须先攒着，凑到 \n 才处理，不能假设一块就是一行。
  let buffer = ''

  while (true) {
    const { done, value } = await reader.read()
    if (done) break

    // { stream: true } 是关键：不把被切断的多字节字符当成错误替换掉。
    buffer += decoder.decode(value, { stream: true })

    // 按换行符切成多行；最后一段可能是不完整的行，留在 buffer 里等下一轮。
    const lines = buffer.split('\n')
    buffer = lines.pop() ?? ''

    for (const line of lines) {
      if (!line.trim()) continue
      // 每行都是独立的 JSON，解析后交给界面更新。
      onEvent(JSON.parse(line) as StreamEvent)
    }
  }

  // 循环结束时 buffer 里可能还剩最后一行（如果后端没以 \n 结尾）。
  if (buffer.trim()) {
    onEvent(JSON.parse(buffer) as StreamEvent)
  }
}
