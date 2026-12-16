<template>
  <div class="map-page">
    <h1 class="visually-hidden">Map</h1>
    <main class="container-fluid px-0 pt-1 pb-4">
      <!-- Top Search & Controls Bar -->
      <div class="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-2">
        <div class="d-flex align-items-center flex-wrap gap-2 flex-grow-1">
          <div class="company-search-wrap position-relative flex-grow-1" style="max-width: 420px; min-width: 240px;">
            <div class="input-group input-group-sm">
              <input
                v-model="searchQuery"
                type="text"
                class="form-control"
                placeholder="Search company by name..."
                aria-label="Search company by name"
                @input="onSearchInput"
                @focus="onSearchFocus"
                @keydown.down.prevent="moveSearchHighlight(1)"
                @keydown.up.prevent="moveSearchHighlight(-1)"
                @keydown.enter.prevent="selectHighlightedSearchMatch"
                @keydown.esc="closeSearchDropdown"
              />
              <button
                v-if="searchQuery || selectedCompanyId"
                type="button"
                class="btn btn-outline-secondary"
                aria-label="Clear selection and search"
                @click="clearSearch"
              >
                ×
              </button>
            </div>

            <ul
              v-if="searchDropdownOpen && searchQuery.trim().length > 0"
              class="list-group company-search-dropdown shadow"
            >
              <li
                v-for="(c, idx) in searchMatches"
                :key="c.id"
                class="list-group-item list-group-item-action py-1 px-2 small d-flex align-items-center justify-content-between gap-2"
                :class="{ active: idx === searchHighlightIdx }"
                style="cursor: pointer;"
                @mousedown.prevent="selectCompanyFromSearch(c)"
              >
                <div>
                  <div class="fw-semibold">{{ c.name }}</div>
                  <div class="search-meta" :class="idx === searchHighlightIdx ? 'text-white-50' : 'text-muted'">
                    {{ c.location?.city }}, {{ c.country }}
                    <span v-if="c.founded_year"> · Est. {{ c.founded_year }}</span>
                  </div>
                </div>
                <span
                  v-if="c.status && c.status.state && c.status.state !== 'active'"
                  class="badge"
                  :class="idx === searchHighlightIdx ? 'bg-light text-dark' : statusBadgeClass(c.status.state)"
                >
                  {{ formatStatusLabel(c.status.state) }}
                </span>
              </li>
              <li
                v-if="searchMatches.length === 0"
                class="list-group-item py-2 px-2 small text-muted"
              >
                No matching companies
              </li>
            </ul>
          </div>
        </div>

        <button
          type="button"
          class="btn btn-sm btn-outline-secondary"
          @click="resetMapView"
          title="Reset map view and restart animation with all companies"
        >
          Reset View
        </button>
      </div>

      <!-- Timeline & Options Bar -->
      <div class="card mb-2">
        <div class="card-body py-2 px-3">
          <div class="d-flex flex-wrap align-items-center gap-2">
            <span class="badge bg-primary timeline-year-badge">{{ selectedYear }}</span>
            <button
              type="button"
              class="btn btn-sm"
              :class="isPlaying ? 'btn-warning' : 'btn-primary'"
              @click="togglePlay"
              style="min-width: 78px;"
            >
              {{ isPlaying ? '⏸ Pause' : '▶ Play' }}
            </button>
            <button
              type="button"
              class="btn btn-sm btn-outline-secondary"
              @click="stepYear(-1)"
              :disabled="selectedYear <= timelineMinYear"
              title="Previous year"
            >
              −1
            </button>
            <button
              type="button"
              class="btn btn-sm btn-outline-secondary"
              @click="stepYear(1)"
              :disabled="selectedYear >= timelineMaxYear"
              title="Next year"
            >
              +1
            </button>

            <div class="d-flex align-items-center flex-grow-1 gap-2" style="min-width: 180px;">
              <span class="small text-muted">{{ timelineMinYear }}</span>
              <input
                v-model.number="selectedYear"
                type="range"
                class="form-range mb-0"
                :min="timelineMinYear"
                :max="timelineMaxYear"
                step="1"
                aria-label="Timeline year"
                @input="pausePlayback"
              />
              <span class="small text-muted">{{ timelineMaxYear }}</span>
            </div>
          </div>

          <div class="d-flex flex-wrap align-items-center gap-3 mt-2 pt-2 border-top map-subcontrols">
            <template v-if="!selectedCompany">
              <div class="form-check form-switch mb-0">
                <input
                  id="toggle-links"
                  v-model="showLinks"
                  class="form-check-input"
                  type="checkbox"
                  role="switch"
                />
                <label class="form-check-label small" for="toggle-links">
                  Ecosystem links ({{ activeRelationshipsCount }})
                </label>
              </div>

              <div class="form-check form-switch mb-0">
                <input
                  id="toggle-exited"
                  v-model="showExited"
                  class="form-check-input"
                  type="checkbox"
                  role="switch"
                />
                <label class="form-check-label small" for="toggle-exited">
                  Show acquired / defunct
                </label>
              </div>
            </template>

            <div class="form-check form-switch mb-0">
              <input
                id="toggle-oem"
                v-model="showOem"
                class="form-check-input"
                type="checkbox"
                role="switch"
              />
              <label class="form-check-label small" for="toggle-oem">
                Show OEM suppliers
              </label>
            </div>

            <div
              v-if="activeMarketCompany"
              class="small d-flex align-items-center flex-wrap gap-1"
              :class="{ 'ms-auto': !selectedCompany }"
            >
              <span class="text-muted"><strong>{{ activeMarketCompany.name }}</strong> ({{ activeMarketYear }}):</span>
              <span v-if="activeInstallInfo.countries.length" class="badge bg-success">
                Installed in {{ activeInstallInfo.countries.length }} {{ activeInstallInfo.countries.length === 1 ? 'country' : 'countries' }}
              </span>
              <template v-if="activeMarketInfo.regimes.length">
                <span
                  v-for="item in activeMarketInfo.regimes"
                  :key="item.regime"
                  class="badge bg-secondary"
                >
                  {{ item.regime }}<template v-if="item.count > 1"> ({{ item.count }})</template>
                </span>
              </template>
              <span
                v-if="!activeInstallInfo.countries.length && !activeMarketInfo.regimes.length"
                class="text-muted fst-italic"
              >
                No indexed installations or clearances
              </span>
            </div>
          </div>
        </div>
      </div>

      <!-- Map Canvas (always 100% unobstructed) -->
      <div class="map-stage position-relative mb-3">
        <div v-if="loading" class="map-loading-overlay">
          <div class="spinner-border text-primary" role="status">
            <span class="visually-hidden">Loading map data…</span>
          </div>
        </div>

        <div id="medmachina-map" class="medmachina-map-canvas"></div>
      </div>

      <!-- Inspector Panel below map so full world remains visible when a company is selected -->
      <section v-if="selectedCompany" class="card mb-3 shadow-sm">
        <div class="card-header d-flex flex-wrap align-items-center justify-content-between gap-2 py-2 px-3">
          <div class="d-flex flex-wrap align-items-center gap-2">
            <h2 class="h6 mb-0">
              <router-link :to="'/company/' + selectedCompany.id" class="fw-semibold">
                {{ selectedCompany.name }}
              </router-link>
            </h2>
            <span class="small text-muted">
              {{ selectedCompany.location?.city }}, {{ selectedCompany.country }}
              <span v-if="selectedCompany.founded_year"> · Est. {{ selectedCompany.founded_year }}</span>
            </span>
            <span
              v-if="selectedCompany.founded_year && Number(selectedCompany.founded_year) > selectedYear"
              class="badge bg-secondary"
            >
              Not yet founded in {{ selectedYear }}
            </span>
            <span v-else class="badge" :class="statusBadgeClass(getCompanyStatusAtYear(selectedCompany, selectedYear))">
              {{ formatStatusLabel(getCompanyStatusAtYear(selectedCompany, selectedYear)) }} in {{ selectedYear }}
            </span>
            <span
              v-if="selectedCompany.status && selectedCompany.status.year && selectedCompany.status.year > selectedYear"
              class="badge bg-secondary"
            >
              Later {{ selectedCompany.status.state }} ({{ selectedCompany.status.year }})
            </span>
          </div>
          <div class="d-flex align-items-center gap-2">
            <router-link :to="'/company/' + selectedCompany.id" class="btn btn-sm btn-outline-primary">
              Company Profile →
            </router-link>
            <button
              type="button"
              class="btn-close btn-sm"
              aria-label="Close inspector and show all companies"
              @click="clearSelection"
            ></button>
          </div>
        </div>

        <div class="card-body py-2 px-3">
          <div class="row g-3">
            <!-- Column 1: Verified Installations & Regulatory Clearances -->
            <div class="col-md-5">
              <div class="mb-2">
                <div class="small fw-semibold mb-1">
                  Verified Installations through {{ selectedYear }} ({{ selectedCompanyInstallInfo.countries.length }})
                </div>
                <div v-if="selectedCompanyInstallInfo.countries.length" class="d-flex flex-wrap gap-1 inspector-scroll-sm">
                  <a
                    v-for="item in selectedCompanyInstallInfo.countries"
                    :key="item.country_code"
                    :href="item.earliestUrl"
                    target="_blank"
                    rel="noopener noreferrer"
                    class="badge bg-success text-decoration-none"
                    :title="`${item.name} — first known: ${item.earliestYear} (${item.count} ${item.count === 1 ? 'system' : 'systems'})`"
                  >
                    {{ item.country_code }} · {{ item.earliestYear }}<template v-if="item.count > 1"> (×{{ item.count }})</template>
                  </a>
                </div>
                <div v-else class="small text-muted">
                  No indexed country installations through {{ selectedYear }}.
                </div>
              </div>

              <div>
                <div class="small fw-semibold mb-1">
                  Regulatory Clearances through {{ selectedYear }}
                </div>
                <div v-if="selectedCompanyMarketInfo.regimes.length" class="d-flex flex-wrap gap-1">
                  <span
                    v-for="item in selectedCompanyMarketInfo.regimes"
                    :key="item.regime"
                    class="badge bg-secondary"
                  >
                    {{ item.regime }}<template v-if="item.count > 1"> ({{ item.count }})</template>
                  </span>
                </div>
                <div v-else class="small text-muted">
                  No indexed commercial clearances through {{ selectedYear }}.
                </div>
              </div>
            </div>

            <!-- Column 2: Systems -->
            <div class="col-md-4">
              <div class="small fw-semibold mb-1">
                Systems through {{ selectedYear }} ({{ selectedCompanyRobotsAtYear.length }})
              </div>
              <ul v-if="selectedCompanyRobotsAtYear.length" class="list-unstyled mb-2 small inspector-scroll-sm">
                <li
                  v-for="r in selectedCompanyRobotsAtYear"
                  :key="r.id"
                  class="py-1 border-bottom inspector-row"
                >
                  <div class="d-flex align-items-center justify-content-between">
                    <router-link :to="'/robot/' + r.id">{{ r.name }}</router-link>
                    <span class="text-muted ms-2" style="white-space: nowrap;">
                      {{ r.introduction_year || '—' }}
                    </span>
                  </div>
                  <div
                    v-if="getRobotInstalledCodesAtYear(r, selectedYear).length"
                    class="text-muted"
                    style="font-size: 0.75rem;"
                  >
                    Installed: {{ getRobotInstalledCodesAtYear(r, selectedYear).join(', ') }}
                  </div>
                  <div
                    v-if="getRobotRegimesAtYear(r, selectedYear).length"
                    class="text-muted"
                    style="font-size: 0.75rem;"
                  >
                    Cleared: {{ getRobotRegimesAtYear(r, selectedYear).join(' · ') }}
                  </div>
                </li>
              </ul>
              <p v-else class="small text-muted mb-2">
                No robotic systems introduced by {{ selectedYear }}.
              </p>

              <div v-if="selectedCompanyFutureRobots.length" class="small text-muted">
                Later launches:
                <span v-for="(r, idx) in selectedCompanyFutureRobots" :key="r.id">
                  <router-link :to="'/robot/' + r.id">{{ r.name }}</router-link> ({{ r.introduction_year }})<span v-if="idx < selectedCompanyFutureRobots.length - 1">, </span>
                </span>
              </div>
            </div>

            <!-- Column 3: Ecosystem Links -->
            <div class="col-md-3">
              <div class="small fw-semibold mb-1">
                Ecosystem Links ({{ selectedCompanyRelationships.length }})
              </div>
              <ul v-if="selectedCompanyRelationships.length" class="list-unstyled mb-0 small inspector-scroll-sm">
                <li
                  v-for="rel in selectedCompanyRelationships"
                  :key="rel.id"
                  class="py-1 border-bottom inspector-row"
                >
                  <span class="badge me-1" :class="relBadgeClass(rel.type)">{{ rel.subtype || rel.type }}</span>
                  <span
                    v-if="isUnconfirmed(rel)"
                    class="badge badge-unconfirmed me-1"
                    :title="UNCONFIRMED_REL_NOTE"
                  >
                    Unconfirmed
                  </span>
                  <a
                    href="#"
                    @click.prevent="focusCompanyOnMap(rel.partnerId)"
                  >
                    {{ rel.partnerName }}
                  </a>
                  <span v-if="rel.year" class="text-muted"> ({{ rel.year }})</span>
                </li>
              </ul>
              <p v-if="hasUnconfirmedSelectedRel" class="small text-muted fst-italic mt-1 mb-0" style="font-size: 0.75rem;">
                {{ UNCONFIRMED_REL_NOTE }}
              </p>
              <p v-else class="small text-muted mb-0">
                No ecosystem links recorded by {{ selectedYear }}.
              </p>
            </div>
          </div>
        </div>
      </section>

      <!-- Legend & Notes -->
      <div class="card">
        <div class="card-body py-2 px-3 small">
          <div class="d-flex flex-wrap align-items-center gap-3">
            <span class="d-inline-flex align-items-center gap-1">
              <span class="legend-dot" style="background: #10b981; border-color: #047857;"></span>
              Active (with systems)
            </span>
            <span class="d-inline-flex align-items-center gap-1">
              <span class="legend-dot" style="background: #38bdf8; border-color: #0284c7;"></span>
              Pre-launch / parent
            </span>
            <span class="d-inline-flex align-items-center gap-1">
              <span class="legend-dot" style="background: #6366f1; border-color: #4338ca;"></span>
              Acquired / merged
            </span>
            <span class="d-inline-flex align-items-center gap-1">
              <span class="legend-dot" style="background: #ef4444; border-color: #b91c1c;"></span>
              Defunct / liquidated
            </span>
            <span class="text-muted">|</span>
            <span class="d-inline-flex align-items-center gap-1">
              <span>Installed systems:</span>
              <span
                v-for="step in marketLegendSteps"
                :key="step.label"
                class="d-inline-flex align-items-center gap-1 ms-1"
              >
                <span
                  class="legend-swatch"
                  :style="{ background: step.swatchBg, borderColor: step.border }"
                ></span>
                <span>{{ step.label }}</span>
              </span>
            </span>
            <span class="d-inline-flex align-items-center gap-1">
              <span class="legend-swatch legend-swatch-approved"></span>
              Regulatory cleared (no indexed installation yet)
            </span>
            <template v-if="showLinks || activeRelationships.length > 0">
              <span class="text-muted">|</span>
              <span class="d-inline-flex align-items-center gap-1">
                <span class="legend-line" style="border-top: 2px solid #3b82f6;"></span> M&amp;A
              </span>
              <span v-if="showOem" class="d-inline-flex align-items-center gap-1">
                <span class="legend-line" style="border-top: 2px dashed #f59e0b;"></span> OEM Supply
              </span>
              <span class="d-inline-flex align-items-center gap-1">
                <span class="legend-line" style="border-top: 2px dotted #a855f7;"></span> Alliance / JV
              </span>
              <span v-if="hasUnconfirmedActiveRel" class="d-inline-flex align-items-center gap-1">
                <span class="legend-line" style="border-top: 2px dotted #f59e0b; opacity: 0.75;"></span> Unconfirmed
              </span>
            </template>
          </div>
          <div class="text-muted mt-1" style="font-size: 0.78rem;">
            In the overview map, hover over a company circle to preview its current verified installations (solid emerald, darker with more systems installed) and regulatory-cleared markets without an indexed installation yet (dashed blue-slate). Click a company to isolate it along with its ecosystem partners and animate its timeline year by year; click the map background or × to restore all markers.
          </div>
        </div>
      </div>
    </main>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onBeforeUnmount, nextTick } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { feature as topoFeature } from 'topojson-client';
import worldAtlasCountries from 'world-atlas/countries-110m.json';
import { alpha2ToNumeric, getCountryName, getMicrostateCoords } from '../utils/countryCodes';
import { UNCONFIRMED_REL_NOTE, isUnconfirmed } from '../utils/verification.js';

const MIN_YEAR = 1985;
const MARKER_RADIUS = 7;
const PLAY_INTERVAL_MS = 600;
const FULL_WORLD_BOUNDS = [
  [-56, -172],
  [75, 180]
];

// Split antimeridian-crossing polygon rings (e.g. Russia, Fiji) cleanly at ±180° longitude
// so Leaflet never draws a bleeding horizontal fill across the globe.
function splitAntimeridianRing(ring) {
  let hasJump = false;
  for (let i = 1; i < ring.length; i++) {
    if (Math.abs(ring[i][0] - ring[i - 1][0]) > 180) {
      hasJump = true;
      break;
    }
  }
  if (!hasJump) return [ring];

  const unwrapped = ring.map(([lon, lat]) => [lon < 0 ? lon + 360 : lon, lat]);
  for (let i = 1; i < unwrapped.length; i++) {
    if (Math.abs(unwrapped[i][0] - unwrapped[i - 1][0]) > 180) {
      return [ring]; // polar ring (e.g. Antarctica)
    }
  }

  function clipHalf(pts, keepEast) {
    const inside = (p) => (keepEast ? p[0] <= 180 : p[0] >= 180);
    const out = [];
    const n = pts.length;
    for (let i = 0; i < n; i++) {
      const curr = pts[i];
      const prev = pts[(i + n - 1) % n];
      const cIn = inside(curr);
      const pIn = inside(prev);
      if (cIn !== pIn) {
        const dx = curr[0] - prev[0];
        const t = dx === 0 ? 0 : (180 - prev[0]) / dx;
        const y = prev[1] + t * (curr[1] - prev[1]);
        out.push([180, y]);
      }
      if (cIn) out.push(curr);
    }
    if (out.length < 3) return null;
    const shifted = keepEast ? out : out.map(([x, y]) => [x - 360, y]);
    const first = shifted[0];
    const last = shifted[shifted.length - 1];
    if (first[0] !== last[0] || first[1] !== last[1]) {
      shifted.push([first[0], first[1]]);
    }
    return shifted;
  }

  const open =
    unwrapped.length > 1 &&
    unwrapped[0][0] === unwrapped[unwrapped.length - 1][0] &&
    unwrapped[0][1] === unwrapped[unwrapped.length - 1][1]
      ? unwrapped.slice(0, -1)
      : unwrapped;

  const res = [];
  const east = clipHalf(open, true);
  const west = clipHalf(open, false);
  if (east) res.push(east);
  if (west) res.push(west);
  return res.length ? res : [ring];
}

function fixAntimeridianGeoJson(geoJson) {
  return {
    ...geoJson,
    features: geoJson.features.map((feat) => {
      const geom = feat.geometry;
      if (!geom) return feat;
      if (geom.type === 'Polygon') {
        const split = splitAntimeridianRing(geom.coordinates[0]);
        if (split.length === 1) return feat;
        return {
          ...feat,
          geometry: { type: 'MultiPolygon', coordinates: split.map((r) => [r]) }
        };
      }
      if (geom.type === 'MultiPolygon') {
        let changed = false;
        const nextPolys = [];
        for (const poly of geom.coordinates) {
          const split = splitAntimeridianRing(poly[0]);
          if (split.length > 1) {
            changed = true;
            for (const r of split) nextPolys.push([r]);
          } else {
            nextPolys.push(poly);
          }
        }
        if (!changed) return feat;
        return {
          ...feat,
          geometry: { type: 'MultiPolygon', coordinates: nextPolys }
        };
      }
      return feat;
    })
  };
}

// ISO 3166-1 numeric codes in world-atlas/countries-110m.json
const EU_EEA_CH_CODES = [
  '040', '056', '100', '191', '196', '203', '208', '233', '246', '250',
  '276', '300', '348', '352', '372', '380', '428', '440', '442', '528',
  '578', '616', '620', '642', '703', '705', '724', '752', '756', '826'
];

// Data refs
const route = useRoute();
const router = useRouter();
const companies = ref([]);
const robots = ref([]);
const relationships = ref([]);
const loading = ref(true);

// UI state
const searchQuery = ref('');
const searchDropdownOpen = ref(false);
const searchHighlightIdx = ref(0);
const selectedYear = ref(MIN_YEAR);
const isPlaying = ref(true);
const showLinks = ref(false);
const showExited = ref(true);
const showOem = ref(false);

// Selection & hover state
const selectedCompanyId = ref(null);
const hoveredCompanyId = ref(null);
const savedGlobalYear = ref(null);

// Dark mode reactive state
const isDark = ref(false);
let darkMediaQuery = null;

// Leaflet instances (non-reactive for performance)
let map = null;
let tileLayer = null;
let marketOverlayLayer = null;
let microstateLayerGroup = null;
let linksLayerGroup = null;
let pulseLayerGroup = null;
let markerLayerGroup = null;
const companyMarkers = new Map();
const companyBaseStyles = new Map();
let playTimer = null;
let lastRenderedYear = null;
let worldGeoJson = null;

const maxYear = computed(() => {
  const years = [2026];
  for (const r of robots.value) {
    if (r.introduction_year) years.push(Number(r.introduction_year));
    for (const reg of r.regulatory || []) {
      if (reg.year) years.push(Number(reg.year));
    }
    for (const inst of r.installations || []) {
      if (inst.year) years.push(Number(inst.year));
    }
  }
  return Math.max(...years);
});

// Dynamic timeline bounds: global (1985–maxYear) when browsing all, or scoped to the selected company
const selectedCompanyTimelineBounds = computed(() => {
  const c = selectedCompanyId.value ? companiesById.value.get(selectedCompanyId.value) : null;
  if (!c) return { min: MIN_YEAR, max: maxYear.value };

  const eventYears = [];
  for (const r of getCompanyRobots(c)) {
    if (r.introduction_year) eventYears.push(Number(r.introduction_year));
    if (r.lifecycle?.year) eventYears.push(Number(r.lifecycle.year));
    for (const reg of r.regulatory || []) {
      if (reg.year) eventYears.push(Number(reg.year));
    }
    for (const inst of r.installations || []) {
      if (inst.year) eventYears.push(Number(inst.year));
    }
  }
  for (const rel of relationships.value) {
    if ((rel.source === c.id || rel.target === c.id) && rel.year) {
      eventYears.push(Number(rel.year));
    }
  }
  if (c.status?.year) eventYears.push(Number(c.status.year));

  const founded = c.founded_year ? Number(c.founded_year) : null;
  let minY;
  if (founded && founded >= MIN_YEAR) {
    // Modern company: start at founding year (or earlier if an event precedes it)
    minY = eventYears.length ? Math.min(founded, ...eventYears) : founded;
  } else if (eventYears.length) {
    // Legacy pre-1985 medtech/industrial parent: start 1 year before its first robotics event
    minY = Math.max(MIN_YEAR, Math.min(...eventYears) - 1);
  } else {
    minY = MIN_YEAR;
  }
  minY = Math.max(MIN_YEAR, Math.min(minY, maxYear.value));

  const isActive = !c.status?.state || c.status.state === 'active';
  let maxY;
  if (isActive) {
    maxY = maxYear.value;
  } else {
    const latestEvent = eventYears.length ? Math.max(...eventYears) : minY;
    maxY = Math.min(maxYear.value, Math.max(minY, latestEvent));
  }

  // Keep at least a 1-year slider span so the range input stays interactive
  if (maxY <= minY) {
    if (minY > MIN_YEAR) minY = minY - 1;
    else maxY = Math.min(maxYear.value, minY + 1);
  }
  return { min: minY, max: maxY };
});

const timelineMinYear = computed(() => selectedCompanyTimelineBounds.value.min);
const timelineMaxYear = computed(() => selectedCompanyTimelineBounds.value.max);

const robotsById = computed(() => {
  const m = new Map();
  for (const r of robots.value) m.set(r.id, r);
  return m;
});

const companiesById = computed(() => {
  const m = new Map();
  for (const c of companies.value) m.set(c.id, c);
  return m;
});

// Search autocomplete matches (includes OEM suppliers when Show OEM suppliers is enabled)
const searchMatches = computed(() => {
  const q = searchQuery.value.trim().toLowerCase();
  if (!q) return [];
  const scored = [];
  for (const c of companies.value) {
    if (!showOem.value && c.company_type === 'oem') continue;
    if (!c.location) continue;
    const nameL = c.name.toLowerCase();
    const cityL = (c.location.city || '').toLowerCase();
    const countryL = (c.country || '').toLowerCase();
    if (nameL.startsWith(q)) {
      scored.push({ c, rank: 0 });
    } else if (nameL.includes(q)) {
      scored.push({ c, rank: 1 });
    } else if (cityL.includes(q) || countryL.includes(q)) {
      scored.push({ c, rank: 2 });
    }
  }
  scored.sort((a, b) => a.rank - b.rank || a.c.name.localeCompare(b.c.name));
  return scored.slice(0, 12).map((s) => s.c);
});

function getCompanyRobots(company) {
  return (company.robots || [])
    .map((id) => robotsById.value.get(id))
    .filter(Boolean);
}

function getCompanyStatusAtYear(company, year) {
  const st = company.status;
  if (!st || !st.state || st.state === 'active') return 'active';
  if (st.year && Number(st.year) > year) return 'active';
  return st.state;
}

function isExitedState(state) {
  return ['acquired', 'merged', 'defunct', 'liquidated', 'restructuring'].includes(state);
}

function formatStatusLabel(state) {
  if (!state || state === 'active') return 'Active';
  return state.charAt(0).toUpperCase() + state.slice(1);
}

function statusBadgeClass(state) {
  if (!state || state === 'active') return 'bg-success';
  if (state === 'acquired' || state === 'merged') return 'bg-primary';
  return 'bg-danger';
}

function relBadgeClass(type) {
  if (type === 'acquired' || type === 'merged') return 'bg-primary';
  if (type === 'oem') return 'bg-warning text-dark';
  return 'bg-info text-dark';
}

// Regulatory body -> jurisdiction mapping
function mapRegulatoryBodyToJurisdiction(body) {
  if (!body) return null;
  const norm = body.trim().toLowerCase();
  if (norm === 'fda ide') return null; // investigational only
  if (norm.startsWith('fda')) {
    return { regime: 'FDA (US)', codes: ['840'] };
  }
  if (norm === 'ce' || norm === 'ce mdr' || norm === 'ce mark') {
    return { regime: 'CE / CE MDR (Europe)', codes: EU_EEA_CH_CODES };
  }
  if (norm === 'ukca') {
    return { regime: 'UKCA (UK)', codes: ['826'] };
  }
  if (norm.includes('nmpa') || norm.includes('cfda')) {
    return { regime: 'NMPA (China)', codes: ['156'] };
  }
  if (norm.includes('pmda')) {
    return { regime: 'PMDA (Japan)', codes: ['392'] };
  }
  if (norm.includes('mfds')) {
    return { regime: 'MFDS (South Korea)', codes: ['410'] };
  }
  if (norm.includes('health canada')) {
    return { regime: 'Health Canada', codes: ['124'] };
  }
  if (norm.includes('tga')) {
    return { regime: 'TGA (Australia)', codes: ['036'] };
  }
  if (norm.includes('cdsco')) {
    return { regime: 'CDSCO (India)', codes: ['356'] };
  }
  if (norm.includes('anvisa')) {
    return { regime: 'ANVISA (Brazil)', codes: ['076'] };
  }
  return null;
}

function getRobotRegimesAtYear(robot, year) {
  const regimes = new Set();
  for (const reg of robot.regulatory || []) {
    const mapped = mapRegulatoryBodyToJurisdiction(reg.body);
    if (!mapped) continue;
    const regYear = reg.year
      ? Number(reg.year)
      : robot.introduction_year
        ? Number(robot.introduction_year)
        : null;
    if (regYear && regYear <= year) {
      regimes.add(mapped.regime);
    }
  }
  return Array.from(regimes);
}

function getRobotInstalledCodesAtYear(robot, year) {
  return (robot.installations || [])
    .filter((inst) => inst.year && Number(inst.year) <= year)
    .sort((a, b) => Number(a.year) - Number(b.year) || a.country_code.localeCompare(b.country_code))
    .map((inst) => `${inst.country_code} (${inst.year})`);
}

function getCompanyApprovedMarkets(company, year) {
  const codeRobots = new Map(); // isoNumericCode -> Set<robotId>
  const regimeRobots = new Map(); // regime -> Set<robotId>
  if (!company) return { codeCounts: new Map(), regimes: [] };

  for (const r of getCompanyRobots(company)) {
    for (const reg of r.regulatory || []) {
      const mapped = mapRegulatoryBodyToJurisdiction(reg.body);
      if (!mapped) continue;
      const regYear = reg.year
        ? Number(reg.year)
        : r.introduction_year
          ? Number(r.introduction_year)
          : null;
      if (!regYear || regYear > year) continue;

      if (!regimeRobots.has(mapped.regime)) regimeRobots.set(mapped.regime, new Set());
      regimeRobots.get(mapped.regime).add(r.id);

      for (const code of mapped.codes) {
        if (!codeRobots.has(code)) codeRobots.set(code, new Set());
        codeRobots.get(code).add(r.id);
      }
    }
  }

  const codeCounts = new Map();
  for (const [code, rSet] of codeRobots.entries()) {
    codeCounts.set(code, rSet.size);
  }

  const regimes = Array.from(regimeRobots.entries())
    .map(([regime, rSet]) => ({ regime, count: rSet.size }))
    .sort((a, b) => b.count - a.count || a.regime.localeCompare(b.regime));

  return { codeCounts, regimes };
}

// Verified first-in-country installations for a company through `year` (no filtering on `type`)
function getCompanyInstallations(company, year) {
  const numericRobots = new Map(); // isoNumericCode -> Set<robotId>
  const microRobots = new Map(); // alpha2 -> Set<robotId> for microstates absent from 110m polygons
  const byAlpha2 = new Map(); // alpha2 -> { country_code, name, robots: Set, earliestYear, earliestUrl }

  if (!company) return { codeCounts: new Map(), microCounts: new Map(), countries: [] };

  for (const r of getCompanyRobots(company)) {
    for (const inst of r.installations || []) {
      if (!inst.country_code || !inst.year || Number(inst.year) > year) continue;
      const cc = inst.country_code.toUpperCase();
      const instYear = Number(inst.year);

      if (!byAlpha2.has(cc)) {
        byAlpha2.set(cc, {
          country_code: cc,
          name: getCountryName(cc),
          robots: new Set([r.id]),
          earliestYear: instYear,
          earliestUrl: inst.url
        });
      } else {
        const entry = byAlpha2.get(cc);
        entry.robots.add(r.id);
        if (instYear < entry.earliestYear) {
          entry.earliestYear = instYear;
          entry.earliestUrl = inst.url;
        }
      }

      if (getMicrostateCoords(cc)) {
        if (!microRobots.has(cc)) microRobots.set(cc, new Set());
        microRobots.get(cc).add(r.id);
      } else {
        const num = alpha2ToNumeric(cc);
        if (num) {
          if (!numericRobots.has(num)) numericRobots.set(num, new Set());
          numericRobots.get(num).add(r.id);
        }
      }
    }
  }

  const codeCounts = new Map();
  for (const [num, rSet] of numericRobots.entries()) {
    codeCounts.set(num, rSet.size);
  }

  const microCounts = new Map();
  for (const [cc, rSet] of microRobots.entries()) {
    microCounts.set(cc, rSet.size);
  }

  const countries = Array.from(byAlpha2.values())
    .map((e) => ({
      country_code: e.country_code,
      name: e.name,
      count: e.robots.size,
      earliestYear: e.earliestYear,
      earliestUrl: e.earliestUrl
    }))
    .sort((a, b) => a.earliestYear - b.earliestYear || a.name.localeCompare(b.name));

  return { codeCounts, microCounts, countries };
}

function formatRegimeSummary(regimes) {
  return regimes
    .map((item) => (item.count > 1 ? `${item.regime} ×${item.count}` : item.regime))
    .join(', ');
}

function getInstalledFillStyle(count, dark) {
  const palette = dark
    ? [
        { fillColor: '#5eead4', fillOpacity: 0.24, color: '#2dd4bf' },
        { fillColor: '#2dd4bf', fillOpacity: 0.36, color: '#14b8a6' },
        { fillColor: '#14b8a6', fillOpacity: 0.48, color: '#5eead4' },
        { fillColor: '#0d9488', fillOpacity: 0.60, color: '#5eead4' },
        { fillColor: '#0f766e', fillOpacity: 0.74, color: '#99f6e4' }
      ]
    : [
        { fillColor: '#6ee7b7', fillOpacity: 0.34, color: '#059669' },
        { fillColor: '#34d399', fillOpacity: 0.46, color: '#047857' },
        { fillColor: '#10b981', fillOpacity: 0.56, color: '#065f46' },
        { fillColor: '#059669', fillOpacity: 0.66, color: '#064e3b' },
        { fillColor: '#047857', fillOpacity: 0.76, color: '#022c22' }
      ];
  const idx = Math.min(count, 5) - 1;
  return { ...palette[idx], weight: 1.3, dashArray: null };
}

function getRegulatoryOnlyStyle(dark) {
  return dark
    ? {
        fillColor: '#38bdf8',
        fillOpacity: 0.14,
        color: '#7dd3fc',
        weight: 1,
        dashArray: '4, 3'
      }
    : {
        fillColor: '#38bdf8',
        fillOpacity: 0.14,
        color: '#0284c7',
        weight: 1,
        dashArray: '4, 3'
      };
}

const marketLegendSteps = computed(() => {
  const labels = ['1', '2', '3', '4', '5+'];
  return labels.map((label, i) => {
    const st = getInstalledFillStyle(i + 1, isDark.value);
    const hex = st.fillColor.replace('#', '');
    const r = parseInt(hex.slice(0, 2), 16);
    const g = parseInt(hex.slice(2, 4), 16);
    const b = parseInt(hex.slice(4, 6), 16);
    return {
      label,
      swatchBg: `rgba(${r}, ${g}, ${b}, ${st.fillOpacity})`,
      border: st.color
    };
  });
});

// Active relationships for the currently selected company as of selectedYear
const selectedActiveRelationships = computed(() => {
  if (!selectedCompanyId.value) return [];
  const cid = selectedCompanyId.value;
  const year = selectedYear.value;
  return relationships.value.filter((rel) => {
    if (!showOem.value && rel.type === 'oem') return false;
    if (rel.year && Number(rel.year) > year) return false;
    return rel.source === cid || rel.target === cid;
  });
});

// Companies visible on the map (respects showOem toggle):
// - When a company is selected, show ONLY that company (once founded) and partners whose relationship exists by selectedYear
// - Otherwise show all companies founded by selectedYear (respecting exited and OEM toggles)
const visibleCompanies = computed(() => {
  const year = selectedYear.value;

  if (selectedCompanyId.value) {
    const cid = selectedCompanyId.value;
    const result = [];
    const seen = new Set();

    const main = companiesById.value.get(cid);
    if (main && (showOem.value || main.company_type !== 'oem') && main.location && typeof main.location.lat === 'number' && typeof main.location.lng === 'number') {
      const founded = main.founded_year ? Number(main.founded_year) : MIN_YEAR;
      if (founded <= year) {
        result.push(main);
        seen.add(main.id);
      }
    }

    for (const rel of selectedActiveRelationships.value) {
      const partnerId = rel.source === cid ? rel.target : rel.source;
      if (seen.has(partnerId)) continue;
      const partner = companiesById.value.get(partnerId);
      if (
        partner &&
        (showOem.value || partner.company_type !== 'oem') &&
        partner.location &&
        typeof partner.location.lat === 'number' &&
        typeof partner.location.lng === 'number'
      ) {
        result.push(partner);
        seen.add(partner.id);
      }
    }
    return result;
  }

  return companies.value.filter((c) => {
    if (!showOem.value && c.company_type === 'oem') return false;
    if (!c.location || typeof c.location.lat !== 'number' || typeof c.location.lng !== 'number') {
      return false;
    }
    const founded = c.founded_year ? Number(c.founded_year) : MIN_YEAR;
    if (founded > year) return false;

    const st = getCompanyStatusAtYear(c, year);
    if (!showExited.value && isExitedState(st)) return false;

    return true;
  });
});

const visibleCompanyIds = computed(() => new Set(visibleCompanies.value.map((c) => c.id)));

const activeRelationships = computed(() => {
  const year = selectedYear.value;
  const vis = visibleCompanyIds.value;
  if (selectedCompanyId.value) {
    return selectedActiveRelationships.value.filter(
      (rel) => vis.has(rel.source) && vis.has(rel.target)
    );
  }
  return relationships.value.filter((rel) => {
    if (!showOem.value && rel.type === 'oem') return false;
    if (rel.year && Number(rel.year) > year) return false;
    return vis.has(rel.source) && vis.has(rel.target);
  });
});

const activeRelationshipsCount = computed(() => activeRelationships.value.length);
const hasUnconfirmedActiveRel = computed(() => activeRelationships.value.some(isUnconfirmed));

// Active company whose approved & installed market areas are highlighted.
// In the main map (no selection), hovering previews current (as-of-now) installations & clearances;
// when a company is selected, shading animates along selectedYear.
const activeMarketCompanyId = computed(() =>
  selectedCompanyId.value ? selectedCompanyId.value : hoveredCompanyId.value
);
const activeMarketYear = computed(() =>
  selectedCompanyId.value ? selectedYear.value : maxYear.value
);
const activeMarketCompany = computed(() =>
  activeMarketCompanyId.value ? companiesById.value.get(activeMarketCompanyId.value) || null : null
);
const activeMarketInfo = computed(() =>
  getCompanyApprovedMarkets(activeMarketCompany.value, activeMarketYear.value)
);
const activeInstallInfo = computed(() =>
  getCompanyInstallations(activeMarketCompany.value, activeMarketYear.value)
);

// Inspector computed properties
const selectedCompany = computed(() =>
  selectedCompanyId.value ? companiesById.value.get(selectedCompanyId.value) || null : null
);

const selectedCompanyMarketInfo = computed(() =>
  getCompanyApprovedMarkets(selectedCompany.value, selectedYear.value)
);

const selectedCompanyInstallInfo = computed(() =>
  getCompanyInstallations(selectedCompany.value, selectedYear.value)
);

const selectedCompanyRobotsAtYear = computed(() => {
  if (!selectedCompany.value) return [];
  const year = selectedYear.value;
  return getCompanyRobots(selectedCompany.value)
    .filter((r) => !r.introduction_year || Number(r.introduction_year) <= year)
    .sort((a, b) => (Number(b.introduction_year) || 0) - (Number(a.introduction_year) || 0));
});

const selectedCompanyFutureRobots = computed(() => {
  if (!selectedCompany.value) return [];
  const year = selectedYear.value;
  return getCompanyRobots(selectedCompany.value)
    .filter((r) => r.introduction_year && Number(r.introduction_year) > year)
    .sort((a, b) => Number(a.introduction_year) - Number(b.introduction_year));
});

const selectedCompanyRelationships = computed(() => {
  if (!selectedCompany.value) return [];
  const cid = selectedCompany.value.id;
  const year = selectedYear.value;
  return relationships.value
    .filter((rel) => (!rel.year || Number(rel.year) <= year) && (rel.source === cid || rel.target === cid))
    .map((rel) => {
      const partnerId = rel.source === cid ? rel.target : rel.source;
      const partner = companiesById.value.get(partnerId);
      return {
        ...rel,
        partnerId,
        partnerName: partner ? partner.name : partnerId
      };
    })
    .sort((a, b) => (Number(b.year) || 0) - (Number(a.year) || 0));
});

const hasUnconfirmedSelectedRel = computed(() =>
  selectedCompanyRelationships.value.some(isUnconfirmed)
);

// Search & selection helpers
function onSearchInput() {
  searchHighlightIdx.value = 0;
  searchDropdownOpen.value = searchQuery.value.trim().length > 0;
}

function onSearchFocus() {
  const q = searchQuery.value.trim();
  if (!q) return;
  if (selectedCompany.value && q === selectedCompany.value.name) return;
  searchDropdownOpen.value = true;
}

function moveSearchHighlight(delta) {
  if (!searchMatches.value.length) return;
  searchDropdownOpen.value = true;
  const n = searchMatches.value.length;
  searchHighlightIdx.value = (searchHighlightIdx.value + delta + n) % n;
}

function closeSearchDropdown() {
  searchDropdownOpen.value = false;
}

function clearSearch() {
  searchQuery.value = '';
  searchDropdownOpen.value = false;
  searchHighlightIdx.value = 0;
  if (selectedCompanyId.value) {
    clearSelection();
  }
}

function clearSelection() {
  pausePlayback();
  const prevComp = selectedCompanyId.value ? companiesById.value.get(selectedCompanyId.value) : null;
  selectedCompanyId.value = null;
  hoveredCompanyId.value = null;
  if (prevComp && searchQuery.value === prevComp.name) {
    searchQuery.value = '';
  }
  if (savedGlobalYear.value !== null) {
    selectedYear.value = Math.max(MIN_YEAR, Math.min(maxYear.value, savedGlobalYear.value));
    savedGlobalYear.value = null;
  }
  if (route.query.company) {
    const nextQuery = { ...route.query };
    delete nextQuery.company;
    router.replace({ path: '/map', query: nextQuery });
  }
}

function selectHighlightedSearchMatch() {
  if (!searchMatches.value.length) return;
  const target = searchMatches.value[searchHighlightIdx.value] || searchMatches.value[0];
  if (target) selectCompanyFromSearch(target);
}

function selectCompanyFromSearch(company) {
  pausePlayback();
  if (company.company_type === 'oem' && !showOem.value) {
    showOem.value = true;
  }
  searchQuery.value = company.name;
  searchDropdownOpen.value = false;
  searchHighlightIdx.value = 0;

  if (!selectedCompanyId.value && savedGlobalYear.value === null) {
    savedGlobalYear.value = selectedYear.value;
  }

  hoveredCompanyId.value = null;
  selectedCompanyId.value = company.id;
}

function resolveCompanyParam(param) {
  if (!param || !companies.value.length) return null;
  const raw = Array.isArray(param) ? param[0] : String(param);
  if (!raw) return null;
  const direct = companiesById.value.get(raw);
  if (direct) return direct;
  const lower = raw.trim().toLowerCase();
  return companies.value.find(
    (c) => (c.id && c.id.toLowerCase() === lower) || (c.name && c.name.toLowerCase() === lower)
  ) || null;
}

function applyRouteCompanyQuery() {
  const target = resolveCompanyParam(route.query.company);
  if (!target || !target.location) return false;
  if (selectedCompanyId.value === target.id) return true;
  if (savedGlobalYear.value === null) {
    savedGlobalYear.value = maxYear.value;
  }
  selectCompanyFromSearch(target);
  return true;
}

// Theme helpers
function updateDarkMode() {
  const attr = document.documentElement.getAttribute('data-theme');
  if (attr === 'dark') isDark.value = true;
  else if (attr === 'light') isDark.value = false;
  else isDark.value = Boolean(darkMediaQuery && darkMediaQuery.matches);
}

// Playback controls
function pausePlayback() {
  isPlaying.value = false;
  if (playTimer) {
    clearInterval(playTimer);
    playTimer = null;
  }
}

function startPlaybackTimer() {
  if (playTimer) clearInterval(playTimer);
  playTimer = setInterval(() => {
    if (selectedYear.value >= timelineMaxYear.value) {
      pausePlayback();
      return;
    }
    selectedYear.value += 1;
  }, PLAY_INTERVAL_MS);
}

function togglePlay() {
  if (isPlaying.value) {
    pausePlayback();
  } else {
    if (selectedYear.value >= timelineMaxYear.value) {
      selectedYear.value = timelineMinYear.value;
    }
    isPlaying.value = true;
    startPlaybackTimer();
  }
}

function stepYear(delta) {
  pausePlayback();
  const next = selectedYear.value + delta;
  selectedYear.value = Math.max(timelineMinYear.value, Math.min(timelineMaxYear.value, next));
}

function resetMapView() {
  pausePlayback();
  selectedCompanyId.value = null;
  hoveredCompanyId.value = null;
  savedGlobalYear.value = null;
  searchQuery.value = '';
  searchDropdownOpen.value = false;
  searchHighlightIdx.value = 0;

  if (route.query.company) {
    const nextQuery = { ...route.query };
    delete nextQuery.company;
    router.replace({ path: '/map', query: nextQuery });
  }

  if (map) {
    map.fitBounds(FULL_WORLD_BOUNDS, { padding: [8, 8], animate: true });
  }

  lastRenderedYear = null;
  selectedYear.value = MIN_YEAR;
  isPlaying.value = true;
  startPlaybackTimer();
}

function focusCompanyOnMap(companyId) {
  const c = companiesById.value.get(companyId);
  if (!c) return;
  selectCompanyFromSearch(c);
}

// Deterministic zoom-adaptive separation for exact co-located HQs (Paris, SF, Shanghai, Beijing, etc.)
function computeDisplayCoords(visibleList) {
  const groups = new Map();
  for (const c of visibleList) {
    const key = `${c.location.lat.toFixed(2)},${c.location.lng.toFixed(2)}`;
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(c);
  }
  const zoom = map ? map.getZoom() : 2.25;
  const spreadDeg = Math.max(0.015, Math.min(0.95, 1.5 / Math.pow(2, zoom - 2)));

  const coordsMap = new Map();
  for (const group of groups.values()) {
    if (group.length === 1) {
      const c = group[0];
      coordsMap.set(c.id, [c.location.lat, c.location.lng]);
    } else {
      group.sort((a, b) => a.id.localeCompare(b.id));
      const n = group.length;
      const cosLat = Math.max(0.35, Math.cos((group[0].location.lat * Math.PI) / 180));
      group.forEach((c, i) => {
        const angle = (2 * Math.PI * i) / n + Math.PI / 6;
        const dLat = Math.sin(angle) * spreadDeg * 0.65;
        const dLng = (Math.cos(angle) * spreadDeg * 0.65) / cosLat;
        coordsMap.set(c.id, [c.location.lat + dLat, c.location.lng + dLng]);
      });
    }
  }
  return coordsMap;
}

function buildCurvedArc(p1, p2) {
  const [lat1, lng1] = p1;
  const [lat2, lng2] = p2;
  const dLat = lat2 - lat1;
  const dLng = lng2 - lng1;
  const dist = Math.hypot(dLat, dLng);
  if (dist < 0.01) return [p1, p2];

  const midLat = (lat1 + lat2) / 2;
  const midLng = (lng1 + lng2) / 2;
  const bend = Math.min(10, dist * 0.16);
  const nx = -dLat / dist;
  const ny = dLng / dist;
  const ctrlLat = Math.max(-80, Math.min(80, midLat + ny * bend));
  const ctrlLng = midLng + nx * bend;

  const pts = [];
  const steps = 20;
  for (let i = 0; i <= steps; i++) {
    const t = i / steps;
    const inv = 1 - t;
    const lat = inv * inv * lat1 + 2 * inv * t * ctrlLat + t * t * lat2;
    const lng = inv * inv * lng1 + 2 * inv * t * ctrlLng + t * t * lng2;
    pts.push([lat, lng]);
  }
  return pts;
}

function companyColors(statusAtYear, systemsCount) {
  const dark = isDark.value;
  if (statusAtYear === 'acquired' || statusAtYear === 'merged') {
    return {
      fill: '#6366f1',
      stroke: dark ? '#a5b4fc' : '#3730a3',
      fillOpacity: 0.78
    };
  }
  if (isExitedState(statusAtYear)) {
    return {
      fill: '#ef4444',
      stroke: dark ? '#fca5a5' : '#991b1b',
      fillOpacity: 0.62
    };
  }
  if (systemsCount <= 0) {
    return {
      fill: '#38bdf8',
      stroke: dark ? '#bae6fd' : '#0369a1',
      fillOpacity: 0.72
    };
  }
  return {
    fill: '#10b981',
    stroke: dark ? '#a7f3d0' : '#047857',
    fillOpacity: 0.86
  };
}

// Option A layered shading:
// 1. Solid emerald/teal (darkening by system count) for verified installations
// 2. Subtle blue-slate dashed outline for regulatory-cleared countries without an indexed installation yet
function styleMarketOverlay() {
  if (!marketOverlayLayer) return;
  const installedCounts = activeInstallInfo.value.codeCounts;
  const approvedCounts = activeMarketInfo.value.codeCounts;
  const dark = isDark.value;

  marketOverlayLayer.setStyle((feat) => {
    const code = feat.id != null ? String(feat.id).padStart(3, '0') : '';
    if (!code) {
      return { fillColor: 'transparent', fillOpacity: 0, color: 'transparent', weight: 0 };
    }
    const instCount = installedCounts.get(code) || 0;
    if (instCount > 0) {
      return getInstalledFillStyle(instCount, dark);
    }
    const regCount = approvedCounts.get(code) || 0;
    if (regCount > 0) {
      return getRegulatoryOnlyStyle(dark);
    }
    return {
      fillColor: 'transparent',
      fillOpacity: 0,
      color: 'transparent',
      weight: 0
    };
  });

  // Render subtle indicator circles for installed microstates (e.g. Singapore, Hong Kong, Malta)
  if (microstateLayerGroup) {
    microstateLayerGroup.clearLayers();
    for (const [cc, count] of activeInstallInfo.value.microCounts.entries()) {
      const coords = getMicrostateCoords(cc);
      if (!coords) continue;
      const st = getInstalledFillStyle(count, dark);
      L.circleMarker(coords, {
        radius: 6.5,
        interactive: false,
        fillColor: st.fillColor,
        fillOpacity: Math.min(0.85, st.fillOpacity + 0.15),
        color: st.color,
        weight: 1.5
      }).addTo(microstateLayerGroup);
    }
  }
}

function initMap() {
  if (map) return;
  const el = document.getElementById('medmachina-map');
  if (!el) return;

  map = L.map(el, {
    center: [22, 8],
    zoom: 1.7,
    minZoom: 1,
    maxZoom: 13,
    zoomSnap: 0.1,
    worldCopyJump: true
  });

  tileLayer = L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors',
    maxZoom: 18
  }).addTo(map);

  // Non-interactive country & microstate overlays underneath markers so hovering circles never flickers
  if (worldGeoJson) {
    marketOverlayLayer = L.geoJSON(worldGeoJson, {
      interactive: false,
      style: () => ({
        fillColor: 'transparent',
        fillOpacity: 0,
        color: 'transparent',
        weight: 0
      })
    }).addTo(map);
  }
  microstateLayerGroup = L.layerGroup().addTo(map);

  linksLayerGroup = L.layerGroup().addTo(map);
  pulseLayerGroup = L.layerGroup().addTo(map);
  markerLayerGroup = L.layerGroup().addTo(map);

  map.on('zoomend', () => {
    renderCompaniesLayer(false);
  });

  // Clicking empty map restores all companies
  map.on('click', () => {
    clearSelection();
  });

  setTimeout(() => {
    if (map) {
      map.invalidateSize();
      map.fitBounds(FULL_WORLD_BOUNDS, { padding: [8, 8], animate: false });
    }
  }, 60);
}

function renderCompaniesLayer(allowPulse) {
  if (!map || !markerLayerGroup) return;

  const year = selectedYear.value;
  const yearChanged = allowPulse && lastRenderedYear !== null && lastRenderedYear !== year;
  const list = visibleCompanies.value;
  const coordsMap = computeDisplayCoords(list);

  if (yearChanged && pulseLayerGroup) {
    pulseLayerGroup.clearLayers();
  }

  // Draw ecosystem arcs (always shown for selected company's ecosystem, or when toggled on globally)
  if (linksLayerGroup) {
    linksLayerGroup.clearLayers();
    if (selectedCompanyId.value || showLinks.value) {
      for (const rel of activeRelationships.value) {
        const p1 = coordsMap.get(rel.source);
        const p2 = coordsMap.get(rel.target);
        if (!p1 || !p2) continue;

        const src = companiesById.value.get(rel.source);
        const tgt = companiesById.value.get(rel.target);

        const unconfirmed = isUnconfirmed(rel);

        let color = '#a855f7';
        let dashArray = '3, 5';
        if (rel.type === 'acquired' || rel.type === 'merged') {
          color = '#3b82f6';
          dashArray = null;
        } else if (rel.type === 'oem') {
          color = '#f59e0b';
          dashArray = '6, 4';
        }
        if (unconfirmed) {
          dashArray = '2, 6';
        }

        const arc = L.polyline(buildCurvedArc(p1, p2), {
          color,
          weight: selectedCompanyId.value ? 2.4 : 1.8,
          opacity: unconfirmed
            ? (selectedCompanyId.value ? 0.65 : 0.45)
            : (selectedCompanyId.value ? 0.85 : 0.7),
          dashArray
        });

        const tooltipHtml = `
          <div class="mm-tooltip">
            <strong>${src?.name || rel.source} → ${tgt?.name || rel.target}</strong><br/>
            <span>${rel.subtype || rel.type}${rel.year ? ` (${rel.year})` : ''}</span>${unconfirmed ? ' <span class="badge badge-unconfirmed">Unconfirmed</span>' : ''}
            ${unconfirmed ? `<div class="mt-1 fst-italic" style="max-width: 240px; white-space: normal; opacity: 0.85;">${UNCONFIRMED_REL_NOTE}</div>` : ''}
            ${rel.note ? `<div class="mt-1" style="max-width: 240px; white-space: normal;">${rel.note}</div>` : ''}
          </div>
        `;
        arc.bindTooltip(tooltipHtml, { sticky: true });
        arc.addTo(linksLayerGroup);
      }
    }
  }

  // Track partners whose relationship with the selected company formed in this exact year
  const linkedThisYearIds = new Set();
  if (selectedCompanyId.value) {
    for (const rel of selectedActiveRelationships.value) {
      if (Number(rel.year) === year) {
        const partnerId = rel.source === selectedCompanyId.value ? rel.target : rel.source;
        linkedThisYearIds.add(partnerId);
      }
    }
  }

  const activeIds = new Set();
  for (const c of list) {
    activeIds.add(c.id);
    const compRobots = getCompanyRobots(c);
    const robotsAtYear = compRobots.filter(
      (r) => !r.introduction_year || Number(r.introduction_year) <= year
    );
    const launchedThisYear = compRobots.some((r) => Number(r.introduction_year) === year);
    const foundedThisYear = Number(c.founded_year) === year;
    const statusAtYear = getCompanyStatusAtYear(c, year);
    const previewYear = selectedCompanyId.value ? year : maxYear.value;
    const installs = getCompanyInstallations(c, previewYear);
    const markets = getCompanyApprovedMarkets(c, previewYear);
    const coords = coordsMap.get(c.id);
    const colors = companyColors(statusAtYear, robotsAtYear.length);
    const isFocused = selectedCompanyId.value === c.id || hoveredCompanyId.value === c.id;

    const baseStyle = {
      radius: MARKER_RADIUS,
      fillColor: colors.fill,
      color: colors.stroke,
      weight: launchedThisYear || foundedThisYear ? 2.2 : 1.5,
      fillOpacity: colors.fillOpacity
    };
    companyBaseStyles.set(c.id, baseStyle);

    const style = isFocused
      ? { ...baseStyle, radius: MARKER_RADIUS + 2, color: '#facc15', weight: 3 }
      : baseStyle;

    const statusPart = statusAtYear !== 'active' ? ` · <em>${formatStatusLabel(statusAtYear)}</em>` : '';
    const installLine = installs.countries.length
      ? `<br/><span>Installed (${previewYear}): <strong>${installs.countries.length} ${installs.countries.length === 1 ? 'country' : 'countries'}</strong></span>`
      : '';
    const marketsLine = markets.regimes.length
      ? `<br/><span>Cleared (${previewYear}): <strong>${formatRegimeSummary(markets.regimes)}</strong></span>`
      : !installs.countries.length
        ? `<br/><span>No indexed installations or clearances through ${previewYear}</span>`
        : '';

    const tooltipHtml = `
      <div class="mm-tooltip">
        <strong>${c.name}</strong><br/>
        <span>${c.location.city}, ${c.country}${c.founded_year ? ` (Est. ${c.founded_year})` : ''}${statusPart}</span>${installLine}${marketsLine}
      </div>
    `;

    let marker = companyMarkers.get(c.id);
    if (!marker) {
      marker = L.circleMarker(coords, style);
      marker.bindTooltip(tooltipHtml, { direction: 'top', offset: [0, -8] });
      marker.on('mouseover', () => {
        if (!selectedCompanyId.value) {
          hoveredCompanyId.value = c.id;
        }
      });
      marker.on('mouseout', () => {
        if (hoveredCompanyId.value === c.id) {
          hoveredCompanyId.value = null;
        }
      });
      marker.on('click', (ev) => {
        L.DomEvent.stopPropagation(ev);
        pausePlayback();
        if (!selectedCompanyId.value) {
          savedGlobalYear.value = selectedYear.value;
        }
        searchQuery.value = c.name;
        searchDropdownOpen.value = false;
        searchHighlightIdx.value = 0;
        hoveredCompanyId.value = null;
        selectedCompanyId.value = c.id;
      });
      marker.addTo(markerLayerGroup);
      companyMarkers.set(c.id, marker);
    } else {
      marker.setLatLng(coords);
      marker.setStyle(style);
      marker.setRadius(style.radius);
      marker.setTooltipContent(tooltipHtml);
    }

    if (selectedCompanyId.value === c.id) {
      marker.bringToFront();
    }

    if (yearChanged && (foundedThisYear || launchedThisYear || linkedThisYearIds.has(c.id)) && pulseLayerGroup) {
      const pulseSize = MARKER_RADIUS * 2 + 18;
      const pulseClass = foundedThisYear || linkedThisYearIds.has(c.id) ? 'mm-pulse-founded' : 'mm-pulse-launch';
      const pulseIcon = L.divIcon({
        className: 'mm-pulse-wrapper',
        iconSize: [pulseSize, pulseSize],
        iconAnchor: [pulseSize / 2, pulseSize / 2],
        html: `<div class="mm-pulse-ring ${pulseClass}"></div>`
      });
      L.marker(coords, { icon: pulseIcon, interactive: false }).addTo(pulseLayerGroup);
    }
  }

  for (const [id, marker] of companyMarkers.entries()) {
    if (!activeIds.has(id)) {
      markerLayerGroup.removeLayer(marker);
      companyMarkers.delete(id);
      companyBaseStyles.delete(id);
    }
  }

  lastRenderedYear = year;
}

function updateMarkerHighlights() {
  for (const [id, marker] of companyMarkers.entries()) {
    const base = companyBaseStyles.get(id);
    if (!base) continue;
    const isFocused = selectedCompanyId.value === id || hoveredCompanyId.value === id;
    if (isFocused) {
      marker.setStyle({ ...base, color: '#facc15', weight: 3 });
      marker.setRadius(MARKER_RADIUS + 2);
    } else {
      marker.setStyle(base);
      marker.setRadius(base.radius);
    }
  }
}

function handleDocumentClick(e) {
  if (!e.target.closest('.company-search-wrap')) {
    searchDropdownOpen.value = false;
  }
}

function handleKeydown(e) {
  if (e.key === 'Escape' && selectedCompanyId.value && !searchDropdownOpen.value) {
    clearSelection();
  }
}

// When a company is selected, show the full world, rewind to its start year, and auto-play its timeline
watch(selectedCompanyId, (newId) => {
  if (newId) {
    pausePlayback();
    if (map) {
      map.fitBounds(FULL_WORLD_BOUNDS, { padding: [8, 8], animate: true });
    }
    lastRenderedYear = null;
    selectedYear.value = selectedCompanyTimelineBounds.value.min;
    isPlaying.value = true;
    startPlaybackTimer();
  }
});

// Market overlay updates instantaneously on hover/selection/year/theme
watch([activeMarketCompanyId, activeMarketYear, isDark], () => {
  styleMarketOverlay();
});

// Hover-only highlight update without rebuilding tooltips or SVG DOM order
watch(hoveredCompanyId, () => {
  updateMarkerHighlights();
});

// Clear selection if user hides OEM suppliers while an OEM supplier is isolated
watch(showOem, (val) => {
  if (!val && selectedCompany.value?.company_type === 'oem') {
    clearSelection();
  }
});

// Re-render markers when selection (isolate vs all), year, links, exited/OEM filters, or theme change
watch([selectedCompanyId, selectedYear, showLinks, showExited, showOem, isDark], () => {
  renderCompaniesLayer(true);
});

watch(() => route.query.company, () => {
  if (companies.value.length && route.query.company) {
    applyRouteCompanyQuery();
  }
});

onMounted(async () => {
  document.addEventListener('click', handleDocumentClick);
  document.addEventListener('keydown', handleKeydown);
  darkMediaQuery = window.matchMedia('(prefers-color-scheme: dark)');
  updateDarkMode();
  darkMediaQuery.addEventListener('change', updateDarkMode);

  worldGeoJson = fixAntimeridianGeoJson(
    topoFeature(worldAtlasCountries, worldAtlasCountries.objects.countries)
  );

  try {
    const [compRes, robRes, relRes] = await Promise.all([
      fetch('/companies.json'),
      fetch('/robots.json'),
      fetch('/relationships.json')
    ]);
    companies.value = await compRes.json();
    robots.value = await robRes.json();
    relationships.value = await relRes.json();
    selectedYear.value = MIN_YEAR;
  } catch (err) {
    console.error('Error loading Med Machina map data:', err);
  } finally {
    loading.value = false;
    await nextTick();
    initMap();
    if (!applyRouteCompanyQuery()) {
      renderCompaniesLayer(false);
      styleMarketOverlay();
      if (isPlaying.value) {
        startPlaybackTimer();
      }
    } else {
      await nextTick();
      renderCompaniesLayer(false);
      styleMarketOverlay();
    }
  }
});

onBeforeUnmount(() => {
  pausePlayback();
  document.removeEventListener('click', handleDocumentClick);
  document.removeEventListener('keydown', handleKeydown);
  if (darkMediaQuery) {
    darkMediaQuery.removeEventListener('change', updateDarkMode);
  }
  if (map) {
    map.remove();
    map = null;
  }
});
</script>

<style scoped>
.company-search-dropdown {
  position: absolute;
  top: calc(100% + 2px);
  left: 0;
  right: 0;
  z-index: 1200;
  max-height: 290px;
  overflow-y: auto;
}

.search-meta {
  font-size: 0.74rem;
}

.timeline-year-badge {
  font-size: 0.95rem;
  font-weight: 700;
  padding: 0.35rem 0.6rem;
  min-width: 54px;
  text-align: center;
}

.map-subcontrols {
  border-color: var(--color-border) !important;
}

.map-stage {
  border: 1px solid var(--color-border);
  border-radius: 0.5rem;
  overflow: hidden;
  background-color: var(--color-background-soft);
}

.medmachina-map-canvas {
  width: 100%;
  height: clamp(420px, 58vh, 560px);
  background: #e2e8f0;
  z-index: 1;
}

.map-loading-overlay {
  position: absolute;
  inset: 0;
  z-index: 1000;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(0, 0, 0, 0.15);
}

.inspector-scroll-sm {
  max-height: 170px;
  overflow-y: auto;
}

.inspector-row {
  border-color: var(--color-border) !important;
}

.legend-dot {
  display: inline-block;
  width: 11px;
  height: 11px;
  border-radius: 50%;
  border: 1.5px solid;
}

.legend-line {
  display: inline-block;
  width: 18px;
  height: 0;
}

.legend-swatch {
  display: inline-block;
  width: 16px;
  height: 11px;
  border-radius: 2px;
  border: 1px solid #047857;
}

.legend-swatch-approved {
  background: rgba(56, 189, 248, 0.16);
  border: 1px dashed #0284c7;
}

@media (max-width: 768px) {
  .medmachina-map-canvas {
    height: 380px;
  }
}
</style>

<style>
/* Global Leaflet overrides for Med Machina light/dark mode & pulse animations */
.medmachina-map-canvas .leaflet-tile-pane {
  filter: grayscale(25%) contrast(0.96) brightness(1.02);
}

@media (prefers-color-scheme: dark) {
  :root:not([data-theme='light']) .medmachina-map-canvas {
    background: #0f172a;
  }
  :root:not([data-theme='light']) .medmachina-map-canvas .leaflet-tile-pane {
    filter: invert(100%) hue-rotate(180deg) brightness(90%) contrast(90%) saturate(0.65);
  }
  :root:not([data-theme='light']) .medmachina-map-canvas .leaflet-control-attribution {
    background: rgba(15, 23, 42, 0.78);
    color: #cbd5e1;
  }
  :root:not([data-theme='light']) .medmachina-map-canvas .leaflet-tooltip {
    background: #1e293b;
    color: #f8fafc;
    border-color: #475569;
  }
}

[data-theme='dark'] .medmachina-map-canvas {
  background: #0f172a;
}

[data-theme='dark'] .medmachina-map-canvas .leaflet-tile-pane {
  filter: invert(100%) hue-rotate(180deg) brightness(90%) contrast(90%) saturate(0.65);
}

[data-theme='dark'] .medmachina-map-canvas .leaflet-tooltip {
  background: #1e293b;
  color: #f8fafc;
  border-color: #475569;
}

.mm-tooltip {
  font-size: 0.82rem;
  line-height: 1.35;
}

.mm-pulse-wrapper {
  pointer-events: none;
}

.mm-pulse-ring {
  width: 100%;
  height: 100%;
  border-radius: 50%;
  box-sizing: border-box;
  animation: mmMapPulse 0.95s ease-out 1 forwards;
}

.mm-pulse-founded {
  border: 2.5px solid #38bdf8;
  background: rgba(56, 189, 248, 0.25);
}

.mm-pulse-launch {
  border: 2.5px solid #10b981;
  background: rgba(16, 185, 129, 0.22);
}

@keyframes mmMapPulse {
  0% {
    transform: scale(0.45);
    opacity: 0.95;
  }
  100% {
    transform: scale(1.75);
    opacity: 0;
  }
}
</style>
