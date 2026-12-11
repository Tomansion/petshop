<script setup>
import { reactive, ref, watch, nextTick } from 'vue'

const props = defineProps({ pet: Object, error: String, busy: Boolean })
const emit = defineEmits(['submit', 'close'])
const dlg = ref(null)
const form = reactive({ name: '', email: '', phone: '' })
const errors = reactive({})

watch(() => props.pet, async (p) => {
  await nextTick()
  if (p && !dlg.value.open) dlg.value.showModal()
  if (!p && dlg.value?.open) dlg.value.close()
})

function submit() {
  errors.name = form.name.trim() ? '' : 'Indiquez votre nom.'
  errors.email = /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(form.email.trim()) ? '' : 'Il manque quelque chose dans l’adresse e-mail.'
  errors.phone = /^\+?[0-9 .\-]{8,20}$/.test(form.phone.trim()) ? '' : 'Numéro de téléphone invalide.'
  if (errors.name || errors.email || errors.phone) return
  emit('submit', { ...form })
}
</script>

<template>
  <dialog ref="dlg" class="pt-dialog" aria-labelledby="dlg-title" @close="$emit('close')">
    <button class="pt-btn pt-btn--icon pt-dialog__close" type="button" aria-label="Fermer" @click="$emit('close')">
      <svg class="pt-icon" aria-hidden="true"><use href="/pattoune/icons/sprite.svg#close"/></svg>
    </button>
    <template v-if="pet">
      <h2 id="dlg-title" class="pt-h3">Réserver {{ pet.name }}</h2>
      <p class="pt-meta">{{ pet.breed }} · {{ pet.price.toLocaleString('fr-FR') }} € · paiement en magasin</p>
      <form class="pt-stack" novalidate @submit.prevent="submit">
        <div class="pt-field">
          <label for="r-name">Votre nom</label>
          <input id="r-name" v-model="form.name" class="pt-input" autocomplete="name"
            :aria-invalid="!!errors.name" aria-describedby="r-name-err">
          <p v-if="errors.name" id="r-name-err" class="pt-field__error"><svg class="pt-icon" aria-hidden="true"><use href="/pattoune/icons/sprite.svg#alert"/></svg>{{ errors.name }}</p>
        </div>
        <div class="pt-field">
          <label for="r-email">Adresse e-mail</label>
          <input id="r-email" v-model="form.email" class="pt-input" type="email" autocomplete="email"
            :aria-invalid="!!errors.email" aria-describedby="r-email-err">
          <p v-if="errors.email" id="r-email-err" class="pt-field__error"><svg class="pt-icon" aria-hidden="true"><use href="/pattoune/icons/sprite.svg#alert"/></svg>{{ errors.email }}</p>
        </div>
        <div class="pt-field">
          <label for="r-phone">Téléphone</label>
          <input id="r-phone" v-model="form.phone" class="pt-input" type="tel" autocomplete="tel"
            :aria-invalid="!!errors.phone" aria-describedby="r-phone-err">
          <p v-if="errors.phone" id="r-phone-err" class="pt-field__error"><svg class="pt-icon" aria-hidden="true"><use href="/pattoune/icons/sprite.svg#alert"/></svg>{{ errors.phone }}</p>
        </div>
        <div v-if="error" class="pt-alert pt-alert--error" role="alert"><svg class="pt-icon" aria-hidden="true"><use href="/pattoune/icons/sprite.svg#alert"/></svg><p>{{ error }}</p></div>
        <div class="pt-cluster">
          <button class="pt-btn" type="submit" :disabled="busy">Confirmer la réservation</button>
          <button class="pt-btn pt-btn--ghost" type="button" @click="$emit('close')">Plus tard</button>
        </div>
      </form>
    </template>
  </dialog>
</template>
