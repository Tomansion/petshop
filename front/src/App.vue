<script setup>
import { onBeforeUnmount, onMounted, reactive, ref, computed } from 'vue'
import { loadAssets } from './game/assets'
import { World } from './game/world'
import { Engine } from './game/engine'
import { connect } from './net'
import AnimalCard from './components/AnimalCard.vue'
import ReserveDialog from './components/ReserveDialog.vue'

const canvas = ref(null)
const minimap = ref(null)
const loading = ref('Le parc se prépare…')
const connected = ref(false)
const species = ref([])
const filter = ref(null)
const toasts = ref([])
const reserving = reactive({ pet: null, error: '', busy: false })
const ui = reactive({ focus: null, pets: [], inShop: false, online: 1, available: 0, focusId: null })
let engine = null
let net = null

const MAX_PETS = 3
const canTake = computed(() => ui.pets.length < MAX_PETS)

function toast(text, kind = 'info') {
  const id = Math.random()
  toasts.value.push({ id, text, kind })
  setTimeout(() => { toasts.value = toasts.value.filter((t) => t.id !== id) }, 5000)
}

function take(id) {
  if (!canTake.value) return toast(`Vous avez déjà ${MAX_PETS} compagnons avec vous.`, 'warning')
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
    case 'player_join': engine.addPlayer(m.player); toast(`${m.player.nickname} arrive dans le parc.`); break
    case 'player_leave': engine.players.delete(m.id); break
    case 'player_move': engine.movePlayer(m); break
    case 'animal_add':
      engine.upsertAnimal(m.animal)
      toast(`Nouveau venu : ${m.animal.name}, ${m.animal.breed.toLowerCase()}.`)
      break
    case 'animal_update':
      engine.upsertAnimal(m.animal)
      if (m.reason === 'expired') toast(`${m.animal.name} n'a pas été récupéré à temps : il retourne dans le parc.`)
      break
    case 'animal_remove': {
      const mine = m.owner && m.owner === engine.me?.id
      engine.removeAnimal(m.id)
      if (mine) toast(`Désolé, ${m.name} vient d'être adopté en magasin.`, 'warning')
      else if (m.reason === 'picked_up') toast(`${m.name} est parti avec sa nouvelle famille.`, 'success')
      break
    }
    case 'reserved': {
      const t = new Date(m.expires_at).toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' })
      toast(`${m.animal.name} vous attend en magasin jusqu'à ${t}. Paiement sur place.`, 'success')
      reserving.pet = null; reserving.busy = false
      break
    }
    case 'error':
      if (reserving.pet) { reserving.error = m.message; reserving.busy = false } else toast(m.message, 'warning')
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
    net = connect(onMessage, (ok) => { connected.value = ok })
    engine = new Engine({ canvas: canvas.value, minimap: minimap.value, world, assets, ui, net, colors })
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
      <section class="panel pt-card pt-stack">
        <div class="pt-logo"><img src="/pattoune/brand/logo.svg" alt="Pattoune" width="140"></div>
        <p class="pt-meta">
          Promenez-vous, rencontrez nos pensionnaires et ramenez votre <span class="pt-accent">coup de cœur</span> à la boutique.
        </p>
        <div class="pt-chips" role="group" aria-label="Repérer une espèce">
          <button class="pt-chip" type="button" :aria-pressed="filter === null" @click="setFilter(null)">Toutes</button>
          <button v-for="s in species" :key="s" class="pt-chip" type="button" :aria-pressed="filter === s" @click="setFilter(s)">{{ s }}</button>
        </div>
        <p class="pt-meta">
          <span class="pt-badge" :class="connected ? 'pt-badge--green' : 'pt-badge--sun'">{{ connected ? 'En ligne' : 'Reconnexion…' }}</span>
          {{ ui.online }} visiteur{{ ui.online > 1 ? 's' : '' }} · {{ ui.available }} animaux disponibles
        </p>
        <p class="pt-meta keys">Flèches, ZQSD ou clic pour marcher · E pour emmener · R pour réserver</p>
      </section>

      <AnimalCard v-if="ui.focus" :animal="ui.focus" :can-take="canTake" @take="take" />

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

      <canvas ref="minimap" class="minimap" width="192" height="144" aria-label="Plan du parc"></canvas>

      <div class="toasts" aria-live="polite">
        <div v-for="t in toasts" :key="t.id" class="pt-alert" :class="`pt-alert--${t.kind}`" role="status">
          <svg class="pt-icon" aria-hidden="true"><use :href="`/pattoune/icons/sprite.svg#${t.kind === 'success' ? 'check' : t.kind === 'warning' ? 'alert' : 'info'}`"/></svg>
          <p>{{ t.text }}</p>
        </div>
      </div>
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
.hud > * { pointer-events: auto; }
.panel { position: absolute; top: var(--pt-space-4); left: var(--pt-space-4); width: 320px; }
.panel p { margin: 0; }
.keys { font-size: 12px; }
.pets { position: absolute; bottom: var(--pt-space-4); left: var(--pt-space-4); width: 380px; }
.pets h2 { margin: 0; }
.pet { justify-content: space-between; }
.minimap {
  position: absolute; bottom: var(--pt-space-4); right: var(--pt-space-4);
  border: 3px solid var(--pt-surface); border-radius: var(--pt-radius-tile);
  image-rendering: pixelated; pointer-events: none;
}
.toasts {
  position: absolute; top: var(--pt-space-4); right: var(--pt-space-4); width: 340px;
  display: flex; flex-direction: column; gap: var(--pt-space-2); pointer-events: none;
}
@media (max-width: 720px) {
  .panel { width: auto; right: var(--pt-space-4); }
  .panel .keys, .panel > p:first-of-type { display: none; }
  .pets { width: auto; right: var(--pt-space-4); }
  .minimap { display: none; }
  .toasts { top: auto; bottom: var(--pt-space-4); }
}
</style>
