import { ANIMALS, SHEETS } from './sprites'

function load(src) {
  return new Promise((resolve, reject) => {
    const img = new Image()
    img.onload = () => resolve(img)
    img.onerror = () => reject(new Error(`Image introuvable : ${src}`))
    img.src = src
  })
}

// Lowest opaque row of a frame, so sprites stand on their feet at (x, y).
function footOf(img, sx, sy, fw, fh) {
  const c = document.createElement('canvas')
  c.width = fw; c.height = fh
  const ctx = c.getContext('2d')
  ctx.drawImage(img, sx, sy, fw, fh, 0, 0, fw, fh)
  const d = ctx.getImageData(0, 0, fw, fh).data
  for (let y = fh - 1; y >= 0; y--) {
    for (let x = 0; x < fw; x++) if (d[(y * fw + x) * 4 + 3] > 0) return y + 1
  }
  return fh
}

export async function loadAssets() {
  const manifest = await (await fetch('/assets/manifest.json')).json()
  const images = {}
  await Promise.all([
    ...SHEETS.map(async (k) => { images[k] = await load(`/assets/${k}.png`) }),
    ...manifest.skins.map(async (k) => { images[k] = await load(`/assets/${k}`) }),
  ])
  const feet = {}
  for (const [k, d] of Object.entries(ANIMALS)) feet[k] = footOf(images[d.img], 0, d.y, d.fw, d.fh)
  for (const k of manifest.skins) feet[k] = footOf(images[k], 0, 0, 64, 64)
  // world colours come from the tiles themselves (water, grass) for the minimap and background
  const pick = (img, x, y) => {
    const c = document.createElement('canvas'); c.width = c.height = 1
    const g = c.getContext('2d'); g.drawImage(img, x, y, 1, 1, 0, 0, 1, 1)
    const [r, gr, b] = g.getImageData(0, 0, 1, 1).data
    return `rgb(${r} ${gr} ${b})`
  }
  const deep = manifest.autotile['255']
  const palette = { water: pick(images.lake, deep[0] * 16 + 8, deep[1] * 16 + 8), grass: pick(images.grass, 12 * 16 + 4, 3 * 16 + 4) }
  return { images, feet, autotile: manifest.autotile, palette }
}
