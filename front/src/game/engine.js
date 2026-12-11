import { ANIMALS } from './sprites'
import { drawObject } from './world'

const SPEED = 270 // px/s
const NEAR = 95 // px: show animal card
const FOLLOW_GAP = 58
const SEND_HZ = 15

const damp = (rate, dt) => 1 - Math.exp(-rate * dt)

export class Engine {
  constructor({ canvas, minimap, world, assets, ui, net, colors }) {
    Object.assign(this, { canvas, minimap, world, assets, ui, net, colors })
    this.ctx = canvas.getContext('2d')
    this.me = null
    this.players = new Map() // other visitors
    this.animals = new Map()
    this.keys = new Set()
    this.trail = []
    this.clickTarget = null
    this.cam = { x: 0, y: 0 }
    this.t = 0
    this.lastSend = 0
    this.lastSent = ''
    this.filter = null
    this.bindInput()
    this.resize()
    this.mm = this.buildMinimapBase()
  }

  // ---------- state from server ----------
  welcome(msg) {
    this.me = { ...msg.you, vx: 0, vy: 0, moving: false }
    this.cam.x = this.me.x - this.vw / 2
    this.cam.y = this.me.y - this.vh / 2
    this.trail = [{ x: this.me.x, y: this.me.y }]
    this.players.clear()
    for (const p of msg.players) this.addPlayer(p)
    this.animals.clear()
    for (const a of msg.animals) this.upsertAnimal(a)
  }

  addPlayer(p) {
    this.players.set(p.id, { ...p, dx: p.x, dy: p.y })
  }

  movePlayer(m) {
    const p = this.players.get(m.id)
    if (!p) return
    Object.assign(p, { x: m.x, y: m.y, dir: m.dir, moving: m.moving })
    for (const pet of m.pets) {
      const a = this.animals.get(pet.id)
      if (a) Object.assign(a, { x: pet.x, y: pet.y, dir: pet.dir })
    }
  }

  upsertAnimal(a) {
    const cur = this.animals.get(a.id)
    if (cur) {
      const mine = cur.owner === this.me?.id && a.owner === this.me?.id
      Object.assign(cur, mine ? { ...a, x: cur.x, y: cur.y, dir: cur.dir } : a)
      if (a.status !== 'following') { cur.dx = a.x; cur.dy = a.y }
    } else {
      this.animals.set(a.id, { ...a, dx: a.x, dy: a.y, phase: Math.random() * 10, pop: 0 })
    }
    this.syncPets()
  }

  removeAnimal(id) {
    this.animals.delete(id)
    this.syncPets()
  }

  myPets() {
    return [...this.animals.values()].filter((a) => a.owner === this.me?.id && a.status === 'following')
  }

  syncPets() {
    this.ui.pets = this.myPets().map((a) => ({ id: a.id, name: a.name, breed: a.breed, species: a.species, price: a.price }))
  }

  // ---------- input ----------
  bindInput() {
    this.onKey = (e) => {
      if (e.target.closest?.('input, textarea, dialog')) return
      const k = e.key.toLowerCase()
      if (e.type === 'keydown') {
        if (['arrowup', 'arrowdown', 'arrowleft', 'arrowright', ' '].includes(k)) e.preventDefault()
        this.keys.add(k)
        this.clickTarget = null
        if (k === 'e' && !e.repeat) this.ui.onAction?.()
        if (k === 'r' && !e.repeat) this.ui.onReserve?.()
      } else this.keys.delete(k)
    }
    window.addEventListener('keydown', this.onKey)
    window.addEventListener('keyup', this.onKey)
    window.addEventListener('blur', () => this.keys.clear())
    this.onResize = () => this.resize()
    window.addEventListener('resize', this.onResize)
    this.canvas.addEventListener('pointerdown', (e) => {
      const r = this.canvas.getBoundingClientRect()
      const x = e.clientX - r.left + this.cam.x, y = e.clientY - r.top + this.cam.y
      const hit = this.animalAt(x, y)
      if (hit && this.me && Math.hypot(hit.dx - this.me.x, hit.dy - this.me.y) < NEAR * 1.6) {
        this.ui.focusId = hit.id
        this.ui.onAction?.(hit.id)
        return
      }
      this.clickTarget = { x, y }
    })
  }

  destroy() {
    cancelAnimationFrame(this.raf)
    window.removeEventListener('keydown', this.onKey)
    window.removeEventListener('keyup', this.onKey)
    window.removeEventListener('resize', this.onResize)
  }

  resize() {
    const dpr = window.devicePixelRatio || 1
    this.vw = this.canvas.clientWidth
    this.vh = this.canvas.clientHeight
    this.canvas.width = this.vw * dpr
    this.canvas.height = this.vh * dpr
    this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
    this.ctx.imageSmoothingEnabled = false
  }

  animalAt(x, y) {
    let best = null, bd = 60
    for (const a of this.animals.values()) {
      const d = Math.hypot(a.dx - x, a.dy - 20 - y)
      if (d < bd) { bd = d; best = a }
    }
    return best
  }

  // ---------- loop ----------
  start() {
    let last = performance.now()
    const frame = (now) => {
      const dt = Math.min(0.05, (now - last) / 1000)
      last = now
      this.update(dt, now)
      this.render()
      this.raf = requestAnimationFrame(frame)
    }
    this.raf = requestAnimationFrame(frame)
  }

  update(dt, now) {
    this.t += dt
    const me = this.me
    if (!me) return
    let ix = 0, iy = 0
    const k = this.keys
    if (k.has('arrowleft') || k.has('a') || k.has('q')) ix -= 1
    if (k.has('arrowright') || k.has('d')) ix += 1
    if (k.has('arrowup') || k.has('w') || k.has('z')) iy -= 1
    if (k.has('arrowdown') || k.has('s')) iy += 1
    if (!ix && !iy && this.clickTarget) {
      const dx = this.clickTarget.x - me.x, dy = this.clickTarget.y - me.y
      const d = Math.hypot(dx, dy)
      if (d < 8) this.clickTarget = null
      else { ix = dx / d; iy = dy / d }
    }
    const len = Math.hypot(ix, iy)
    me.moving = len > 0
    if (me.moving) {
      const vx = (ix / len) * SPEED * dt, vy = (iy / len) * SPEED * dt
      const W = this.world
      const fits = (x, y) => W.walkable(x, y) && W.walkable(x - 12, y) && W.walkable(x + 12, y)
      const stuck = !fits(me.x, me.y) // never trap a visitor who ended up inside an obstacle
      const ok = (x, y) => stuck || fits(x, y)
      let moved = false
      if (ok(me.x + vx, me.y)) { me.x += vx; moved = true }
      if (ok(me.x, me.y + vy)) { me.y += vy; moved = true }
      if (!moved) this.clickTarget = null
      if (ix) me.dir = ix > 0 ? 1 : -1
      const lastP = this.trail[this.trail.length - 1]
      if (Math.hypot(me.x - lastP.x, me.y - lastP.y) > 6) {
        this.trail.push({ x: me.x, y: me.y })
        if (this.trail.length > 200) this.trail.shift()
      }
    }

    // my pets walk along my trail
    this.myPets().forEach((a, i) => {
      const target = this.trailPoint(FOLLOW_GAP * (i + 1))
      const f = damp(6, dt)
      const nx = a.x + (target.x - a.x) * f
      if (Math.abs(nx - a.x) > 0.3) a.dir = nx > a.x ? 1 : -1
      a.x = nx
      a.y += (target.y - a.y) * f
    })

    // smooth everything shown on screen
    for (const p of this.players.values()) {
      const f = damp(12, dt)
      p.dx += (p.x - p.dx) * f
      p.dy += (p.y - p.dy) * f
    }
    for (const a of this.animals.values()) {
      const f = damp(a.owner === me.id ? 30 : 10, dt)
      a.dx += (a.x - a.dx) * f
      a.dy += (a.y - a.dy) * f
      a.pop = Math.min(1, a.pop + dt * 3)
    }

    // smooth camera, clamped to the map
    const tx = Math.max(0, Math.min(this.world.pxW - this.vw, me.x - this.vw / 2))
    const ty = Math.max(0, Math.min(this.world.pxH - this.vh, me.y - this.vh / 2))
    const cf = damp(4.5, dt)
    this.cam.x += (tx - this.cam.x) * cf
    this.cam.y += (ty - this.cam.y) * cf

    this.updateUi()

    if (now - this.lastSend > 1000 / SEND_HZ) {
      const pets = this.myPets().map((a) => ({ id: a.id, x: Math.round(a.x), y: Math.round(a.y), dir: a.dir }))
      const msg = { type: 'move', x: Math.round(me.x), y: Math.round(me.y), dir: me.dir, moving: me.moving, pets }
      const sig = JSON.stringify(msg)
      if (sig !== this.lastSent) { this.net.send(msg); this.lastSent = sig }
      this.lastSend = now
    }
  }

  trailPoint(dist) {
    let acc = 0
    for (let i = this.trail.length - 1; i > 0; i--) {
      const a = this.trail[i], b = this.trail[i - 1]
      const seg = Math.hypot(a.x - b.x, a.y - b.y)
      if (acc + seg >= dist) {
        const t = (dist - acc) / seg
        return { x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t }
      }
      acc += seg
    }
    return this.trail[0]
  }

  updateUi() {
    const me = this.me
    let focus = null, bd = NEAR
    for (const a of this.animals.values()) {
      if (a.owner === me.id) continue
      const d = Math.hypot(a.dx - me.x, a.dy - me.y)
      if (d < bd) { bd = d; focus = a }
    }
    const ui = this.ui
    if (focus) {
      ui.focus = {
        id: focus.id, name: focus.name, species: focus.species, breed: focus.breed, age: focus.age_months,
        price: focus.price, status: focus.status, mine: false, reservedUntil: focus.reserved_until,
        ownerName: focus.owner ? this.players.get(focus.owner)?.nickname : null,
        sx: focus.dx - this.cam.x, sy: focus.dy - this.cam.y - 70,
      }
    } else if (ui.focus) ui.focus = null
    const inShop = this.world.inShop(me.x, me.y)
    if (ui.inShop !== inShop) ui.inShop = inShop
    ui.online = this.players.size + 1
    ui.available = [...this.animals.values()].filter((a) => a.status === 'available').length
  }

  // ---------- render ----------
  render() {
    const { ctx, cam, world } = this
    const { images, feet } = this.assets
    ctx.fillStyle = this.assets.palette.water
    ctx.fillRect(0, 0, this.vw, this.vh)
    const c = { x: Math.round(cam.x), y: Math.round(cam.y) }
    world.drawGround(ctx, c, this.vw, this.vh)
    world.drawShop(ctx, c, this.colors)

    // y-sorted drawables in view
    const items = []
    const inView = (x, y, m = 200) => x > c.x - m && x < c.x + this.vw + m && y > c.y - m && y < c.y + this.vh + m * 1.5
    for (const o of world.objects) if (inView(o.x, o.y)) items.push({ y: o.y, k: 0, o })
    for (const o of world.shopDecor) if (inView(o.x, o.y)) items.push({ y: o.y, k: 0, o })
    for (const a of this.animals.values()) if (inView(a.dx, a.dy)) items.push({ y: a.dy, k: 1, a })
    for (const p of this.players.values()) if (inView(p.dx, p.dy)) items.push({ y: p.dy, k: 2, p })
    if (this.me) items.push({ y: this.me.y, k: 2, p: { ...this.me, dx: this.me.x, dy: this.me.y }, self: true })
    items.sort((a, b) => a.y - b.y)

    for (const it of items) {
      if (it.k === 0) {
        // fade foliage that hides me
        const me = this.me
        const near = me && Math.abs(it.o.x - me.x) < 50 && me.y < it.o.y && it.o.y - me.y < 140 && it.o.r
        drawObject(ctx, images, it.o.kind, it.o.x, it.o.y, c, near ? 0.55 : 1)
      } else if (it.k === 1) this.drawAnimal(it.a, c, images, feet)
      else this.drawPlayer(it.p, c, images, feet, it.self)
    }
    for (const p of this.players.values()) this.label(p.nickname, p.dx - c.x, p.dy - c.y - 66, false)
    if (this.me) this.label('Vous', this.me.x - c.x, this.me.y - c.y - 66, true)
    if (this.ui.focus) this.ring(this.animals.get(this.ui.focus.id), c)
    this.drawMinimap()
  }

  drawAnimal(a, c, images, feet) {
    const d = ANIMALS[a.sprite]
    if (!d) return
    const dim = this.filter && a.species !== this.filter && a.status === 'available'
    const frame = Math.floor((this.t + a.phase) * d.fps) % d.n
    const w = d.fw * d.s, h = d.fh * d.s
    const sc = 0.4 + 0.6 * easeOutBack(a.pop)
    const x = Math.round(a.dx - c.x), y = Math.round(a.dy - c.y)
    // shadow
    this.shadow(x, y, 18)
    this.ctx.save()
    this.ctx.globalAlpha = dim ? 0.3 : 1
    this.ctx.translate(x, y)
    this.ctx.scale(a.dir * sc, sc)
    this.ctx.drawImage(images[d.img], frame * d.fw, d.y, d.fw, d.fh, -w / 2, -feet[a.sprite] * d.s, w, h)
    this.ctx.restore()
    if (a.status === 'reserved') this.tag('Réservé', x, y - 62, this.colors.action)
    if (this.filter && a.species === this.filter && a.status === 'available') {
      this.ctx.fillStyle = this.colors.orange
      const bob = Math.sin(this.t * 5) * 3
      this.ctx.beginPath(); this.ctx.moveTo(x - 7, y - 64 + bob); this.ctx.lineTo(x + 7, y - 64 + bob); this.ctx.lineTo(x, y - 54 + bob); this.ctx.fill()
    }
  }

  drawPlayer(p, c, images, feet) {
    const img = images[p.skin]
    if (!img) return
    const frame = p.moving ? 8 + (Math.floor(this.t * 12) % 8) : Math.floor(this.t * 7) % 8
    const s = 2, x = Math.round(p.dx - c.x), y = Math.round(p.dy - c.y)
    this.shadow(x, y, 16)
    this.ctx.save()
    this.ctx.translate(x, y)
    this.ctx.scale(p.dir, 1)
    this.ctx.drawImage(img, frame * 64, 0, 64, 64, -64, -feet[p.skin] * s, 128, 128)
    this.ctx.restore()
  }

  shadow(x, y, rx) {
    const ctx = this.ctx
    ctx.globalAlpha = 0.22
    ctx.fillStyle = this.colors.green
    ctx.beginPath(); ctx.ellipse(x, y, rx, 6, 0, 0, Math.PI * 2); ctx.fill()
    ctx.globalAlpha = 1
  }

  label(text, x, y, self) {
    const ctx = this.ctx
    ctx.font = `600 13px ${this.colors.body}`
    const w = ctx.measureText(text).width + 14
    ctx.fillStyle = self ? this.colors.action : 'rgba(255,255,255,0.9)'
    ctx.beginPath(); ctx.roundRect(x - w / 2, y - 11, w, 22, 11); ctx.fill()
    ctx.fillStyle = self ? '#fff' : this.colors.ink
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle'
    ctx.fillText(text, x, y + 1)
  }

  tag(text, x, y, bg) {
    const ctx = this.ctx
    ctx.font = `700 12px ${this.colors.body}`
    const w = ctx.measureText(text).width + 12
    ctx.fillStyle = bg
    ctx.beginPath(); ctx.roundRect(x - w / 2, y - 10, w, 20, 6); ctx.fill()
    ctx.fillStyle = '#fff'
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle'
    ctx.fillText(text, x, y + 1)
  }

  ring(a, c) {
    if (!a) return
    const ctx = this.ctx
    ctx.strokeStyle = this.colors.orange
    ctx.lineWidth = 3
    ctx.setLineDash([6, 5])
    ctx.lineDashOffset = -this.t * 20
    ctx.beginPath(); ctx.ellipse(a.dx - c.x, a.dy - c.y, 30, 11, 0, 0, Math.PI * 2); ctx.stroke()
    ctx.setLineDash([])
  }

  // ---------- minimap ----------
  buildMinimapBase() {
    const W = this.world, k = 2
    const c = document.createElement('canvas')
    c.width = W.width * k; c.height = W.height * k
    const g = c.getContext('2d')
    for (let y = 0; y < W.height; y++) {
      for (let x = 0; x < W.width; x++) {
        g.fillStyle = W.grid[y][x] ? this.assets.palette.water : this.assets.palette.grass
        g.fillRect(x * k, y * k, k, k)
      }
    }
    const s = W.shop, f = k / W.tile
    g.fillStyle = this.colors.green
    g.fillRect(s.x * f, s.y * f, s.w * f, s.h * f)
    return { canvas: c, f }
  }

  drawMinimap() {
    const m = this.minimap
    if (!m || !this.me) return
    const g = m.getContext('2d')
    const { canvas, f } = this.mm
    g.drawImage(canvas, 0, 0, m.width, m.height)
    const sx = m.width / canvas.width
    const P = (x, y) => [x * f * sx, y * f * sx]
    for (const a of this.animals.values()) {
      if (a.status !== 'available') continue
      if (this.filter && a.species !== this.filter) continue
      const [x, y] = P(a.dx, a.dy)
      g.fillStyle = this.colors.orange
      g.fillRect(x - 2, y - 2, 4, 4)
    }
    for (const p of this.players.values()) {
      const [x, y] = P(p.dx, p.dy)
      g.fillStyle = '#fff'
      g.beginPath(); g.arc(x, y, 3, 0, 7); g.fill()
    }
    const [x, y] = P(this.me.x, this.me.y)
    g.fillStyle = this.colors.action
    g.strokeStyle = '#fff'
    g.lineWidth = 2
    g.beginPath(); g.arc(x, y, 4.5, 0, 7); g.fill(); g.stroke()
    const [vx, vy] = P(this.cam.x, this.cam.y)
    g.strokeStyle = 'rgba(255,255,255,0.8)'
    g.lineWidth = 1
    g.strokeRect(vx, vy, this.vw * f * sx, this.vh * f * sx)
  }
}

function easeOutBack(t) {
  const c1 = 1.70158, c3 = c1 + 1
  return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2
}
