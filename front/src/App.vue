<script setup>
import { onBeforeUnmount, onMounted, reactive, ref, computed } from 'vue'
import { loadAssets } from './game/assets'
import { World } from './game/world'
import { Engine } from './game/engine'
import { connect } from './net'
import AnimalCard from './components/AnimalCard.vue'
import ReserveDialog from './components/ReserveDialog.vue'

const canvas = ref(null)
const loading = ref('Le parc se prépare…')
const species = ref([])
const filter = ref(null)
const reserving = reactive({ pet: null, error: '', busy: false })
const ui = reactive({ focus: null, pets: [], inShop: false, focusId: null })
let engine = null
let net = null

const MAX_PETS = 3
const canTake = computed(() => ui.pets.length < MAX_PETS)


function take(id) {
  if (!canTake.value) return
  net.send({ type: 'follow', id })
}
function release(id) { net.send({ type: 'release', id }) }
function openReserve(pet) { reserving.pet = pet; reserving.error = '' }
function submitReserve(contact) {
  reserving.busy = true
  net.send({ type: 'reserve', id: reserving.pet.id, ...contact })
}
function setFilter(s) {
  filter.value = filter.value === s ? null : s
  if (engine) engine.filter = filter.value
}

ui.onAction = (id) => {
  const f = id ? engine.animals.get(id) : ui.focus
  if (f && f.status === 'available') take(f.id)
}
ui.onReserve = () => { if (ui.inShop && ui.pets.length && !reserving.pet) openReserve(ui.pets[0]) }

function onMessage(m) {
  switch (m.type) {
    case 'welcome': engine.welcome(m); break
    case 'player_join': engine.addPlayer(m.player); break
    case 'player_leave': engine.players.delete(m.id); break
    case 'player_move': engine.movePlayer(m); break
    case 'animal_add':
    case 'animal_update': engine.upsertAnimal(m.animal); break
    case 'animal_remove': engine.removeAnimal(m.id); break
    case 'reserved': reserving.pet = null; reserving.busy = false; break
    case 'error':
      if (reserving.pet) { reserving.error = m.message; reserving.busy = false }
      break
  }
}

onMounted(async () => {
  try {
    const [assets, worldData, sp] = await Promise.all([
      loadAssets(),
      fetch('/api/world').then((r) => r.json()),
      fetch('/api/species').then((r) => r.json()),
    ])
    await document.fonts.ready
    species.value = sp
    const css = getComputedStyle(document.documentElement)
    const v = (n) => css.getPropertyValue(n).trim()
    const colors = {
      green: v('--pt-green'), orange: v('--pt-orange'), action: v('--pt-action'), paper: v('--pt-paper'),
      ink: v('--pt-ink'), floor: v('--pt-band'), display: v('--pt-font-display'), body: v('--pt-font-body'),
    }
    const world = new World(worldData, assets)
    net = connect(onMessage, () => {})
    engine = new Engine({ canvas: canvas.value, world, assets, ui, net, colors })
    engine.start()
    if (import.meta.env.DEV) window.__pattoune = engine
    loading.value = ''
  } catch (e) {
    loading.value = `Le parc ne répond pas : ${e.message}`
  }
})
onBeforeUnmount(() => { engine?.destroy(); net?.close() })
</script>

<template>
  <div class="stage">
    <canvas ref="canvas" class="game" aria-label="Le parc Pattoune, vu du dessus"></canvas>

    <div v-if="loading" class="overlay pt-bg-band" role="status">
      <img src="/pattoune/brand/logo.svg" alt="Pattoune" width="200">
      <p class="pt-lead">{{ loading }}</p>
    </div>

    <div class="hud">
      <header class="bar pt-cluster">
        <span class="logo"><img src="/pattoune/brand/logo.svg" alt="Pattoune" width="132"></span>
        <div class="pt-chips" role="group" aria-label="Repérer une espèce">
          <button class="pt-chip" type="button" :aria-pressed="filter === null" @click="setFilter(null)">Toutes</button>
          <button v-for="s in species" :key="s" class="pt-chip" type="button" :aria-pressed="filter === s" @click="setFilter(s)">{{ s }}</button>
        </div>
      </header>

      <Transition name="pop">
        <div v-if="ui.focus" :key="ui.focus.id" class="anchor" :style="{ left: ui.focus.sx + 'px', top: ui.focus.sy + 'px' }">
          <AnimalCard :animal="ui.focus" :can-take="canTake" @take="take" />
        </div>
      </Transition>

      <Transition name="slide">
        <section v-if="ui.pets.length" class="pets pt-card pt-stack" aria-label="Mes compagnons">
          <h2 class="pt-h3">Avec vous</h2>
          <div v-if="ui.inShop" class="pt-alert pt-alert--success" role="status">
            <svg class="pt-icon" aria-hidden="true"><use href="/pattoune/icons/sprite.svg#bag"/></svg>
            <p>Vous êtes à la boutique : réservez votre compagnon.</p>
          </div>
          <div v-else class="pt-alert pt-alert--info" role="status">
            <svg class="pt-icon" aria-hidden="true"><use href="/pattoune/icons/sprite.svg#info"/></svg>
            <p>Ramenez-le dans l'enclos de la boutique, au centre du parc.</p>
          </div>
          <div v-for="p in ui.pets" :key="p.id" class="pet pt-cluster">
            <span><strong>{{ p.name }}</strong> <span class="pt-meta">{{ p.breed }}</span></span>
            <span class="pt-cluster">
              <button v-if="ui.inShop" class="pt-btn" type="button" @click="openReserve(p)">Réserver</button>
              <button class="pt-btn pt-btn--ghost" type="button" @click="release(p.id)">Relâcher</button>
            </span>
          </div>
        </section>
      </Transition>
    </div>

    <ReserveDialog :pet="reserving.pet" :error="reserving.error" :busy="reserving.busy"
      @submit="submitReserve" @close="reserving.pet = null" />
  </div>
</template>

<style>
html, body, #app { margin: 0; height: 100%; overflow: hidden; }
</style>
<style scoped>
.stage { position: relative; width: 100vw; height: 100vh; }
.game { position: absolute; inset: 0; width: 100%; height: 100%; display: block; touch-action: none; }
.overlay { position: absolute; inset: 0; display: grid; place-content: center; justify-items: center; z-index: 5; }
.hud { position: absolute; inset: 0; pointer-events: none; }
.hud > *, .hud :deep(.pt-card), .hud button { pointer-events: auto; }
.bar { position: absolute; top: var(--pt-space-4); left: var(--pt-space-4); right: var(--pt-space-4); align-items: center; flex-wrap: nowrap; pointer-events: none; }
.bar .logo { flex: none; display: inline-flex; padding: var(--pt-space-2) var(--pt-space-4); background: var(--pt-surface); border-radius: 999px; }
.bar .logo img { display: block; }
.bar .pt-chips { flex-wrap: wrap; }
.anchor { position: absolute; pointer-events: none; }
.pets { position: absolute; bottom: var(--pt-space-4); left: var(--pt-space-4); width: 380px; }
.pets h2 { margin: 0; }
.pet { justify-content: space-between; }

/* card: rises and fades in, softly */
.pop-enter-active { transition: opacity 0.22s ease-out, transform 0.28s cubic-bezier(0.34, 1.56, 0.64, 1); }
.pop-leave-active { transition: opacity 0.15s ease-in, transform 0.15s ease-in; }
.pop-enter-from { opacity: 0; transform: translateY(12px) scale(0.92); }
.pop-leave-to { opacity: 0; transform: translateY(6px) scale(0.97); }
.slide-enter-active, .slide-leave-active { transition: opacity 0.2s, transform 0.25s ease-out; }
.slide-enter-from, .slide-leave-to { opacity: 0; transform: translateY(16px); }

@media (max-width: 720px) {
  .bar { flex-wrap: wrap; }
  .pets { width: auto; right: var(--pt-space-4); }
}
</style>
