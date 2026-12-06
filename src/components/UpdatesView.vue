<template>
  <div class="updates-page">
    <header class="d-flex align-items-center justify-content-between px-0 py-2 mb-3 border-bottom">
      <div class="d-flex align-items-center flex-wrap gap-2">
        <h1 class="mb-0 me-3">Updates</h1>
        <router-link to="/" class="btn btn-outline-primary">Robots</router-link>
        <router-link to="/companies" class="btn btn-outline-primary">Companies</router-link>
        <router-link to="/map" class="btn btn-outline-primary">Map</router-link>
        <router-link to="/publications" class="btn btn-outline-primary">Publications</router-link>
      </div>
      <router-link to="/" style="display: flex; align-items: center; text-decoration: none;">
        <img src="/text-logo.svg" alt="medmachina logo" class="global-logo" />
      </router-link>
    </header>

    <main class="container-fluid px-0 pt-1 pb-4">
      <p class="text-muted mb-3">
        Chronological log of newly added surgical robots, company profiles, targeted dataset updates, and site features.
      </p>

      <!-- Filter Pills & Search -->
      <div class="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-4">
        <div class="d-flex flex-wrap gap-2" role="group" aria-label="Filter update types">
          <button
            v-for="tab in filterTabs"
            :key="tab.value"
            type="button"
            class="btn btn-sm"
            :class="selectedKind === tab.value ? 'btn-primary' : 'btn-outline-secondary'"
            @click="setKindFilter(tab.value)"
          >
            {{ tab.label }}
            <span class="badge ms-1" :class="selectedKind === tab.value ? 'bg-light text-dark' : 'bg-secondary'">
              {{ tab.count }}
            </span>
          </button>
        </div>

        <div class="input-group input-group-sm" style="max-width: 320px;">
          <input
            v-model="searchQuery"
            type="text"
            class="form-control"
            placeholder="Filter updates..."
            aria-label="Filter updates"
          />
          <button
            v-if="searchQuery"
            type="button"
            class="btn btn-outline-secondary"
            aria-label="Clear filter"
            @click="searchQuery = ''"
          >
            ×
          </button>
        </div>
      </div>

      <div v-if="loading" class="text-center py-5">
        <div class="spinner-border text-primary" role="status">
          <span class="visually-hidden">Loading updates…</span>
        </div>
      </div>

      <div v-else-if="groupedVisibleUpdates.length === 0" class="alert alert-secondary">
        No updates match the current filter.
      </div>

      <!-- Date-grouped chronological feed -->
      <div v-else class="updates-timeline">
        <section v-for="group in groupedVisibleUpdates" :key="group.date" class="mb-4">
          <div class="d-flex align-items-center gap-2 mb-2">
            <h2 class="h5 mb-0">{{ formatDateHeading(group.date) }}</h2>
            <span class="small text-muted">({{ group.items.length }})</span>
          </div>

          <div class="card">
            <ul class="list-group list-group-flush">
              <li
                v-for="item in group.items"
                :key="item.id"
                class="list-group-item update-row py-2 px-3"
              >
                <div class="d-flex align-items-start justify-content-between gap-3">
                  <div class="flex-grow-1 min-width-0">
                    <!-- Top line: Badge + Title + Meta -->
                    <div class="d-flex flex-wrap align-items-center gap-2 mb-1">
                      <span class="badge update-kind-badge" :class="kindBadgeClass(item.kind)">
                        {{ kindLabel(item.kind) }}
                      </span>

                      <router-link
                        v-if="item.route"
                        :to="item.route"
                        class="fw-semibold update-title"
                      >
                        {{ item.title }}
                      </router-link>
                      <span v-else class="fw-semibold update-title-text">
                        {{ item.title }}
                      </span>

                      <span v-if="item.kind === 'new_robot' && item.company_name" class="small text-muted">
                        by
                        <router-link v-if="item.company_route" :to="item.company_route">
                          {{ item.company_name }}
                        </router-link>
                        <template v-else>{{ item.company_name }}</template>
                      </span>

                      <span v-if="item.introduction_year" class="small text-muted">
                        · {{ item.introduction_year }}
                      </span>

                      <span v-if="item.kind === 'new_company' && item.location" class="small text-muted">
                        · {{ item.location }}
                        <template v-if="item.founded_year"> (Est. {{ item.founded_year }})</template>
                      </span>

                      <a
                        v-if="item.commit_url"
                        :href="item.commit_url"
                        target="_blank"
                        rel="noopener noreferrer"
                        class="small text-muted commit-link"
                        :title="`View commit ${item.commit_hash} on GitHub`"
                      >
                        {{ item.commit_hash }} ↗
                      </a>
                    </div>

                    <!-- Summary line -->
                    <p v-if="item.summary" class="small text-muted mb-1 update-summary">
                      {{ item.summary }}
                    </p>

                    <!-- Category pills (for robots) or related entity links (for companies & updates) -->
                    <div
                      v-if="(item.categories && item.categories.length) || (item.links && item.links.length)"
                      class="d-flex flex-wrap align-items-center gap-1 mt-1"
                    >
                      <router-link
                        v-for="cat in item.categories || []"
                        :key="cat"
                        :to="{ path: '/', query: { category: cat } }"
                        class="badge category-pill text-decoration-none"
                      >
                        {{ cat }}
                      </router-link>
                      <router-link
                        v-for="lnk in item.links || []"
                        :key="lnk.to"
                        :to="lnk.to"
                        class="badge text-decoration-none"
                        :class="lnk.kind === 'robot' ? 'bg-secondary' : 'bg-info text-dark'"
                      >
                        {{ lnk.label }}
                      </router-link>
                    </div>
                  </div>

                  <!-- Optional robot thumbnail -->
                  <router-link
                    v-if="item.photo_url && !failedThumbs.has(item.id) && item.route"
                    :to="item.route"
                    class="flex-shrink-0 d-none d-sm-block"
                  >
                    <img
                      :src="item.photo_url"
                      :alt="item.title"
                      class="update-thumb"
                      loading="lazy"
                      @error="markThumbFailed(item.id)"
                    />
                  </router-link>
                </div>
              </li>
            </ul>
          </div>
        </section>

        <!-- Pagination controls -->
        <div v-if="visibleCount < filteredUpdates.length" class="d-flex justify-content-center gap-2 mt-3">
          <button type="button" class="btn btn-outline-primary btn-sm" @click="visibleCount += 50">
            Show 50 more ({{ filteredUpdates.length - visibleCount }} remaining)
          </button>
          <button type="button" class="btn btn-outline-secondary btn-sm" @click="visibleCount = filteredUpdates.length">
            Show all ({{ filteredUpdates.length }})
          </button>
        </div>
      </div>
    </main>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue';

const updates = ref([]);
const loading = ref(true);
const selectedKind = ref('all');
const searchQuery = ref('');
const visibleCount = ref(50);
const failedThumbs = ref(new Set());

function markThumbFailed(id) {
  const next = new Set(failedThumbs.value);
  next.add(id);
  failedThumbs.value = next;
}

function setKindFilter(kind) {
  selectedKind.value = kind;
  visibleCount.value = 50;
}

watch(searchQuery, () => {
  visibleCount.value = 50;
});

const kindCounts = computed(() => {
  const counts = { all: updates.value.length, new_robot: 0, new_company: 0, data_update: 0, site_feature: 0 };
  for (const item of updates.value) {
    if (item.kind in counts) counts[item.kind] += 1;
  }
  return counts;
});

const filterTabs = computed(() => [
  { value: 'all', label: 'All', count: kindCounts.value.all },
  { value: 'new_robot', label: 'New Robots', count: kindCounts.value.new_robot },
  { value: 'new_company', label: 'New Companies', count: kindCounts.value.new_company },
  { value: 'data_update', label: 'Data Updates', count: kindCounts.value.data_update },
  { value: 'site_feature', label: 'Site Features', count: kindCounts.value.site_feature },
]);

const filteredUpdates = computed(() => {
  const q = searchQuery.value.trim().toLowerCase();
  return updates.value.filter((item) => {
    if (selectedKind.value !== 'all' && item.kind !== selectedKind.value) {
      return false;
    }
    if (!q) return true;
    const haystack = [
      item.title,
      item.company_name,
      item.location,
      item.summary,
      item.date,
      ...(item.categories || []),
      ...((item.links || []).map((l) => l.label)),
    ]
      .filter(Boolean)
      .join(' ')
      .toLowerCase();
    return haystack.includes(q);
  });
});

const groupedVisibleUpdates = computed(() => {
  const slice = filteredUpdates.value.slice(0, visibleCount.value);
  const groups = [];
  let current = null;
  for (const item of slice) {
    if (!current || current.date !== item.date) {
      current = { date: item.date, items: [] };
      groups.push(current);
    }
    current.items.push(item);
  }
  return groups;
});

function kindLabel(kind) {
  switch (kind) {
    case 'new_robot': return 'New Robot';
    case 'new_company': return 'New Company';
    case 'data_update': return 'Data Update';
    case 'site_feature': return 'Site Feature';
    default: return 'Update';
  }
}

function kindBadgeClass(kind) {
  switch (kind) {
    case 'new_robot': return 'bg-success';
    case 'new_company': return 'bg-primary';
    case 'data_update': return 'bg-warning text-dark';
    case 'site_feature': return 'badge-feature';
    default: return 'bg-secondary';
  }
}

function formatDateHeading(isoDate) {
  if (!isoDate) return 'Unknown Date';
  const parts = isoDate.split('-').map(Number);
  if (parts.length !== 3 || parts.some(Number.isNaN)) return isoDate;
  const d = new Date(Date.UTC(parts[0], parts[1] - 1, parts[2]));
  return d.toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
    timeZone: 'UTC',
  });
}

onMounted(async () => {
  try {
    const res = await fetch('/updates.json');
    updates.value = await res.json();
  } catch (err) {
    console.error('Error loading updates feed:', err);
  } finally {
    loading.value = false;
  }
});
</script>

<style scoped>
.update-row {
  background-color: var(--color-background-soft);
  border-color: var(--color-border);
  color: var(--color-text);
}

.update-kind-badge {
  font-size: 0.72rem;
  font-weight: 600;
}

.badge-feature {
  background-color: #6f42c1;
  color: #ffffff;
}

.update-title {
  font-size: 0.98rem;
  padding: 0;
}

.update-title-text {
  font-size: 0.95rem;
  color: var(--color-heading);
}

.update-summary {
  line-height: 1.45;
}

.commit-link {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 0.76rem;
  padding: 0;
}

.category-pill {
  background-color: #4c3575;
  color: #ffffff;
  font-size: 0.72rem;
}

.update-thumb {
  width: 72px;
  height: 52px;
  object-fit: cover;
  border-radius: 0.35rem;
  border: 1px solid var(--color-border);
  background-color: var(--color-background);
}

.min-width-0 {
  min-width: 0;
}
</style>
