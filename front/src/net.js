// WebSocket client with auto-reconnect. Relative URL: works behind the nginx /api proxy.
export function connect(onMessage, onStatus) {
  let ws = null
  let closed = false
  let retry = 500
  const open = () => {
    const proto = location.protocol === 'https:' ? 'wss' : 'ws'
    ws = new WebSocket(`${proto}://${location.host}/api/ws`)
    ws.onopen = () => { retry = 500; onStatus(true) }
    ws.onmessage = (e) => onMessage(JSON.parse(e.data))
    ws.onclose = () => {
      onStatus(false)
      if (!closed) setTimeout(open, (retry = Math.min(retry * 2, 8000)))
    }
  }
  open()
  return {
    send(msg) { if (ws?.readyState === WebSocket.OPEN) ws.send(JSON.stringify(msg)) },
    close() { closed = true; ws?.close() },
  }
}
