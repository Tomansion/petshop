import { GRASS_VARIANTS, OBJECTS, PIECES, SCALE } from './sprites'

const CHUNK = 16 // tiles per cached chunk

export class World {
  constructor(data, assets) {
    Object.assign(this, data)
    this.assets = assets
    this.pxW = this.width * this.tile
    this.pxH = this.height * this.tile
    this.chunks = new Map()
    const s = this.shop
    const t = 22 // wall thickness
    const door = this.tile * 3
    const mid = s.x + s.w / 2
    this.walls = [
      { x: s.x, y: s.y, w: s.w, h: t },
      { x: s.x, y: s.y, w: t, h: s.h },
      { x: s.x + s.w - t, y: s.y, w: t, h: s.h },
      { x: s.x, y: s.y + s.h - t, w: s.w / 2 - door / 2, h: t },
      { x: mid + door / 2, y: s.y + s.h - t, w: s.w / 2 - door / 2, h: t },
    ]
    this.door = { x: mid - door / 2, w: door }
    // shop decor (not solid)
    this.shopDecor = [
      { kind: 'cat_tree', x: s.x + 70, y: s.y + s.h - 50 },
      { kind: 'bag', x: s.x + s.w - 60, y: s.y + s.h - 50 },
      { kind: 'bowl', x: s.x + s.w - 120, y: s.y + s.h - 40 },
      { kind: 'bowl', x: s.x + 150, y: s.y + s.h - 40 },
    ]
  }

  // water for drawing (bridges sit on water)
  water(tx, ty) {
    if (tx < 0 || ty < 0 || tx >= this.width || ty >= this.height) return true
    return this.grid[ty][tx] !== 0
  }

  blocked(tx, ty) {
    if (tx < 0 || ty < 0 || tx >= this.width || ty >= this.height) return true
    return this.grid[ty][tx] === 1
  }

  walkable(x, y) {
    if (this.blocked(Math.floor(x / this.tile), Math.floor(y / this.tile))) return false
    for (const f of this.fences) {
      const hit = f.dir === 'h'
        ? x >= f.x && x < f.x + f.w && y >= f.y + 14 && y < f.y + 40
        : x >= f.x + 12 && x < f.x + 36 && y >= f.y && y < f.y + f.h
      if (hit) return false
    }
    for (const o of this.objects) {
      if (o.r && (o.x - x) ** 2 + (o.y - y) ** 2 < o.r * o.r) return false
    }
    for (const w of this.walls) {
      if (x > w.x && x < w.x + w.w && y > w.y && y < w.y + w.h) return false
    }
    return true
  }

  inShop(x, y) {
    const s = this.shop
    return x >= s.x && x <= s.x + s.w && y >= s.y && y <= s.y + s.h
  }

  // ---- ground rendering, cached by chunk ----
  chunk(cx, cy) {
    const key = `${cx},${cy}`
    let c = this.chunks.get(key)
    if (c) return c
    const T = this.tile
    c = document.createElement('canvas')
    c.width = c.height = CHUNK * T
    const g = c.getContext('2d')
    g.imageSmoothingEnabled = false
    const { grass, lake } = this.assets.images
    for (let j = 0; j < CHUNK; j++) {
      for (let i = 0; i < CHUNK; i++) {
        const tx = cx * CHUNK + i, ty = cy * CHUNK + j
        if (tx >= this.width || ty >= this.height) continue
        const h = (tx * 73856093) ^ (ty * 19349663)
        const v = GRASS_VARIANTS[Math.abs(h) % GRASS_VARIANTS.length]
        g.drawImage(grass, v[0] * 16, v[1] * 16, 16, 16, i * T, j * T, T, T)
        if (this.water(tx, ty)) {
          const W = (dx, dy) => this.water(tx + dx, ty + dy)
          const n = W(0, -1), e = W(1, 0), s = W(0, 1), w = W(-1, 0)
          const m = n * 1 + (n && e && W(1, -1)) * 2 + e * 4 + (s && e && W(1, 1)) * 8 +
            s * 16 + (s && w && W(-1, 1)) * 32 + w * 64 + (n && w && W(-1, -1)) * 128
          const at = this.assets.autotile[m] || this.assets.autotile[255]
          g.drawImage(lake, at[0] * 16, at[1] * 16, 16, 16, i * T, j * T, T, T)
        }
      }
    }
    // bridges, drawn once from their top/left tile (may overhang the tile)
    const { props } = this.assets.images
    for (let j = -1; j < CHUNK; j++) {
      for (let i = -1; i < CHUNK; i++) {
        const tx = cx * CHUNK + i, ty = cy * CHUNK + j
        if (tx < 0 || ty < 0 || tx >= this.width || ty >= this.height || this.grid[ty][tx] !== 2) continue
        const down = ty + 1 < this.height && this.grid[ty + 1][tx] === 2
        const right = tx + 1 < this.width && this.grid[ty][tx + 1] === 2
        if (down) {
          const p = PIECES.bridge_v
          g.drawImage(props, p.sx, p.sy, p.sw, p.sh, i * T, j * T - 4 * SCALE, p.sw * SCALE, p.sh * SCALE)
        } else if (right) {
          const p = PIECES.bridge_h
          g.drawImage(props, p.sx, p.sy, p.sw, p.sh, i * T - SCALE, j * T, p.sw * SCALE, p.sh * SCALE)
        }
      }
    }
    this.chunks.set(key, c)
    return c
  }

  drawGround(ctx, cam, vw, vh) {
    const size = CHUNK * this.tile
    const x0 = Math.floor(cam.x / size), y0 = Math.floor(cam.y / size)
    const x1 = Math.floor((cam.x + vw) / size), y1 = Math.floor((cam.y + vh) / size)
    for (let cy = y0; cy <= y1; cy++) {
      for (let cx = x0; cx <= x1; cx++) {
        if (cx < 0 || cy < 0 || cx * CHUNK >= this.width || cy * CHUNK >= this.height) continue
        ctx.drawImage(this.chunk(cx, cy), Math.round(cx * size - cam.x), Math.round(cy * size - cam.y))
      }
    }
  }

  // Fence drawn as a 9-slice of the props frame, with a gap for the door.
  drawShop(ctx, cam, colors) {
    const s = this.shop
    const img = this.assets.images.props
    const f = OBJECTS.fence
    const c = 8, S = SCALE // corner size in source px
    const ox = s.x - cam.x, oy = s.y - cam.y
    ctx.fillStyle = colors.floor
    ctx.fillRect(ox + 12, oy + 12, s.w - 24, s.h - 24)
    const piece = (sx, sy, sw, sh, dx, dy, dw, dh) =>
      ctx.drawImage(img, f.sx + sx, f.sy + sy, sw, sh, Math.round(ox + dx), Math.round(oy + dy), dw, dh)
    const midW = f.sw - 2 * c, midH = f.sh - 2 * c
    const cw = c * S
    // corners
    piece(0, 0, c, c, 0, 0, cw, cw)
    piece(f.sw - c, 0, c, c, s.w - cw, 0, cw, cw)
    piece(0, f.sh - c, c, c, 0, s.h - cw, cw, cw)
    piece(f.sw - c, f.sh - c, c, c, s.w - cw, s.h - cw, cw, cw)
    // edges, tiled
    for (let x = cw; x < s.w - cw; x += midW * S) {
      const w = Math.min(midW * S, s.w - cw - x)
      piece(c, 0, w / S, c, x, 0, w, cw)
      const inDoor = s.x + x + w > this.door.x && s.x + x < this.door.x + this.door.w
      if (!inDoor) piece(c, f.sh - c, w / S, c, x, s.h - cw, w, cw)
    }
    for (let y = cw; y < s.h - cw; y += midH * S) {
      const h = Math.min(midH * S, s.h - cw - y)
      piece(0, c, c, h / S, 0, y, cw, h)
      piece(f.sw - c, c, c, h / S, s.w - cw, y, cw, h)
    }
    // sign
    const sw = 260, sh = 46, sx = ox + s.w / 2 - sw / 2, sy = oy - 30
    ctx.fillStyle = colors.green
    ctx.beginPath(); ctx.roundRect(sx, sy, sw, sh, 10); ctx.fill()
    ctx.fillStyle = colors.paper
    ctx.font = `700 24px ${colors.display}`
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle'
    ctx.fillText('Boutique Pattoune', sx + sw / 2, sy + sh / 2 + 1)
  }
}

export function drawFence(ctx, img, f, cam) {
  const p = f.dir === 'h' ? PIECES.fence_h : PIECES.fence_v
  const w = p.sw * SCALE, h = p.sh * SCALE
  if (f.dir === 'h') {
    ctx.drawImage(img, p.sx, p.sy, p.sw, p.sh, Math.round(f.x - cam.x), Math.round(f.y + 12 - cam.y), w, h)
  } else {
    ctx.drawImage(img, p.sx, p.sy, p.sw, p.sh, Math.round(f.x + 14 - cam.x), Math.round(f.y - cam.y), w, h)
  }
}

export function drawObject(ctx, images, kind, x, y, cam, alpha = 1) {
  const d = OBJECTS[kind]
  if (!d) return
  const w = d.sw * d.s, h = d.sh * d.s
  ctx.globalAlpha = alpha
  ctx.drawImage(images[d.img], d.sx, d.sy, d.sw, d.sh,
    Math.round(x - w / 2 - cam.x), Math.round(y - h + 6 - cam.y), w, h)
  ctx.globalAlpha = 1
}
