<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import RobotList from './RobotList.vue'
import CategoryCloud from './CategoryCloud.vue'
import TagCloud from './TagCloud.vue'
import UsageCloud from './UsageCloud.vue'
import RegulatoryStatusCloud from './RegulatoryStatusCloud.vue'
import { shuffleArray } from '../utils/array.js'


const route = useRoute()
const items = ref([])
const originalItems = ref([])
const companies = ref([])
const robotsError = ref('')
const companiesError = ref('')
const search = ref('')
const selectedCategories = ref([])
const selectedTags = ref([])
const selectedUsages = ref([])
const selectedStatuses = ref([])
const sortMode = ref('random') // 'random', 'alphabetical', 'year', 'units', or 'added'
const yearSortAscending = ref(true) // true for oldest-first, false for newest-first

function updateFiltersFromQuery() {
  selectedCategories.value = route.query.category ? [String(route.query.category)] : []
  selectedTags.value = route.query.tag ? [String(route.query.tag)] : []
  selectedUsages.value = route.query.usage ? [String(route.query.usage)] : []
}

watch(() => route.query, () => {
  updateFiltersFromQuery()
})

function toggleCategoryFromCard(cat) {
  const updated = [...selectedCategories.value]
  const idx = updated.indexOf(cat)
  if (idx > -1) {
    updated.splice(idx, 1)
  } else {
    updated.push(cat)
  }
  selectedCategories.value = updated
}

onMounted(async () => {
  updateFiltersFromQuery()
  try {
    const response = await fetch('/robots.json')
    if (!response.ok) {
      robotsError.value = `Failed to load robots.json: ${response.status} ${response.statusText}`
      return
    }
    const robots = await response.json()
    if (!Array.isArray(robots)) {
      robotsError.value = 'robots.json did not return an array.'
      return
    }
    originalItems.value = robots
    if (route.query.og === '1') {
      const priorityIds = [
        'intuitive_da_vinci_5',
        'intuitive_da_vinci_Xi',
        'stryker_mako',
        'medtronic_hugo_ras',
        'cmr_versius',
        'intuitive_da_vinci_SP',
        'j&j_ottava',
        'globus_excelsius_gps',
        'intuitive_ion'
      ]
      const byId = new Map(robots.map(r => [r.id, r]))
      const top = priorityIds.map(id => byId.get(id)).filter(Boolean)
      const rest = robots.filter(r => !priorityIds.includes(r.id) && r.photos && r.photos.length > 0)
      items.value = [...top, ...rest]
    } else {
      items.value = shuffleArray(robots)
    }
  } catch (err) {
    robotsError.value = `Error loading robots.json: ${err}`
  }

  try {
    const resCompanies = await fetch('/companies.json')
    if (!resCompanies.ok) {
      companiesError.value = `Failed to load companies.json: ${resCompanies.status} ${resCompanies.statusText}`
      return
    }
    const companiesData = await resCompanies.json()
    if (!Array.isArray(companiesData)) {
      companiesError.value = 'companies.json did not return an array.'
      return
    }
    companies.value = companiesData
  } catch (err) {
    companiesError.value = `Error loading companies.json: ${err}`
  }
})

function sortAlphabetically() {
  sortMode.value = 'alphabetical'
  items.value = [...originalItems.value].sort((a, b) => {
    const nameCompare = a.name.localeCompare(b.name)
    if (nameCompare !== 0) return nameCompare
    return a.id.localeCompare(b.id) // Use id as tiebreaker for duplicate names
  })
}

function sortRandomly() {
  sortMode.value = 'random'
  items.value = shuffleArray(originalItems.value)
}

function sortByYear() {
  if (sortMode.value === 'year') {
    // Already in year mode, toggle the order
    yearSortAscending.value = !yearSortAscending.value
  } else {
    // Switching to year mode, default to ascending (oldest first)
    sortMode.value = 'year'
    yearSortAscending.value = true
  }
  
  items.value = [...originalItems.value].sort((a, b) => {
    // Handle null introduction_year values - push them to the end
    if (a.introduction_year === null && b.introduction_year === null) return 0
    if (a.introduction_year === null) return 1
    if (b.introduction_year === null) return -1
    // Sort by year
    const diff = a.introduction_year - b.introduction_year
    return yearSortAscending.value ? diff : -diff
  })
}

function sortByUnits() {
  sortMode.value = 'units'
  items.value = [...originalItems.value].sort((a, b) => {
    const countA = a.units_deployed?.count ?? -1
    const countB = b.units_deployed?.count ?? -1
    if (countA !== countB) return countB - countA
    return a.name.localeCompare(b.name)
  })
}

function sortByAdded() {
  sortMode.value = 'added'
  items.value = [...originalItems.value].sort((a, b) => {
    // Sort newest db_added first; robots without the field go to the end
    if (!a.db_added && !b.db_added) return 0
    if (!a.db_added) return 1
    if (!b.db_added) return -1
    return b.db_added.localeCompare(a.db_added)
  })
}

const allCategories = computed(() => {
  const counts = {}
  originalItems.value.forEach(item => {
    (item.categories || []).forEach(cat => {
      counts[cat] = (counts[cat] || 0) + 1
    })
  })
  return Object.keys(counts)
    .map(name => ({ name, count: counts[name] }))
    .sort((a, b) => b.count - a.count || a.name.localeCompare(b.name))
})

const categoryScopedItems = computed(() => {
  if (selectedCategories.value.length === 0) return items.value
  return items.value.filter(item =>
    (item.categories || []).some(cat => selectedCategories.value.includes(cat))
  )
})

const allTags = computed(() => {
  const tagCount = {}
  categoryScopedItems.value.forEach(item => {
    (item.tags || []).forEach(tag => {
      tagCount[tag] = (tagCount[tag] || 0) + 1
    })
  })
  selectedTags.value.forEach(tag => {
    if (!(tag in tagCount)) tagCount[tag] = 0
  })

  return Object.keys(tagCount)
    .map(tag => ({ name: tag, count: tagCount[tag] }))
    .sort((a, b) => b.count - a.count)
})

const allUsages = computed(() => {
  const usageCount = {}
  categoryScopedItems.value.forEach(item => {
    (item.usages || []).forEach(usage => {
      usageCount[usage] = (usageCount[usage] || 0) + 1
    })
  })
  selectedUsages.value.forEach(usage => {
    if (!(usage in usageCount)) usageCount[usage] = 0
  })

  return Object.keys(usageCount)
    .map(usage => ({ name: usage, count: usageCount[usage] }))
    .sort((a, b) => b.count - a.count)
})

const allStatuses = computed(() => {
  const statusCount = {}
  categoryScopedItems.value.forEach(item => {
    const regulatory = item.regulatory || []
    const seen = new Set()
    regulatory.forEach(entry => {
      const body = entry.body || ''
      if (!body || seen.has(body)) return
      seen.add(body)
      statusCount[body] = (statusCount[body] || 0) + 1
    })
  })
  selectedStatuses.value.forEach(status => {
    if (!(status in statusCount)) statusCount[status] = 0
  })
  return Object.keys(statusCount)
    .map(body => ({ name: body, count: statusCount[body] }))
    .sort((a, b) => b.count - a.count)
})

const filteredItems = computed(() => {
  return items.value.filter(item => {
    if (
      selectedCategories.value.length > 0 &&
      !(item.categories || []).some(cat => selectedCategories.value.includes(cat))
    ) {
      return false
    }

    if (
      selectedTags.value.length === 0 &&
      selectedUsages.value.length === 0 &&
      selectedStatuses.value.length === 0 &&
      !search.value
    ) {
      return true
    }

    const term = (search.value || '').toLowerCase().trim()
    let matchSearch = true
    if (term) {
      matchSearch = Boolean(item.name && item.name.toLowerCase().includes(term))
      matchSearch = matchSearch || Boolean(item.categories && item.categories.some(cat => cat.toLowerCase().includes(term)))
      matchSearch = matchSearch || Boolean(item.also_known_as && item.also_known_as.some(alias => alias.toLowerCase().includes(term)))
      matchSearch = matchSearch || Boolean(item.tags && item.tags.some(tag => tag.toLowerCase().includes(term)))
      matchSearch = matchSearch || Boolean(item.usages && item.usages.some(usage => usage.toLowerCase().includes(term)))
      if (!matchSearch && companies.value && companies.value.length) {
        const company = companies.value.find(c => c.robots && c.robots.includes(item.id))
        if (company && company.name && company.name.toLowerCase().includes(term)) {
          matchSearch = true
        }
      }
    }

    const hasAllSelectedTags = selectedTags.value.length === 0 || selectedTags.value.every(tag => (item.tags || []).includes(tag))
    const hasAllSelectedUsages = selectedUsages.value.length === 0 || selectedUsages.value.every(usage => (item.usages || []).includes(usage))
    const matchStatuses = selectedStatuses.value.length === 0 ||
      selectedStatuses.value.every(selectedStatus => {
        const regulatory = item.regulatory || []
        return regulatory.some(entry => entry.body === selectedStatus)
      })

    return matchSearch && hasAllSelectedTags && hasAllSelectedUsages && matchStatuses
  })
})
</script>

<style scoped>
</style>

<template>
  <header class="d-flex align-items-center justify-content-between px-0 py-2 mb-3 border-bottom">
    <div class="d-flex align-items-center flex-wrap gap-2">
      <h1 class="mb-0 me-3">Robots</h1>
      <router-link to="/companies" class="btn btn-outline-primary">Companies</router-link>
      <router-link to="/map" class="btn btn-outline-primary">Map</router-link>
      <router-link to="/updates" class="btn btn-outline-primary">Updates</router-link>
      <router-link to="/publications" class="btn btn-outline-primary">Publications</router-link>
    </div>
    <router-link to="/" style="display: flex; align-items: center; text-decoration: none;">
      <img src="/text-logo.svg" alt="medmachina logo" class="global-logo" />
    </router-link>
  </header>
  <main class="container-fluid pt-2 pb-4">
    <!-- Category Pill Bar -->
    <nav v-if="allCategories.length" class="mb-3" aria-label="Robot categories">
      <CategoryCloud
        :categories="allCategories"
        v-model:selectedCategories="selectedCategories"
      />
    </nav>

    <div class="row">
      <section class="col-md-9 mb-4">
        <div class="d-flex align-items-center mb-3">
          <input
              v-model="search"
              type="text"
              placeholder="Search ..."
              class="form-control me-2"
          />
          <button 
            @click="sortRandomly" 
            :class="['btn', sortMode === 'random' ? 'btn-primary' : 'btn-outline-secondary']"
            title="Random order"
            style="min-width: 50px;"
          >
            🎲
          </button>
          <button 
            @click="sortAlphabetically" 
            :class="['btn', 'ms-2', sortMode === 'alphabetical' ? 'btn-primary' : 'btn-outline-secondary']"
            title="Alphabetical order"
            style="min-width: 50px;"
          >
            🔤
          </button>
          <button 
            @click="sortByYear" 
            :class="['btn', 'ms-2', sortMode === 'year' ? 'btn-primary' : 'btn-outline-secondary']"
            title="Sort by introduction year"
            style="min-width: 50px;"
          >
            📅
          </button>
          <button 
            @click="sortByUnits" 
            :class="['btn', 'ms-2', sortMode === 'units' ? 'btn-primary' : 'btn-outline-secondary']"
            title="Sort by units deployed"
            style="min-width: 50px;"
          >
            📊
          </button>
          <button 
            @click="sortByAdded" 
            :class="['btn', 'ms-2', sortMode === 'added' ? 'btn-primary' : 'btn-outline-secondary']"
            title="Sort by newest added to database"
            style="min-width: 50px;"
          >
            🆕
          </button>
        </div>
        <div v-if="robotsError" class="alert alert-danger my-3">{{ robotsError }}</div>
        <div v-if="companiesError" class="alert alert-danger my-3">{{ companiesError }}</div>
        <RobotList
          v-if="!robotsError"
          :items="filteredItems"
          :companies="companies"
          @select-category="toggleCategoryFromCard"
        />
      </section>
      <aside class="col-md-3">
        <h2 class="h5 mb-3">Usages</h2>
        <UsageCloud :usages="allUsages" v-model:selectedUsages="selectedUsages" />

        <h2 class="h5 mb-3 mt-5">Regulatory Status</h2>
        <RegulatoryStatusCloud :statuses="allStatuses" v-model:selectedStatuses="selectedStatuses" />

        <h2 class="h5 mb-3 mt-5">Tags</h2>
        <TagCloud :tags="allTags" v-model:selectedTags="selectedTags" />
      </aside>
    </div>
  </main>
</template>
