<template>
  <div>
    <h1 class="visually-hidden">Companies</h1>
    <main class="container-fluid pt-1 pb-4">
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
              @click="sortByAdded" 
              :class="['btn', 'ms-2', sortMode === 'added' ? 'btn-primary' : 'btn-outline-secondary']"
              title="Sort by newest added to database"
              style="min-width: 50px;"
            >
              🆕
            </button>
          </div>
          <CompanyList :companies="filteredCompanies" />
        </section>
        <aside class="col-md-3">
          <div class="form-check form-switch mb-3">
            <input
              id="toggle-oem-suppliers"
              v-model="showOemSuppliers"
              class="form-check-input"
              type="checkbox"
              role="switch"
            />
            <label class="form-check-label small" for="toggle-oem-suppliers">
              Show OEM suppliers ({{ oemSuppliersCount }})
            </label>
          </div>
          <h2 class="h5 mb-3">Countries</h2>
          <ul class="list-group">
            <li
              v-for="country in allCountries"
              :key="country"
              class="list-group-item d-flex justify-content-between align-items-center"
              @click="toggleCountry(country)"
              :class="{ 'active': selectedCountries.includes(country) }"
              style="cursor: pointer"
            >
              {{ country }}
              <span class="badge bg-primary rounded-pill">
                {{ countCompaniesByCountry(country) }}
              </span>
            </li>
          </ul>
        </aside>
      </div>
    </main>

</div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import CompanyList from './CompanyList.vue'
import { shuffleArray } from '../utils/array.js'

const companies = ref([])
const originalCompanies = ref([])
const search = ref('')
const selectedCountries = ref([])
const showOemSuppliers = ref(false)
const sortMode = ref('random') // 'random', 'alphabetical', or 'added'

onMounted(async () => {
  const response = await fetch('/companies.json')
  const data = await response.json()
  // Store original data
  originalCompanies.value = data
  // Randomize companies order on load
  companies.value = shuffleArray(data)
})

function sortAlphabetically() {
  sortMode.value = 'alphabetical'
  companies.value = [...originalCompanies.value].sort((a, b) => {
    const nameCompare = a.name.localeCompare(b.name)
    if (nameCompare !== 0) return nameCompare
    // Use first robot id as tiebreaker if names are identical
    const aId = a.robots?.[0] || ''
    const bId = b.robots?.[0] || ''
    return aId.localeCompare(bId)
  })
}

function sortRandomly() {
  sortMode.value = 'random'
  companies.value = shuffleArray(originalCompanies.value)
}

function sortByAdded() {
  sortMode.value = 'added'
  companies.value = [...originalCompanies.value].sort((a, b) => {
    // Sort newest db_added first; companies without the field go to the end
    if (!a.db_added && !b.db_added) return 0
    if (!a.db_added) return 1
    if (!b.db_added) return -1
    const dateCompare = b.db_added.localeCompare(a.db_added)
    if (dateCompare !== 0) return dateCompare
    return a.name.localeCompare(b.name)
  })
}

const oemSuppliersCount = computed(() =>
  companies.value.filter(c => c.company_type === 'oem').length
)

const visiblePool = computed(() =>
  showOemSuppliers.value
    ? companies.value
    : companies.value.filter(c => c.company_type !== 'oem')
)

const allCountries = computed(() => {
  const countries = new Set()
  visiblePool.value.forEach(company => {
    if (company.country) {
      countries.add(company.country)
    }
  })

  // Transform Set to array and sort by number of companies (descending order)
  return Array.from(countries)
    .sort((a, b) => {
      const countA = countCompaniesByCountry(a);
      const countB = countCompaniesByCountry(b);
      return countB - countA; // Descending sort (largest to smallest)
    });
})

function countCompaniesByCountry(country) {
  return visiblePool.value.filter(company => company.country === country).length
}

function toggleCountry(country) {
  const index = selectedCountries.value.indexOf(country)
  if (index === -1) {
    selectedCountries.value.push(country)
  } else {
    selectedCountries.value.splice(index, 1)
  }
}

const filteredCompanies = computed(() => {
  return visiblePool.value.filter(company => {
    // Recursive function to search in all fields
    const checkValue = (value, term) => {
      if (!value) return false

      // For arrays
      if (Array.isArray(value)) {
        return value.some(val => checkValue(val, term))
      }

      // For objects
      if (typeof value === 'object') {
        return Object.values(value).some(val => checkValue(val, term))
      }

      // For other values
      return String(value).toLowerCase().includes(term.toLowerCase())
    }

    // Check if search matches
    const matchSearch = !search.value ||
      Object.values(company).some(value => checkValue(value, search.value))

    // Check if country matches selected filters
    const matchCountry = selectedCountries.value.length === 0 ||
      selectedCountries.value.includes(company.country)

    return matchSearch && matchCountry
  })
})
</script>

<style scoped>
</style>
