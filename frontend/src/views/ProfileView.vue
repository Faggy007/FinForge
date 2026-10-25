<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { api } from '../api'
import type { Counterparty, DataSource } from '../types'
import { maskAccountNumber } from '../utils/formatters'
import { useCabinetState } from '../composables/useCabinetState'

const { companyData, balancesData, toast, syncWithBackend, lastSyncTime, isLoading } = useCabinetState()

const profileTab = ref<'org' | 'counterparties' | 'sources'>('org')
const profileLoading = ref(false)

const orgForm = ref({
  name: companyData.value.name || '',
  inn: companyData.value.inn || '',
  kpp: companyData.value.kpp || '',
  ogrn: companyData.value.ogrn || '',
  ceo: companyData.value.ceo || '',
  industry: typeof companyData.value.industry === 'string'
    ? companyData.value.industry
    : companyData.value.industry?.name || '',
  accountNumber: companyData.value.accountNumber || '',
  bankName: companyData.value.bankName || 'АО «АЛЬФА-БАНК»'
})

watch(
  companyData,
  (c) => {
    if (!c) return
    orgForm.value = {
      name: c.name || '',
      inn: c.inn || '',
      kpp: c.kpp || '',
      ogrn: c.ogrn || '',
      ceo: c.ceo || '',
      industry: typeof c.industry === 'string' ? c.industry : c.industry?.name || '',
      accountNumber: c.accountNumber || '',
      bankName: c.bankName || 'АО «АЛЬФА-БАНК»',
    }
  },
  { immediate: true }
)

const counterparties = ref<Counterparty[]>([])
const newCp = ref({ name: '', inn: '', role: 'Поставщик', note: '' })
const dataSources = ref<DataSource[]>([])

const accountShort = computed(() => maskAccountNumber(companyData.value.accountNumber || orgForm.value.accountNumber))

async function loadProfileExtras() {
  profileLoading.value = true
  try {
    const [cp, sources] = await Promise.all([api.getCounterparties(), api.getDataSources()])
    counterparties.value = cp.items || []
    dataSources.value = sources.items || []
  } catch {
    toast('Не удалось загрузить данные профиля')
  } finally {
    profileLoading.value = false
  }
}

function saveOrg() {
  companyData.value = {
    ...companyData.value,
    ...orgForm.value
  }
  toast('Данные организации сохранены')
}

async function addCounterparty() {
  if (!newCp.value.name.trim() || !newCp.value.inn.trim()) {
    toast('Укажите название и ИНН контрагента')
    return
  }
  try {
    const res = await api.createCounterparty({
      name: newCp.value.name.trim(),
      inn: newCp.value.inn.trim(),
      role: newCp.value.role,
      note: newCp.value.note.trim(),
    })
    if (res.item) {
      counterparties.value.unshift(res.item)
    }
    newCp.value = { name: '', inn: '', role: 'Поставщик', note: '' }
    toast('Контрагент добавлен')
  } catch {
    toast('Ошибка сохранения контрагента')
  }
}

async function removeCounterparty(id: string) {
  try {
    await api.deleteCounterparty(id)
    counterparties.value = counterparties.value.filter((c) => c.id !== id)
    toast('Контрагент удалён')
  } catch {
    toast('Не удалось удалить контрагента')
  }
}

async function toggleSource(id: string) {
  try {
    const res = await api.toggleDataSource(id)
    if (res.item) {
      const idx = dataSources.value.findIndex((s) => s.id === id)
      if (idx >= 0) dataSources.value[idx] = res.item
      toast(res.item.status === 'connected' ? `${res.item.name}: подключено` : `${res.item.name}: отключено`)
    }
  } catch {
    toast('Не удалось переключить источник')
  }
}

onMounted(loadProfileExtras)
</script>

<template>
  <div class="profile-view">
    <div class="profile-view__header">
      <div>
        <h2 class="profile-view__title font-heading">Личный кабинет организации</h2>
        <p class="profile-view__subtitle">
          Реквизиты, контрагенты и подключенные источники данных
        </p>
      </div>
      <button
        class="btn-alfa-secondary text-xs"
        :disabled="isLoading"
        @click="syncWithBackend"
      >
        {{ isLoading ? 'Синхронизация...' : (lastSyncTime ? `Синхронизировано (${lastSyncTime})` : 'Синхронизировать') }}
      </button>
    </div>

    <div class="profile-view__tabs">
      <button :class="['tab', profileTab === 'org' && 'active']" @click="profileTab = 'org'">
        Организация
      </button>
      <button :class="['tab', profileTab === 'counterparties' && 'active']" @click="profileTab = 'counterparties'">
        Контрагенты
      </button>
      <button :class="['tab', profileTab === 'sources' && 'active']" @click="profileTab = 'sources'">
        Источники данных
      </button>
    </div>

    <div v-if="profileTab === 'org'" class="profile-view__card">
      <div class="profile-view__card-head">
        <div>
          <div class="eyebrow">Профиль компании</div>
          <div class="name">{{ orgForm.name || companyData.name }}</div>
          <div class="meta">ИНН {{ orgForm.inn || '—' }}, р/с {{ accountShort }}</div>
        </div>
      </div>

      <div class="profile-view__grid">
        <label>
          <span>Наименование</span>
          <input v-model="orgForm.name" class="input-alfa" />
        </label>
        <label>
          <span>ИНН</span>
          <input v-model="orgForm.inn" class="input-alfa font-num" />
        </label>
        <label>
          <span>КПП</span>
          <input v-model="orgForm.kpp" class="input-alfa font-num" />
        </label>
        <label>
          <span>ОГРН</span>
          <input v-model="orgForm.ogrn" class="input-alfa font-num" />
        </label>
        <label>
          <span>Генеральный директор</span>
          <input v-model="orgForm.ceo" class="input-alfa" />
        </label>
        <label>
          <span>Отрасль</span>
          <input v-model="orgForm.industry" class="input-alfa" />
        </label>
        <label>
          <span>Расчётный счёт</span>
          <input v-model="orgForm.accountNumber" class="input-alfa font-num" />
        </label>
        <label>
          <span>Банк</span>
          <input v-model="orgForm.bankName" class="input-alfa" />
        </label>
      </div>

      <div class="profile-view__actions">
        <button class="btn-alfa-primary text-xs" @click="saveOrg">Сохранить реквизиты</button>
      </div>
    </div>

    <div v-else-if="profileTab === 'counterparties'" class="profile-view__card">
      <div class="profile-view__card-head">
        <div>
          <div class="eyebrow">Справочник</div>
          <div class="name">Контрагенты</div>
          <div class="meta">
            {{ profileLoading ? 'Загрузка...' : 'Используются в календаре платежей и факторинге' }}
          </div>
        </div>
      </div>

      <div class="profile-view__add-row">
        <input v-model="newCp.name" class="input-alfa" placeholder="Название" />
        <input v-model="newCp.inn" class="input-alfa font-num" placeholder="ИНН" />
        <select v-model="newCp.role" class="input-alfa">
          <option>Поставщик</option>
          <option>Дебитор</option>
          <option>Покупатель</option>
          <option>Прочее</option>
        </select>
        <input v-model="newCp.note" class="input-alfa" placeholder="Комментарий" />
        <button class="btn-alfa-primary text-xs whitespace-nowrap" @click="addCounterparty">
          + Добавить
        </button>
      </div>

      <div class="profile-view__table">
        <div v-for="cp in counterparties" :key="cp.id" class="row">
          <div>
            <div class="row-title">{{ cp.name }}</div>
            <div class="row-meta">ИНН {{ cp.inn }}{{ cp.note ? `, ${cp.note}` : '' }}</div>
          </div>
          <div class="row-side">
            <span class="role">{{ cp.role }}</span>
            <button class="btn-row" @click="removeCounterparty(cp.id)">Удалить</button>
          </div>
        </div>
      </div>
    </div>

    <div v-else class="profile-view__card">
      <div class="profile-view__card-head">
        <div>
          <div class="eyebrow">Интеграции</div>
          <div class="name">Источники данных</div>
          <div class="meta">
            Выписки ({{ (balancesData.accounts || []).length || '—' }} сч.), планы 1С и документы ЭДО
          </div>
        </div>
      </div>

      <div class="profile-view__sources">
        <div v-for="src in dataSources" :key="src.id" class="source">
          <div>
            <div class="source-name">{{ src.name }}</div>
            <div class="source-meta">{{ src.meta }}</div>
          </div>
          <div class="source-side">
            <span :class="['status', src.status === 'connected' ? 'ok' : 'off']">
              {{ src.detail }}
            </span>
            <button class="btn-alfa-secondary text-xs" @click="toggleSource(src.id)">
              {{ src.status === 'connected' ? 'Отключить' : 'Подключить' }}
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/ProfileView.scss"></style>
