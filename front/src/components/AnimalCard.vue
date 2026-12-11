<script setup>
import { computed } from 'vue'

const props = defineProps({ animal: Object, canTake: Boolean })
defineEmits(['take'])
const SPECIES = { Chien: 'dog', Chat: 'cat', Lapin: 'rabbit', Oiseau: 'bird' }
const age = computed(() => {
  const m = props.animal.age
  return m < 12 ? `${m} mois` : `${Math.floor(m / 12)} an${m >= 24 ? 's' : ''}${m % 12 ? ` et ${m % 12} mois` : ''}`
})
const until = computed(() => props.animal.reservedUntil
  ? new Date(props.animal.reservedUntil).toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' }) : '')
</script>

<template>
  <div class="card pt-card" :class="{ below: animal.below }" role="status">
    <div class="pt-cluster head">
      <h3 class="pt-h3">{{ animal.name }}</h3>
      <span class="pt-badge" :class="animal.status === 'available' ? 'pt-badge--green' : 'pt-badge--sun'">
        {{ animal.status === 'available' ? 'Disponible' : animal.status === 'reserved' ? 'Réservé' : 'En balade' }}
      </span>
    </div>
    <dl class="facts">
      <dt class="pt-meta">Espèce</dt><dd>{{ animal.species }}</dd>
      <dt class="pt-meta">Race</dt><dd>{{ animal.breed }}</dd>
      <dt class="pt-meta">Âge</dt><dd>{{ age }}</dd>
    </dl>
    <p class="pt-price">{{ animal.price.toLocaleString('fr-FR') }} €</p>
    <button v-if="animal.status === 'available'" class="pt-btn pt-btn--block" type="button"
      :disabled="!canTake" @click="$emit('take', animal.id)">
      <svg class="pt-icon" aria-hidden="true"><use href="/pattoune/icons/sprite.svg#heart"/></svg>
      L'emmener (E)
    </button>
    <p v-else-if="animal.status === 'reserved'" class="pt-meta">Attend sa famille jusqu'à {{ until }}.</p>
    <p v-else class="pt-meta">Se promène avec {{ animal.ownerName || 'un autre visiteur' }}.</p>
  </div>
</template>

<style scoped>
.card {
  position: absolute;
  left: 0;
  bottom: 0;
  translate: -50% 0;
  transform-origin: 50% 100%;
}
.card.below {
  bottom: auto;
  top: 0;
  width: 260px;
  pointer-events: auto;
  border: 2px solid var(--pt-green);
}
.head { justify-content: space-between; margin-bottom: var(--pt-space-2); }
.head h3 { margin: 0; }
.facts { display: grid; grid-template-columns: auto 1fr; gap: 2px var(--pt-space-3); margin: 0 0 var(--pt-space-2); }
.facts dd { margin: 0; }
</style>
