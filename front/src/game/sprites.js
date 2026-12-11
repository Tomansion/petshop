// Sprite definitions: sheet key, frame size, frame count, row offset, draw scale, fps.
export const SCALE = 3 // ground tiles are 16px drawn at 3x -> 48 world px

export const ANIMALS = {
  dalmatian: { img: 'dogs', fw: 64, fh: 64, y: 0, n: 7, s: 2, fps: 8 },
  labrador: { img: 'dogs', fw: 64, fh: 64, y: 64, n: 7, s: 2, fps: 4 },
  husky: { img: 'dogs', fw: 64, fh: 64, y: 128, n: 6, s: 2, fps: 8 },
  rottweiler: { img: 'dogs', fw: 64, fh: 64, y: 192, n: 6, s: 2, fps: 8 },
  golden: { img: 'golden', fw: 64, fh: 64, y: 0, n: 11, s: 2, fps: 8 },
  dachshund: { img: 'sleepdog', fw: 64, fh: 64, y: 0, n: 8, s: 2, fps: 4 },
  tabby: { img: 'jumpcat', fw: 32, fh: 32, y: 0, n: 13, s: 2.5, fps: 8 },
  siamese: { img: 'retrocats', fw: 64, fh: 64, y: 0, n: 4, s: 1.2, fps: 4 },
  angora: { img: 'retrocats', fw: 64, fh: 64, y: 72, n: 2, s: 1.2, fps: 3 },
  rabbit: { img: 'rabbit', fw: 32, fh: 32, y: 0, n: 11, s: 2.5, fps: 10 },
  pig: { img: 'pig', fw: 64, fh: 64, y: 0, n: 4, s: 1.6, fps: 4 },
  frog: { img: 'frog', fw: 32, fh: 32, y: 0, n: 4, s: 1.6, fps: 5 },
  bird: { img: 'bird', fw: 16, fh: 16, y: 0, n: 8, s: 3, fps: 12 },
}

// Static decor (Props sheet only): source rect + scale
export const OBJECTS = {
  tree: { img: 'props', sx: 3, sy: 64, sw: 26, sh: 30, s: 3 },
  pine: { img: 'props', sx: 38, sy: 64, sw: 21, sh: 30, s: 3 },
  rock: { img: 'props', sx: 82, sy: 49, sw: 12, sh: 12, s: 3 },
  bush: { img: 'props', sx: 66, sy: 51, sw: 12, sh: 8, s: 3 },
  cat_tree: { img: 'retrocats', sx: 5, sy: 255, sw: 88, sh: 168, s: 1 },
  bowl: { img: 'retrocats', sx: 8, sy: 205, sw: 48, sh: 40, s: 1 },
  bag: { img: 'retrocats', sx: 215, sy: 265, sw: 45, sh: 62, s: 1 },
  fence: { img: 'props', sx: 3, sy: 0, sw: 42, sh: 46, s: 3 },
}

// Pieces of the Props sheet used by the map
export const PIECES = {
  bridge_v: { sx: 48, sy: 0, sw: 16, sh: 40 }, // crosses a horizontal canal
  bridge_h: { sx: 6, sy: 48, sw: 34, sh: 16 }, // crosses a vertical canal
  fence_h: { sx: 12, sy: 0, sw: 16, sh: 9 },
  fence_v: { sx: 3, sy: 12, sw: 7, sh: 16 },
}

export const LIGHT = { img: 'light', fw: 24, fh: 96, n: 8, s: 2, fps: 12, life: 1.3 }

export const SHEETS = ['grass', 'lake', 'props', 'light', 'dogs', 'golden', 'sleepdog', 'jumpcat',
  'rabbit', 'pig', 'frog', 'bird', 'retrocats']

export const GRASS_VARIANTS = [[12, 3], [13, 3], [12, 4], [13, 4], [12, 3], [13, 4], [14, 3], [15, 4], [14, 4], [15, 3]]
