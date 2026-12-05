// Procedural 16x16 pixel sprites for equipment, rendered as crisp SVG.
// Shapes use palette letters; the rarity decides the colours and the item's seed adds small variations.
//   a/b/c  rarity colour (light / mid / dark)   g/h  accent metal (light / dark)
//   w/v    wood or leather (light / dark)       e    gem (hue from the seed)
//   x      white highlight                      .    empty; outlines are added automatically

const S = 16

const PALETTES = {
  N: { a: '#f2f4f7', b: '#c3c9d3', c: '#8a92a1', g: '#d4b27a', h: '#94703f' },
  R: { a: '#dcebff', b: '#7fb0f0', c: '#3e6fc4', g: '#e3e7ee', h: '#9aa2b3' },
  SR: { a: '#efe6ff', b: '#b39cff', c: '#6f50d8', g: '#f2c14e', h: '#b7862a' },
  SSR: { a: '#fff4c9', b: '#f2c45a', c: '#b9842a', g: '#b9a2ff', h: '#6f50d8' },
  UR: { a: '#fff', b: '#fff', c: '#fff', g: '#fff2b0', h: '#e0a83a' },
}
const COMMON = { w: '#a8743f', v: '#6b4527', x: '#ffffff', o: '#2a2140' }

function grid() {
  return Array.from({ length: S }, () => Array(S).fill('.'))
}

function put(g, x, y, c, force = true) {
  if (x < 0 || y < 0 || x >= S || y >= S) return
  if (force || g[y][x] === '.') g[y][x] = c
}

function fromRows(rows) {
  const g = grid()
  rows.forEach((row, y) => [...row].forEach((c, x) => put(g, x, y, c)))
  return g
}

// A straight blade along the anti-diagonal, tip at the top right.
function diagSword(g, { blade, width, guard, grip, pommel, start = 13, wrap = false, cup = false }) {
  const edge = width === 2 ? ['x', 'b'] : width === 3 ? ['a', 'b', 'c'] : ['a', 'b', 'b', 'c']
  for (let t = 0; t < blade; t++) {
    const x = start - t
    const y = 1 + t
    if (t === 0) {
      put(g, x, y, 'x')
      continue
    }
    edge.forEach((c, i) => put(g, x + i, y, t === 1 && i > 0 ? 'a' : c))
    if (width > 2 && t > 1 && t < blade - 1) put(g, x + 1, y, 'x')
  }
  const cx = start - blade + 1 + Math.floor(width / 2)
  const cy = 1 + blade
  if (cup) {
    for (const [dx, dy] of [[-1, -1], [0, -1], [1, -1], [-1, 0], [1, 0], [-1, 1], [0, 1], [1, 1], [2, 0], [0, 2]]) {
      put(g, cx + dx, cy + dy, dy < 0 ? 'g' : 'h')
    }
    put(g, cx, cy, 'e')
  } else {
    for (let k = -guard; k <= guard; k++) {
      put(g, cx + k, cy + k, Math.abs(k) === guard ? 'h' : 'g')
      put(g, cx + k + 1, cy + k, 'h', false)
    }
  }
  for (let j = 1; j <= grip; j++) {
    put(g, cx - j, cy + j, wrap && j % 2 ? 'x' : 'w')
    put(g, cx - j + 1, cy + j, 'v', false)
  }
  const px = cx - grip - 1
  const py = cy + grip + 1
  if (pommel === 'gem') {
    put(g, px, py, 'e')
    put(g, px - 1, py, 'g')
    put(g, px, py + 1, 'h')
  } else if (pommel) {
    put(g, px, py, 'g')
    put(g, px - 1, py + 1, 'h')
    put(g, px, py + 1, 'h')
    put(g, px - 1, py, 'g')
  }
  return g
}

const BUILDERS = {
  one_handed: (v) => diagSword(grid(), { blade: 8, width: 3, guard: 2, grip: 2, pommel: v % 2 ? 'gem' : 'ball' }),
  two_handed: (v) => diagSword(grid(), { blade: 9, width: 4, guard: 3, grip: 2, pommel: v % 2 ? 'gem' : 'ball', start: 12 }),
  rapier: () => diagSword(grid(), { blade: 10, width: 2, guard: 1, grip: 2, pommel: 'ball', cup: true, start: 14 }),
  katana: (v) => {
    const g = grid()
    // gently curved blade
    const path = [[14, 1], [13, 2], [12, 3], [12, 4], [11, 5], [10, 6], [9, 7], [8, 8], [7, 9]]
    path.forEach(([x, y], i) => {
      put(g, x, y, i === 0 ? 'x' : 'a')
      if (i > 0) put(g, x + 1, y, 'c')
      if (i > 1 && i < path.length - 1) put(g, x - 1, y, 'x', false)
    })
    for (const [dx, dy] of [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, -1]]) put(g, 6 + dx, 10 + dy, 'g')
    put(g, 6, 10, 'h')
    for (let j = 1; j <= 3; j++) {
      put(g, 6 - j, 10 + j, j % 2 ? 'x' : 'v')
      put(g, 7 - j, 10 + j, 'v', false)
    }
    put(g, 2, 14, v % 2 ? 'e' : 'g')
    return g
  },
  spear: (v) => {
    const g = grid()
    for (let t = 0; t < 4; t++) {
      put(g, 13 - t, 1 + t, t === 0 ? 'x' : 'a')
      put(g, 14 - t, 1 + t, t === 0 ? 'a' : 'b')
      put(g, 14 - t, 2 + t, 'c')
      put(g, 12 - t, 2 + t, t < 3 ? 'x' : 'a')
    }
    put(g, 14, 1, 'x')
    put(g, 9, 5, 'g')
    put(g, 10, 6, 'h')
    put(g, 9, 6, 'g')
    put(g, 8, 5, 'h')
    for (let t = 0; t < 7; t++) {
      put(g, 8 - t, 7 + t, 'w')
      put(g, 9 - t, 7 + t, 'v', false)
    }
    if (v % 2) {
      put(g, 6, 8, 'e')
      put(g, 7, 8, 'e')
    }
    return g
  },
  sword_shield: (v) => {
    const g = diagSword(grid(), { blade: 6, width: 3, guard: 2, grip: 2, pommel: null, start: 14 })
    const shield = [
      '...........',
      '.ggggggggg.',
      '.gaabhabbcg',
      '.gabbhbbcg.',
      '.ghhhhhhhg.',
      '.gabbhbbcg.',
      '.gabbhbbcg.',
      '..gabhbcg..',
      '..gbbhbcg..',
      '...gbhcg...',
      '....ghg....',
      '.....g.....',
    ]
    shield.forEach((row, y) => [...row].forEach((c, x) => c !== '.' && put(g, x, y + 3, c)))
    if (v % 2) put(g, 5, 7, 'e')
    return g
  },
  light_armor: () =>
    fromRows([
      '................',
      '................',
      '.....bb..bb.....',
      '...bbab..babb...',
      '..baab....baab..',
      '.bbabbb..bbbabc.',
      '.bbbbbbggbbbbcc.',
      '.cb.bbbggbbb.cc.',
      '.cc.bbbggbbb.cc.',
      '....bbbggbbb....',
      '....vvvhhvvv....',
      '....bbbbbbbc....',
      '....abbbbbcc....',
      '....cccccccc....',
    ]),
  heavy_armor: () =>
    fromRows([
      '................',
      '................',
      '..ccc......ccc..',
      '.cbaab....baabc.',
      '.cbbbbbggbbbbbc.',
      '.ccbabbggbbabcc.',
      '..c.babggbab.c..',
      '....babggbab....',
      '....babggbab....',
      '....bbbggbbb....',
      '....hhhhhhhh....',
      '....bbbaabbb....',
      '.....bbaabb.....',
      '......cccc......',
    ]),
  cloak: () =>
    fromRows([
      '................',
      '......bbbb......',
      '.....baaabb.....',
      '....babccbbb....',
      '....bacccccb....',
      '....bbccccbb....',
      '...bbbbggbbbb...',
      '...babbbbbbbbc..',
      '..babbbbbbbbbc..',
      '..babbcbbbcbbc..',
      '.babbbcbbbcbbcc.',
      '.babbbcbbbcbbbc.',
      '.bbbbbcbbbcbbbc.',
      '.cbcbccbcbccbcc.',
    ]),
  ring: () =>
    fromRows([
      '................',
      '................',
      '.......xa.......',
      '......xabc......',
      '......abbc......',
      '......gccg......',
      '....gg....hh....',
      '...gh......hh...',
      '...g........h...',
      '...g........h...',
      '...gh......hh...',
      '....gg....hh....',
      '.....gghhhh.....',
    ]),
  amulet: () =>
    fromRows([
      '................',
      '..h..........h..',
      '..h..........h..',
      '...h........h...',
      '...h........h...',
      '....h......h....',
      '.....h....h.....',
      '......hggh......',
      '......gxag......',
      '.....gxabcg.....',
      '.....gabbcg.....',
      '.....gbbccg.....',
      '......gccg......',
      '.......gg.......',
    ]),
  watch: () =>
    fromRows([
      '................',
      '.......gg.......',
      '......g..g......',
      '.......gg.......',
      '.....bbggbb.....',
      '....bxxxxxxc....',
      '...bxxxoxxxxc...',
      '...bxxxoxxxxc...',
      '...bxxxoooxxc...',
      '...bxxxxxxxxc...',
      '...bxxxxxxxxc...',
      '....cxxxxxxc....',
      '.....cccccc.....',
    ]),
  charm: () =>
    fromRows([
      '................',
      '.......gg.......',
      '......g..g......',
      '.......gg.......',
      '.....hhhhhh.....',
      '....abbbbbbc....',
      '....abxxxxbc....',
      '....abxeexbc....',
      '....abxxxxbc....',
      '....abxeexbc....',
      '....abxxxxbc....',
      '....abbbbbbc....',
      '....abggggbc....',
      '....bbbbbbcc....',
    ]),
  glasses: () =>
    fromRows([
      '................',
      '................',
      '................',
      '................',
      '................',
      '..cccc....cccc..',
      '.cxaaac..cxaaac.',
      'ccaaaaccccaaaacc',
      '.caaabc..caaabc.',
      '.cabbbc..cabbbc.',
      '..cccc....cccc..',
    ]),
  badge: () =>
    fromRows([
      '................',
      '....aab..aab....',
      '....abb..abb....',
      '.....abbabb.....',
      '......bccb......',
      '......gggg......',
      '.....gghhgg.....',
      '....ggheehhg....',
      '....gheeeehg....',
      '....ggheehhg....',
      '.....gghhgg.....',
      '......gggg......',
    ]),
}

function outline(g) {
  const out = []
  for (let y = 0; y < S; y++) {
    for (let x = 0; x < S; x++) {
      if (g[y][x] !== '.') continue
      const near = [[1, 0], [-1, 0], [0, 1], [0, -1]].some(([dx, dy]) => {
        const c = g[y + dy]?.[x + dx]
        return c && c !== '.' && c !== 'o'
      })
      if (near) out.push([x, y])
    }
  }
  out.forEach(([x, y]) => (g[y][x] = 'o'))
  return g
}

function hsl(h, s, l) {
  return `hsl(${Math.round(h) % 360} ${s}% ${l}%)`
}

function colorFor(c, x, y, rarity, seed) {
  if (c === 'e') return hsl((seed * 47) % 360, 78, 58)
  if (rarity === 'UR' && 'abc'.includes(c)) {
    const hue = (seed % 360) + (x + y) * 14
    return c === 'a' ? hsl(hue, 95, 86) : c === 'b' ? hsl(hue, 80, 66) : hsl(hue, 62, 45)
  }
  return (PALETTES[rarity] || PALETTES.N)[c] || COMMON[c]
}

// 16x16 array of CSS colours (null = transparent); used by the icon generator.
export function spriteGrid(base, rarity = 'N', seed = 1) {
  const g = outline((BUILDERS[base] || BUILDERS.one_handed)(seed))
  return g.map((row, y) => row.map((c, x) => (c === '.' ? null : colorFor(c, x, y, rarity, seed))))
}

const cache = new Map()

export function spriteSVG(base, rarity = 'N', seed = 1) {
  const key = `${base}|${rarity}|${seed}`
  if (cache.has(key)) return cache.get(key)
  const build = BUILDERS[base] || BUILDERS.one_handed
  const g = outline(build(seed))
  let rects = ''
  for (let y = 0; y < S; y++) {
    let x = 0
    while (x < S) {
      const c = g[y][x]
      if (c === '.') {
        x++
        continue
      }
      const fill = colorFor(c, x, y, rarity, seed)
      let w = 1
      // merge runs of identical colour (rainbow pixels differ, so they stay single)
      while (x + w < S && g[y][x + w] === c && colorFor(c, x + w, y, rarity, seed) === fill) w++
      rects += `<rect x="${x}" y="${y}" width="${w}" height="1" fill="${fill}"/>`
      x += w
    }
  }
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" shape-rendering="crispEdges" width="100%" height="100%">${rects}</svg>`
  cache.set(key, svg)
  return svg
}

export const SPRITE_BASES = Object.keys(BUILDERS)
