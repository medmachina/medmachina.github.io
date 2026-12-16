<template>
  <div class="oem-page">
    <h1 class="visually-hidden">OEM Subsystems</h1>
    <main class="container-fluid px-0 pt-1 pb-4">
      <p class="text-muted mb-3">
        Non-clinical robotic arms, haptic master interfaces, optical and electromagnetic trackers, visualization modules, and robot-coupled patient-positioning tables supplied by OEMs to surgical robotics manufacturers.
      </p>

      <div class="row">
        <section class="col-md-9 mb-4">
          <div class="d-flex align-items-center mb-3">
            <input
              v-model="search"
              type="text"
              placeholder="Search OEM subsystems, suppliers, or clinical systems..."
              class="form-control me-2"
            />
            <button
              type="button"
              @click="sortMode = 'used'"
              :class="['btn', sortMode === 'used' ? 'btn-primary' : 'btn-outline-secondary']"
              title="Sort by number of documented clinical integrations"
              style="min-width: 50px;"
            >
              🔗
            </button>
            <button
              type="button"
              @click="sortMode = 'alphabetical'"
              :class="['btn', 'ms-2', sortMode === 'alphabetical' ? 'btn-primary' : 'btn-outline-secondary']"
              title="Alphabetical order"
              style="min-width: 50px;"
            >
              🔤
            </button>
            <button
              type="button"
              @click="sortMode = 'year'"
              :class="['btn', 'ms-2', sortMode === 'year' ? 'btn-primary' : 'btn-outline-secondary']"
              title="Sort by introduction year"
              style="min-width: 50px;"
            >
              📅
            </button>
          </div>

          <div v-if="loading" class="text-center py-5">
            <div class="spinner-border text-primary" role="status">
              <span class="visually-hidden">Loading OEM subsystems…</span>
            </div>
          </div>

          <div v-else-if="filteredSubsystems.length === 0" class="alert alert-secondary">
            No OEM subsystems match the current filter.
          </div>

          <div v-else class="row g-3">
            <div v-for="item in filteredSubsystems" :key="item.id" class="col-12 col-md-6 col-lg-4">
              <div class="card h-100 shadow-sm card-clickable" @click="goToOemDetail(item.id)">
                <img
                  v-if="item.photos && item.photos.length"
                  :src="item.photos[0].url"
                  :alt="item.name"
                  class="card-img-top oem-card-img"
                  @error="handleImageError"
                />
                <div class="card-body d-flex flex-column">
                  <div class="d-flex align-items-start justify-content-between gap-2 mb-1">
                    <h2 class="h5 card-title mb-0">{{ item.name }}</h2>
                    <span v-if="item.introduction_year" class="small text-muted flex-shrink-0">
                      {{ item.introduction_year }}
                    </span>
                  </div>

                  <div class="small mb-2">
                    <router-link
                      v-if="getCompany(item.company_id)"
                      :to="`/company/${item.company_id}`"
                      class="supplier-link"
                      @click.stop
                    >
                      {{ getCompany(item.company_id).name }}
                    </router-link>
                  </div>

                  <div class="mb-2 d-flex flex-wrap gap-1">
                    <span class="badge bg-warning text-dark">{{ item.subsystem_type }}</span>
                    <span
                      v-for="tag in (item.tags || []).slice(0, 3)"
                      :key="tag"
                      class="badge bg-secondary"
                    >
                      {{ tag }}
                    </span>
                  </div>

                  <div v-if="(item.used_in && item.used_in.length) || (item.unconfirmed_used_in && item.unconfirmed_used_in.length)" class="mt-auto pt-2 border-top small">
                    <span class="text-muted me-1">Used in:</span>
                    <template v-if="item.used_in && item.used_in.length">
                      <span
                        v-for="rid in item.used_in.slice(0, 4)"
                        :key="rid"
                        class="badge bg-info text-dark me-1 mb-1 used-in-pill"
                        @click.stop="goToRobot(rid)"
                      >
                        {{ getRobotName(rid) }}
                      </span>
                      <span v-if="item.used_in.length > 4" class="text-muted me-1">
                        +{{ item.used_in.length - 4 }}
                      </span>
                    </template>
                    <template v-if="item.unconfirmed_used_in && item.unconfirmed_used_in.length">
                      <span
                        v-for="rid in item.unconfirmed_used_in"
                        :key="`unconfirmed-${rid}`"
                        class="badge badge-unconfirmed me-1 mb-1 used-in-pill"
                        :title="UNCONFIRMED_OEM_NOTE"
                        @click.stop="goToRobot(rid)"
                      >
                        {{ getRobotName(rid) }} (unconfirmed)
                      </span>
                    </template>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        <aside class="col-md-3">
          <h2 class="h5 mb-2">Subsystem Types</h2>
          <ul class="list-group mb-4">
            <li
              v-for="t in subsystemTypes"
              :key="t.name"
              class="list-group-item d-flex justify-content-between align-items-center"
              :class="{ active: selectedTypes.includes(t.name) }"
              style="cursor: pointer;"
              @click="toggleType(t.name)"
            >
              <span>{{ t.name }}</span>
              <span class="badge bg-primary rounded-pill">{{ t.count }}</span>
            </li>
          </ul>

          <h2 class="h5 mb-2">OEM Suppliers</h2>
          <p class="small text-muted mb-2">
            Companies supplying arms, haptics, tracking, optics, or patient positioning to clinical systems.
          </p>
          <ul class="list-group">
            <li
              v-for="supplier in oemSuppliers"
              :key="supplier.id"
              class="list-group-item d-flex justify-content-between align-items-center gap-2"
              :class="{ active: selectedSupplierId === supplier.id }"
              style="cursor: pointer;"
              @click="toggleSupplier(supplier)"
            >
              <div class="min-width-0">
                <div class="fw-semibold text-truncate">{{ supplier.name }}</div>
                <div class="small" :class="selectedSupplierId === supplier.id ? 'text-white-50' : 'text-muted'">
                  {{ supplier.country }}
                  <span v-if="supplier.isHybrid"> · also makes clinical systems</span>
                </div>
              </div>
              <div class="d-flex align-items-center gap-1 flex-shrink-0">
                <span v-if="supplier.subsystemCount > 0" class="badge bg-primary rounded-pill" title="Listed OEM subsystems">
                  {{ supplier.subsystemCount }}
                </span>
                <router-link
                  :to="`/company/${supplier.id}`"
                  class="btn btn-sm py-0 px-1"
                  :class="selectedSupplierId === supplier.id ? 'btn-light' : 'btn-outline-secondary'"
                  title="Open company profile"
                  @click.stop
                >
                  ↗
                </router-link>
              </div>
            </li>
          </ul>
        </aside>
      </div>
    </main>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue';
import { useRouter } from 'vue-router';
import { UNCONFIRMED_OEM_NOTE } from '../utils/verification.js';

const router = useRouter();
const oemItems = ref([]);
const companies = ref([]);
const robots = ref([]);
const relationships = ref([]);
const loading = ref(true);

const search = ref('');
const selectedTypes = ref([]);
const selectedSupplierId = ref(null);
const sortMode = ref('used'); // 'used', 'alphabetical', 'year'

onMounted(async () => {
  try {
    const [oemRes, compRes, robRes, relRes] = await Promise.all([
      fetch('/oem.json'),
      fetch('/companies.json'),
      fetch('/robots.json'),
      fetch('/relationships.json'),
    ]);
    if (oemRes.ok) oemItems.value = await oemRes.json();
    if (compRes.ok) companies.value = await compRes.json();
    if (robRes.ok) robots.value = await robRes.json();
    if (relRes.ok) relationships.value = await relRes.json();
  } catch (err) {
    console.error('Error loading OEM data:', err);
  } finally {
    loading.value = false;
  }
});

const companiesById = computed(() => {
  const m = new Map();
  for (const c of companies.value) m.set(c.id, c);
  return m;
});

const robotsById = computed(() => {
  const m = new Map();
  for (const r of robots.value) m.set(r.id, r);
  return m;
});

function getCompany(id) {
  return companiesById.value.get(id) || null;
}

function getRobotName(id) {
  return robotsById.value.get(id)?.name || id;
}

const subsystemTypes = computed(() => {
  const counts = new Map();
  for (const item of oemItems.value) {
    const t = item.subsystem_type;
    if (t) counts.set(t, (counts.get(t) || 0) + 1);
  }
  return Array.from(counts.entries())
    .map(([name, count]) => ({ name, count }))
    .sort((a, b) => b.count - a.count || a.name.localeCompare(b.name));
});

const oemSuppliers = computed(() => {
  const relSources = new Set(
    relationships.value.filter(r => r.type === 'oem').map(r => r.source)
  );
  const subsystemCounts = new Map();
  for (const item of oemItems.value) {
    subsystemCounts.set(item.company_id, (subsystemCounts.get(item.company_id) || 0) + 1);
  }

  return companies.value
    .filter(c => c.company_type === 'oem' || relSources.has(c.id) || subsystemCounts.has(c.id))
    .map(c => ({
      id: c.id,
      name: c.name,
      country: c.country,
      subsystemCount: subsystemCounts.get(c.id) || 0,
      isHybrid: c.company_type !== 'oem' && (c.robots?.length || 0) > 0,
    }))
    .sort((a, b) => b.subsystemCount - a.subsystemCount || a.name.localeCompare(b.name));
});

function toggleType(typeName) {
  const idx = selectedTypes.value.indexOf(typeName);
  if (idx === -1) selectedTypes.value.push(typeName);
  else selectedTypes.value.splice(idx, 1);
}

function toggleSupplier(supplier) {
  if (supplier.subsystemCount === 0) {
    router.push(`/company/${supplier.id}`);
    return;
  }
  selectedSupplierId.value = selectedSupplierId.value === supplier.id ? null : supplier.id;
}

const filteredSubsystems = computed(() => {
  const q = search.value.trim().toLowerCase();
  const list = oemItems.value.filter(item => {
    if (selectedTypes.value.length > 0 && !selectedTypes.value.includes(item.subsystem_type)) {
      return false;
    }
    if (selectedSupplierId.value && item.company_id !== selectedSupplierId.value) {
      return false;
    }
    if (!q) return true;
    const compName = getCompany(item.company_id)?.name || '';
    const usedNames = [
      ...(item.used_in || []),
      ...(item.unconfirmed_used_in || [])
    ].map(getRobotName).join(' ');
    const haystack = [
      item.name,
      ...(item.also_known_as || []),
      item.subsystem_type,
      item.description || '',
      ...(item.tags || []),
      compName,
      usedNames,
    ].join(' ').toLowerCase();
    return haystack.includes(q);
  });

  return [...list].sort((a, b) => {
    if (sortMode.value === 'used') {
      const diff = (b.used_in?.length || 0) - (a.used_in?.length || 0);
      if (diff !== 0) return diff;
      return a.name.localeCompare(b.name);
    }
    if (sortMode.value === 'year') {
      const ya = a.introduction_year ?? 9999;
      const yb = b.introduction_year ?? 9999;
      if (ya !== yb) return ya - yb;
      return a.name.localeCompare(b.name);
    }
    return a.name.localeCompare(b.name);
  });
});

function goToOemDetail(id) {
  router.push(`/oem/${id}`);
}

function goToRobot(id) {
  router.push(`/robot/${id}`);
}

function handleImageError(event) {
  event.target.src = '/text-logo.svg';
}
</script>

<style scoped>
.card {
  background-color: var(--color-background-soft);
  border: 1px solid var(--color-border);
  color: var(--color-text);
  border-radius: 8px;
}

.card-clickable {
  cursor: pointer;
  transition: box-shadow 0.2s;
}

.card-clickable:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.14);
}

.card-title {
  color: var(--color-heading);
}

.oem-card-img {
  object-fit: cover;
  max-height: 180px;
  background-color: #fff;
}

.supplier-link {
  color: var(--color-text);
  text-decoration: none;
  opacity: 0.85;
}

.supplier-link:hover {
  text-decoration: underline;
  opacity: 1;
}

.used-in-pill {
  cursor: pointer;
}

.list-group-item {
  background-color: var(--color-background-soft);
  border-color: var(--color-border);
  color: var(--color-text);
}

.list-group-item.active {
  background-color: #0d6efd;
  border-color: #0d6efd;
  color: #fff;
}

.min-width-0 {
  min-width: 0;
}
</style>
