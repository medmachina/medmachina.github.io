<template>
  <div class="project-detail">
    <div class="mb-3 pb-2 border-bottom">
      <h1 class="project-title mb-0">
        {{ filteredProject["name"] }}
        <span v-if="companyInfo" style="font-size:.85em;">(<router-link :to="`/company/${companyInfo.id}`">{{ companyInfo.name }}</router-link>)</span>
      </h1>
    </div>

    <div class="container-fluid px-0">

      <!-- Information card -->
      <div class="card mb-4">
        <div class="card-body">
          <h2 class="card-title h5">Information</h2>
          <p v-if="projectCategories.length > 0" class="mb-2 d-flex flex-wrap align-items-center gap-2">
            <strong>{{ projectCategories.length > 1 ? 'Categories:' : 'Category:' }}</strong>
            <router-link
              v-for="cat in projectCategories"
              :key="cat"
              :to="{ path: '/', query: { category: cat } }"
              class="badge category-cloud-badge text-decoration-none"
              :title="getCategoryDescription(cat)"
            >
              {{ cat }}
            </router-link>
          </p>
          <p v-if="filteredProject.lifecycle" class="mb-2">
            <strong>Status:</strong>
            <span class="badge ms-2 status-pill" :class="getLifecycleBadgeClass(filteredProject.lifecycle.status)">
              {{ formatLifecycleStatus(filteredProject.lifecycle.status) }}
            </span>
            <span v-if="filteredProject.lifecycle.year" class="ms-1 text-muted">({{ filteredProject.lifecycle.year }})</span>
            <span v-if="filteredProject.lifecycle.note" class="ms-2 small">{{ filteredProject.lifecycle.note }}</span>
            <a v-if="filteredProject.lifecycle.source_url" :href="filteredProject.lifecycle.source_url" target="_blank" rel="noopener noreferrer" class="ms-2 small text-muted">(source)</a>
          </p>
          <p v-if="unitsDeployedInfo" class="mb-2">
            <strong>Units Deployed:</strong>
            <span class="badge bg-primary ms-2 me-1">{{ unitsDeployedInfo.category }}</span>
            <span v-if="unitsDeployedInfo.count">({{ unitsDeployedInfo.count.toLocaleString() }} units)</span>
            <a v-if="unitsDeployedInfo.source_url" :href="unitsDeployedInfo.source_url" target="_blank" rel="noopener noreferrer" class="ms-2 small text-muted">(source)</a>
          </p>
          <p v-if="integratedOemSubsystems.length > 0" class="mb-2 d-flex flex-wrap align-items-center gap-2">
            <strong>OEM Subsystems:</strong>
            <router-link
              v-for="oem in integratedOemSubsystems"
              :key="oem.id"
              :to="`/oem/${oem.id}`"
              class="badge text-decoration-none"
              :class="oem.confirmed ? 'bg-warning text-dark' : 'badge-unconfirmed'"
              :title="oem.confirmed ? `${oem.subsystem_type} by ${getOemSupplierName(oem.company_id)}` : `${oem.subsystem_type} by ${getOemSupplierName(oem.company_id)} — ${UNCONFIRMED_OEM_NOTE}`"
            >
              {{ oem.name }} ({{ oem.subsystem_type }})<template v-if="!oem.confirmed"> · Unconfirmed</template>
            </router-link>
          </p>
          <p v-if="hasUnconfirmedOem" class="small text-muted fst-italic mb-2">
            {{ UNCONFIRMED_OEM_NOTE }}
          </p>
          <p v-if="filteredProject.db_added" class="mb-2 text-muted" style="font-size:0.85em;">
            Added to MedMachina: {{ filteredProject.db_added }}
          </p>
          <div class="project-description">
            <template v-if="descriptionParagraphs.length">
              <p v-for="(para, idx) in descriptionParagraphs" :key="idx">
                <template v-for="(seg, sIdx) in para" :key="sIdx">
                  <router-link v-if="seg.type === 'router'" :to="seg.to">{{ seg.text }}</router-link>
                  <a v-else-if="seg.type === 'external'" :href="seg.href" target="_blank" rel="noopener noreferrer">{{ seg.text }}</a>
                  <template v-else>{{ seg.text }}</template>
                </template>
              </p>
            </template>
            <template v-else>
              {{ filteredProject["description"] }}
            </template>
          </div>
        </div>
      </div>

      <!-- Lineage card (outgoing stored on newer robot; incoming computed) -->
      <div v-if="outgoingLineage.length > 0 || incomingLineage.length > 0" class="card mb-4">
        <div class="card-body">
          <h2 class="card-title h5">Lineage &amp; Architectural History</h2>
          <div v-if="outgoingLineage.length > 0" class="mb-2">
            <div class="small text-muted text-uppercase fw-semibold mb-1">Builds on earlier systems</div>
            <ul class="list-unstyled mb-0">
              <li v-for="item in outgoingLineage" :key="'out-' + item.robot.id" class="lineage-item">
                <span class="badge me-2" :class="item.badgeClass">{{ item.label }}</span>
                <router-link :to="`/robot/${item.robot.id}`">{{ item.robot.name }}</router-link>
                <span class="text-muted small ms-1">({{ [item.company?.name, item.robot.introduction_year].filter(Boolean).join(', ') }})</span>
                <div class="small lineage-note">{{ item.note }}</div>
              </li>
            </ul>
          </div>
          <div v-if="incomingLineage.length > 0">
            <div class="small text-muted text-uppercase fw-semibold mb-1">Referenced by later systems</div>
            <ul class="list-unstyled mb-0">
              <li v-for="item in incomingLineage" :key="'in-' + item.robot.id" class="lineage-item">
                <span class="badge me-2" :class="item.badgeClass">{{ item.label }}</span>
                <router-link :to="`/robot/${item.robot.id}`">{{ item.robot.name }}</router-link>
                <span class="text-muted small ms-1">({{ [item.company?.name, item.robot.introduction_year].filter(Boolean).join(', ') }})</span>
                <div class="small lineage-note">{{ item.note }}</div>
              </li>
            </ul>
          </div>
        </div>
      </div>

      <!-- Images card -->
      <div v-if="validPhotoUrls.length > 0" class="card mb-4">
        <div class="card-body">
          <h2 class="card-title h5">Images</h2>
          <div class="gallery-grid">
            <div
              v-for="(photo, index) in validPhotoUrls"
              :key="index"
              class="photo-item"
            >
              <a :href="photo.site" target="_blank" rel="noopener noreferrer" class="photo-link">
                <img
                  :src="photo.url"
                  :alt="`Photo ${index + 1}`"
                  class="photo-thumbnail"
                  @error="handleImageError(photo)"
                />
                <div class="photo-source">visit site</div>
              </a>
            </div>
          </div>
        </div>
      </div>

      <!-- Videos card -->
      <div v-if="projectVideos.length > 0" class="card mb-4">
        <div class="card-body">
          <h2 class="card-title h5">Videos</h2>
          <div class="video-grid">
            <div
              v-for="(video, index) in projectVideos"
              :key="index"
              class="video-item"
            >
              <div class="iframe-container">
                <iframe
                  :src="getVideoEmbedUrl(video.url)"
                  frameborder="0"
                  allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                  allowfullscreen>
                </iframe>
              </div>
              <div v-if="video.title" class="video-title text-center mt-2">{{ video.title }}</div>
            </div>
          </div>
        </div>
      </div>

      <!-- Tags & Usages card -->
      <div v-if="projectTags.length > 0 || projectUsages.length > 0" class="card mb-4">
        <div class="card-body">
          <h2 class="card-title h5">Tags &amp; Usages</h2>
          <div v-if="projectTags.length > 0" class="mb-2 d-flex flex-wrap align-items-center gap-2">
            <router-link
              v-for="tag in projectTags"
              :key="tag"
              :to="{ path: '/', query: { tag: tag } }"
              class="badge bg-secondary tag-cloud-badge"
              :title="getTagDescription(tag)"
              style="text-decoration: none;"
            >
              {{ tag }}
            </router-link>
          </div>
          <div v-if="projectUsages.length > 0" class="d-flex flex-wrap align-items-center gap-2">
            <router-link
              v-for="usage in projectUsages"
              :key="usage"
              :to="{ path: '/', query: { usage: usage } }"
              class="badge bg-success usage-cloud-badge"
              :title="getUsageDescription(usage)"
              style="text-decoration: none;"
            >
              {{ usage }}
            </router-link>
          </div>
        </div>
      </div>

      <!-- Regulatory Status card -->
      <div v-if="projectRegulatoryInfo.length > 0" class="card mb-4">
        <div class="card-body">
          <h2 class="card-title h5">Regulatory Status</h2>
          <div class="regulatory-list">
            <a
              v-for="(reg, index) in projectRegulatoryInfo"
              :key="index"
              :href="reg.url"
              target="_blank"
              rel="noopener noreferrer"
              class="regulatory-badge"
              :title="getUrlDomain(reg.url)"
            >
              <span class="reg-body">{{ reg.body }}</span>
              <span v-if="reg.year" class="reg-year">({{ reg.year }})</span>
              <svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="ms-1">
                <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"></path>
                <polyline points="15 3 21 3 21 9"></polyline>
                <line x1="10" y1="14" x2="21" y2="3"></line>
              </svg>
            </a>
          </div>
        </div>
      </div>

      <!-- First Known Installations card -->
      <div v-if="projectInstallations.length > 0" class="card mb-4">
        <div class="card-body">
          <h2 class="card-title h5">First Known Installations</h2>
          <div class="regulatory-list">
            <a
              v-for="(inst, index) in projectInstallations"
              :key="inst.country_code + '-' + index"
              :href="inst.url"
              target="_blank"
              rel="noopener noreferrer"
              class="regulatory-badge"
              :title="`${inst.countryName} (${inst.year})${inst.type ? ' — ' + inst.type.replace('_', ' ') : ''} · ${getUrlDomain(inst.url)}`"
            >
              <span class="reg-body">{{ inst.countryName }}</span>
              <span class="reg-year">({{ inst.year }})</span>
              <span v-if="inst.type && inst.type !== 'commercial'" class="reg-year text-muted">· {{ inst.type.replace('_', ' ') }}</span>
              <svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="ms-1">
                <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"></path>
                <polyline points="15 3 21 3 21 9"></polyline>
                <line x1="10" y1="14" x2="21" y2="3"></line>
              </svg>
            </a>
          </div>
        </div>
      </div>

      <!-- Key Publications card -->
      <div v-if="projectPublications.length > 0" class="card mb-4">
        <div class="card-body">
          <h2 class="card-title h5 mb-3">Publications</h2>
          <ul class="list-group list-group-flush">
            <li v-for="(pub, index) in projectPublications" :key="index" class="list-group-item bg-transparent px-0 py-2 border-bottom">
              <a :href="pub.url" target="_blank" rel="noopener noreferrer" class="fw-semibold text-decoration-none">
                {{ pub.title }}
              </a>
              <div class="small text-muted mt-1">
                <span v-if="pub.journal"><em>{{ pub.journal }}</em></span>
                <span v-if="pub.year"> ({{ pub.year }})</span>
                <span v-if="pub.citations" class="badge bg-secondary ms-2">{{ pub.citations }} citations</span>
              </div>
            </li>
          </ul>
        </div>
      </div>

      <!-- Links card -->
      <div v-if="projectUrls.length > 0" class="card mb-4">
        <div class="card-body">
          <h2 class="card-title h5">Links</h2>
          <ul class="list-unstyled mb-0">
            <li v-for="(url, index) in projectUrls" :key="index" class="mb-2 d-flex align-items-center flex-wrap gap-2">
              <a :href="url.url" target="_blank" rel="noopener noreferrer">{{ url.caption }}</a>
              <a
                v-if="url.archive_url"
                :href="url.archive_url"
                target="_blank"
                rel="noopener noreferrer"
                class="badge bg-secondary text-decoration-none"
                title="Historical archive copy on Wayback Machine"
              >
                Archived ↗
              </a>
            </li>
          </ul>
        </div>
      </div>

      <!-- Related Systems card -->
      <div v-if="hasAnyRelatedSystems" class="card mb-4">
        <div class="card-body">
          <div class="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-3">
            <div>
              <h2 class="card-title h5 mb-0">Related Systems</h2>
              <p class="small text-muted mb-0">
                Systems sharing clinical applications, tracking or kinematics, or OEM hardware.
              </p>
            </div>
            <div class="btn-group btn-group-sm" role="group" aria-label="Related systems filter">
              <button
                type="button"
                class="btn related-mode-btn"
                :class="relatedMode === 'all' ? 'btn-primary' : 'btn-outline-secondary'"
                @click="relatedMode = 'all'"
              >
                All
              </button>
              <button
                type="button"
                class="btn related-mode-btn"
                :class="relatedMode === 'clinical' ? 'btn-primary' : 'btn-outline-secondary'"
                @click="relatedMode = 'clinical'"
              >
                Clinical peers
              </button>
              <button
                type="button"
                class="btn related-mode-btn"
                :class="relatedMode === 'architecture' ? 'btn-primary' : 'btn-outline-secondary'"
                @click="relatedMode = 'architecture'"
              >
                Architecture &amp; OEM
              </button>
            </div>
          </div>

          <div v-if="relatedSystems.length > 0" class="row g-3">
            <div
              v-for="item in relatedSystems"
              :key="item.robot.id"
              class="col-12 col-md-6 col-lg-4"
            >
              <div
                class="card h-100 related-system-card"
                role="link"
                tabindex="0"
                @click="goToRobot(item.robot.id)"
                @keydown.enter="goToRobot(item.robot.id)"
              >
                <img
                  v-if="getRobotCardPhoto(item.robot)"
                  :src="getRobotCardPhoto(item.robot)"
                  :alt="item.robot.name"
                  class="card-img-top related-card-img"
                  loading="lazy"
                  @error="handleRelatedThumbError"
                />
                <div class="card-body py-2 px-3 d-flex flex-column">
                  <div class="d-flex align-items-start justify-content-between gap-2">
                    <div class="fw-semibold related-card-title">{{ item.robot.name }}</div>
                    <span v-if="item.robot.introduction_year" class="small text-muted flex-shrink-0">
                      {{ item.robot.introduction_year }}
                    </span>
                  </div>
                  <div v-if="item.company" class="small text-muted mb-2">
                    {{ item.company.name }}
                  </div>
                  <div v-if="item.reasons.length > 0" class="mt-auto pt-1 d-flex flex-wrap gap-1">
                    <router-link
                      v-for="(reason, rIdx) in item.reasons"
                      :key="`${item.robot.id}-${rIdx}`"
                      :to="getReasonRoute(reason)"
                      class="badge text-decoration-none related-reason-badge"
                      :class="getReasonBadgeClass(reason)"
                      :title="getReasonTooltip(reason)"
                      @click.stop
                    >
                      {{ reason.label }}
                    </router-link>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <p v-else class="small text-muted mb-0">
            No strong matches in this view. Try switching to <strong>All</strong>.
          </p>
        </div>
      </div>

    </div>

    <div v-if="!project">
      <p>Project not found.</p>
    </div>
  </div>

  <!-- Edit on GitHub: fixed bottom-right -->
  <a
    v-if="project"
    :href="`https://github.com/medmachina/medmachina.github.io/edit/main/public/robots/${project.id}.json`"
    target="_blank"
    rel="noopener noreferrer"
    class="btn btn-outline-secondary edit-github-fixed"
    title="Edit this robot on GitHub"
  >
    <svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" fill="currentColor" viewBox="0 0 16 16" style="margin-right:4px;">
      <path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.012 8.012 0 0 0 16 8c0-4.42-3.58-8-8-8z"/>
    </svg>
    Edit on GitHub
  </a>
</template>

<script setup>
import { ref, onMounted, computed, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { updateSeo } from '../utils/seo';
import { getCategoryDescription, getTagDescription, getUsageDescription } from '../utils/tagDescriptions.js';
import { getUnitsCategory } from '../utils/unitsDeployed.js';
import { getCountryName } from '../utils/countryCodes.js';
import { getRelatedSystems } from '../utils/relatedSystems.js';
import { UNCONFIRMED_OEM_NOTE } from '../utils/verification.js';

const route = useRoute();
const router = useRouter();
const allRobots = ref([]);
const allOem = ref([]);
const allRelationships = ref([]);
const project = ref(null);
const companies = ref([]);
const invalidPhotoUrls = ref(new Set()); // Set to store invalid image URLs
const relatedMode = ref('all');

// Computed property for project categories
const projectCategories = computed(() => {
  if (!project.value?.categories) return [];
  if (Array.isArray(project.value.categories)) {
    return project.value.categories.filter(c => c);
  }
  return [];
});

// Computed property for project usages
const projectUsages = computed(() => {
  if (!project.value?.usages) return [];
  if (Array.isArray(project.value.usages)) {
    return project.value.usages.filter(u => u);
  }
  if (typeof project.value.usages === 'string') {
    return project.value.usages.split(',').map(u => u.trim()).filter(u => u);
  }
  return [];
});

function selectRobotById(id) {
  invalidPhotoUrls.value = new Set();
  relatedMode.value = 'all';
  project.value = allRobots.value.find(p => String(p.id) === String(id)) || null;
  if (!project.value && allOem.value.some(o => String(o.id) === String(id))) {
    router.replace(`/oem/${id}`);
    return;
  }

  // Update SEO Meta Tags & Structured Data
  if (project.value) {
    const compName = companyInfo.value?.name || '';
    const title = `${project.value.name}${compName ? ' by ' + compName : ''} - Medical Robot | Med Machina`;
    const description = `Specifications, regulatory history, videos, and manufacturer details for ${project.value.name}${compName ? ' (' + compName + ')' : ''}.`;
    const photosList = Array.isArray(project.value.photos) ? project.value.photos : [];
    const compatiblePhoto = photosList.find(p => p?.url && !/\.(webp|avif|svg)(\?|$)/i.test(p.url));
    const photo = compatiblePhoto?.url || '/og/og-home.png';
    const jsonLd = {
      '@context': 'https://schema.org',
      '@type': 'MedicalDevice',
      'name': project.value.name,
      'description': description,
      'url': `https://medmachina.github.io/robot/${project.value.id}`,
      'image': photo.startsWith('http') ? photo : `https://medmachina.github.io${photo}`
    };
    if (compName) {
      jsonLd.manufacturer = {
        '@type': 'Organization',
        'name': compName
      };
    }
    updateSeo({
      title,
      description,
      path: `/robot/${project.value.id}`,
      image: photo,
      jsonLd
    });
  }
}

watch(() => route.params.id, (newId) => {
  if (allRobots.value.length) {
    selectRobotById(newId);
    window.scrollTo(0, 0);
  }
});

onMounted(async () => {
  const [resRobots, resCompanies, resOem, resRelationships] = await Promise.all([
    fetch('/robots.json'),
    fetch('/companies.json'),
    fetch('/oem.json'),
    fetch('/relationships.json')
  ]);
  allRobots.value = await resRobots.json();
  companies.value = await resCompanies.json();
  if (resOem.ok) {
    allOem.value = await resOem.json();
  }
  if (resRelationships.ok) {
    allRelationships.value = await resRelationships.json();
  }
  selectRobotById(route.params.id);
});

const relatedSystemsAll = computed(() => {
  if (!project.value?.id || !allRobots.value.length) return [];
  return getRelatedSystems(project.value.id, {
    robots: allRobots.value,
    companies: companies.value,
    oem: allOem.value,
    relationships: allRelationships.value,
    mode: 'all',
    limit: 6,
  });
});

const hasAnyRelatedSystems = computed(() => relatedSystemsAll.value.length > 0);

const relatedSystems = computed(() => {
  if (!project.value?.id || !allRobots.value.length) return [];
  if (relatedMode.value === 'all') return relatedSystemsAll.value;
  return getRelatedSystems(project.value.id, {
    robots: allRobots.value,
    companies: companies.value,
    oem: allOem.value,
    relationships: allRelationships.value,
    mode: relatedMode.value,
    limit: 6,
  });
});

function goToRobot(id) {
  router.push(`/robot/${id}`);
}

function getRobotCardPhoto(robot) {
  if (!Array.isArray(robot?.photos)) return null;
  const valid = robot.photos.find(p => p && p.url && isUrl(p.url));
  return valid ? valid.url : null;
}

function handleRelatedThumbError(event) {
  event.target.src = '/text-logo.svg';
}

const LINEAGE_OUT_LABELS = { successor: 'Successor to', derived_from: 'Hardware / IP lineage', architectural_precedent: 'Architectural precedent' };
const LINEAGE_IN_LABELS = { successor: 'Succeeded by', derived_from: 'Hardware / IP used in', architectural_precedent: 'Precedent for' };
const LINEAGE_BADGE = { successor: 'bg-primary', derived_from: 'bg-dark', architectural_precedent: 'bg-info text-dark' };

function companyForRobot(rid) {
  return companies.value.find(c => Array.isArray(c.robots) && c.robots.includes(rid)) || null;
}

const outgoingLineage = computed(() => {
  if (!Array.isArray(project.value?.lineage)) return [];
  return project.value.lineage
    .map(e => {
      const robot = allRobots.value.find(r => r.id === e.robot_id);
      if (!robot) return null;
      return { robot, company: companyForRobot(robot.id), note: e.note, label: LINEAGE_OUT_LABELS[e.relation] || e.relation, badgeClass: LINEAGE_BADGE[e.relation] || 'bg-secondary' };
    })
    .filter(Boolean);
});

const incomingLineage = computed(() => {
  const pid = project.value?.id;
  if (!pid) return [];
  const items = [];
  for (const r of allRobots.value) {
    if (r.id === pid || !Array.isArray(r.lineage)) continue;
    const e = r.lineage.find(x => x.robot_id === pid);
    if (e) items.push({ robot: r, company: companyForRobot(r.id), note: e.note, label: LINEAGE_IN_LABELS[e.relation] || e.relation, badgeClass: LINEAGE_BADGE[e.relation] || 'bg-secondary' });
  }
  return items.sort((a, b) => (a.robot.introduction_year || 9999) - (b.robot.introduction_year || 9999) || a.robot.name.localeCompare(b.robot.name));
});

function getReasonRoute(reason) {
  if (reason.kind === 'lineage') return `/robot/${reason.id}`;
  if (reason.kind === 'oem') return `/oem/${reason.id}`;
  if (reason.kind === 'oem_supplier' || reason.kind === 'company') return `/company/${reason.id}`;
  if (reason.queryKey && reason.queryVal) {
    return { path: '/', query: { [reason.queryKey]: reason.queryVal } };
  }
  return '/';
}

function getReasonBadgeClass(reason) {
  if (reason.kind === 'oem' || reason.kind === 'oem_supplier') return 'bg-warning text-dark';
  if (reason.kind === 'usage') return 'bg-success';
  if (reason.kind === 'category') return 'category-cloud-badge';
  if (reason.kind === 'company') return 'bg-primary';
  if (reason.kind === 'lineage') return LINEAGE_BADGE[reason.relation] || 'bg-info text-dark';
  return 'bg-secondary';
}

function getReasonTooltip(reason) {
  if (reason.kind === 'tag') return getTagDescription(reason.queryVal) || `Shared feature: ${reason.label}`;
  if (reason.kind === 'usage') return getUsageDescription(reason.queryVal) || `Shared clinical usage: ${reason.label}`;
  if (reason.kind === 'category') return getCategoryDescription(reason.queryVal) || `Shared category: ${reason.label}`;
  if (reason.kind === 'oem') return `Shared OEM subsystem: ${reason.label}`;
  if (reason.kind === 'oem_supplier') return `Shared OEM supplier: ${reason.label}`;
  if (reason.kind === 'lineage') return reason.note || reason.label;
  return reason.label;
}

const integratedOemSubsystems = computed(() => {
  if (!project.value?.id || !allOem.value.length) return [];
  const rid = project.value.id;
  const confirmed = [];
  const seen = new Set();
  for (const o of allOem.value) {
    if (Array.isArray(o.used_in) && o.used_in.includes(rid)) {
      confirmed.push({ ...o, confirmed: true });
      seen.add(o.id);
    }
  }
  const unconfirmed = [];
  for (const o of allOem.value) {
    if (!seen.has(o.id) && Array.isArray(o.unconfirmed_used_in) && o.unconfirmed_used_in.includes(rid)) {
      unconfirmed.push({ ...o, confirmed: false });
    }
  }
  return [...confirmed, ...unconfirmed];
});

const hasUnconfirmedOem = computed(() =>
  integratedOemSubsystems.value.some(o => !o.confirmed)
);

function getOemSupplierName(companyId) {
  return companies.value.find(c => c.id === companyId)?.name || companyId;
}

const projectPublications = computed(() => {
  if (!project.value?.publications) return [];
  return Array.isArray(project.value.publications) ? project.value.publications : [];
});

const projectInstallations = computed(() => {
  if (!Array.isArray(project.value?.installations)) return [];
  return [...project.value.installations]
    .filter(inst => inst && inst.country_code && inst.year && inst.url)
    .map(inst => ({
      ...inst,
      countryName: getCountryName(inst.country_code)
    }))
    .sort((a, b) => Number(a.year) - Number(b.year) || a.countryName.localeCompare(b.countryName));
});

const unitsDeployedInfo = computed(() => {
  const ud = project.value?.units_deployed;
  if (!ud || ud.count == null) return null;
  return {
    ...ud,
    category: getUnitsCategory(ud.count)
  };
});

function goHome() {
  router.push('/');
}

function isUrl(value) {
  return /^(http|https):\/\/[^ "]+$/.test(value);
}

function getUrlTitle(url) {
  const urlObj = new URL(url);
  return urlObj.hostname.replace('www.', '');
}

function openUrl(url) {
  window.open(url, '_blank');
}

function openPhoto(photo) {
  window.open(photo.url, '_blank');
}

function handleImageError(photo) {
  console.warn('Image not available:', photo.url);

  // If an archive fallback exists and we haven't already tried it, fallback to archive_url
  if (photo.archive_url && photo.url !== photo.archive_url) {
    photo.url = photo.archive_url;
    return;
  }

  // Add URL to the list of invalid URLs
  invalidPhotoUrls.value.add(photo.url);
}

function formatLifecycleStatus(status) {
  if (status === 'development_halted') return 'Development Halted';
  if (status === 'discontinued') return 'Discontinued';
  if (status === 'premarket') return 'Premarket';
  if (status === 'active') return 'Active';
  return status;
}

function getLifecycleBadgeClass(status) {
  if (status === 'discontinued') return 'bg-danger';
  if (status === 'development_halted') return 'bg-warning text-dark';
  if (status === 'premarket') return 'bg-info text-dark';
  if (status === 'active') return 'bg-success';
  return 'bg-secondary';
}

// Computed property to find the company associated with the robot
const companyInfo = computed(() => {
  if (!project.value || !companies.value.length) return null;

  return companies.value.find(company =>
    company.robots && company.robots.includes(project.value.id)
  );
});

function goToCompany(companyId) {
  router.push(`/company/${companyId}`);
}

// Computed properties to extract photos and filter the project
const photoUrls = computed(() => {
  if (!project.value?.photos) return [];

  // If photos is an array of photo objects
  if (Array.isArray(project.value.photos)) {
    return project.value.photos.filter(photo => photo && photo.url);
  }

  return [];
});

// Filter valid photo URLs (those that are not broken)
const validPhotoUrls = computed(() => {
  return photoUrls.value.filter(photo => {
    // Check if the image URL is valid and not in the list of invalid URLs
    return isUrl(photo.url) && !invalidPhotoUrls.value.has(photo.url);
  });
});

const filteredProject = computed(() => {
  if (!project.value) return {};

  const filtered = { ...project.value };
  delete filtered.photo_urls; // Remove photo_urls as displayed separately
  delete filtered.tags; // Remove tags as displayed separately
  delete filtered.urls; // Remove urls as displayed separately
  delete filtered.photos;
  delete filtered.videos;
  return filtered;
});

// Computed property to extract videos
const projectVideos = computed(() => {
  if (!project.value?.videos) return [];
  if (Array.isArray(project.value.videos)) {
    return project.value.videos.filter(v => v && v.url);
  }
  return [];
});

function getVideoEmbedUrl(url) {
  try {
    const urlObj = new URL(url);
    if (urlObj.hostname.includes('youtube.com') || urlObj.hostname.includes('youtu.be')) {
      let videoId = '';
      if (urlObj.hostname.includes('youtu.be')) {
        videoId = urlObj.pathname.substring(1);
      } else {
        videoId = urlObj.searchParams.get('v');
      }
      return `https://www.youtube.com/embed/${videoId}`;
    }
    if (urlObj.hostname.includes('vimeo.com')) {
      const parts = urlObj.pathname.split('/');
      const videoId = parts[parts.length - 1];
      return `https://player.vimeo.com/video/${videoId}`;
    }
    return url;
  } catch (e) {
    return url;
  }
}

function parseParagraphSegments(para) {
  const segments = [];
  const regex = /\[([^\]]+)\]\(([^)]+)\)/g;
  let lastIndex = 0;
  let match;
  while ((match = regex.exec(para)) !== null) {
    if (match.index > lastIndex) {
      segments.push({ type: 'text', text: para.slice(lastIndex, match.index) });
    }
    const label = match[1];
    const rawUrl = match[2].trim();
    const internalPrefix = 'https://medmachina.github.io';
    if (rawUrl.startsWith('/')) {
      segments.push({ type: 'router', text: label, to: rawUrl });
    } else if (rawUrl.startsWith(internalPrefix)) {
      segments.push({ type: 'router', text: label, to: rawUrl.slice(internalPrefix.length) || '/' });
    } else {
      segments.push({ type: 'external', text: label, href: rawUrl });
    }
    lastIndex = regex.lastIndex;
  }
  if (lastIndex < para.length) {
    segments.push({ type: 'text', text: para.slice(lastIndex) });
  }
  return segments;
}

// Split description into paragraphs by double newlines and parse markdown links (no v-html).
const descriptionParagraphs = computed(() => {
  const desc = filteredProject.value?.description;
  if (!desc) return [];

  // Normalize CRLF and CR to LF
  const text = String(desc).replace(/\r\n/g, '\n').replace(/\r/g, '\n');

  // Split on two or more newlines to create paragraphs, trim each, and parse link segments
  return text
    .split(/\n{2,}/)
    .map(s => s.trim())
    .filter(s => s.length > 0)
    .map(parseParagraphSegments);
});

// Computed property for project tags
const projectTags = computed(() => {
  if (!project.value?.tags) return [];

  // If tags is an array (as in JSON data)
  if (Array.isArray(project.value.tags)) {
    return project.value.tags.filter(tag => tag);
  }

  // If tags is a comma-separated string
  if (typeof project.value.tags === 'string') {
    return project.value.tags.split(',').map(tag => tag.trim()).filter(tag => tag);
  }

  return [];
});

// Computed property for project URLs
const projectUrls = computed(() => {
  if (!project.value?.urls) return [];

  // If urls is an array (as in JSON data)
  if (Array.isArray(project.value.urls)) {
    return project.value.urls.filter(url => url);
  }

  // If urls is a comma-separated string
  if (typeof project.value.urls === 'string') {
    return project.value.urls.split(',').map(url => url.trim()).filter(url => url);
  }

  return [];
});

const projectRegulatoryInfo = computed(() => {
  if (!project.value) return [];

  // Get regulatory data for this robot
  const regulatory = project.value.regulatory || [];

  // Regulatory is an array of objects
  if (Array.isArray(regulatory)) {
    return [...regulatory]
      .filter(reg => reg && reg.body)
      .sort((a, b) => {
        const yearA = a.year || 0;
        const yearB = b.year || 0;
        return yearB - yearA; // Newest first
      });
  }

  return [];
});

function getUrlDomain(url) {
  try {
    const urlObj = new URL(url);
    return urlObj.hostname.replace('www.', '');
  } catch {
    return url;
  }
}

function getShortDomain(url) {
  const d = getUrlDomain(url);
  if (!d) return '';
  return d.length > 12 ? d.slice(0, 10) + '…' : d;
}
</script>

<style scoped>
.project-detail {
  max-width: 1200px;
  width: 100%;
  margin: 1.5rem auto;
  padding: 0 1rem;
  background: transparent;
  border-radius: 0;
  box-shadow: none;
}
.header {
  /* display: flex; */
  align-items: center;
  margin-bottom: 1.5rem;
}

.home-btn {
  background: none;
  border: none;
  cursor: pointer;
  margin-right: 1rem;
  color: var(--color-text);
}
.field {
  margin-bottom: 0.5rem;
}
.url-btn {
  background: none;
  border: none;
  color: #007bff;
  cursor: pointer;
  padding: 0;
  text-decoration: underline;
}
.url-btn:hover {
  text-decoration: none;
}
.photo-gallery {
  margin-bottom: 1.5rem;
}
.gallery-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(400px, 1fr));
  gap: 0.5rem;
}
.photo-item {
  cursor: pointer;
  overflow: hidden;
  border-radius: 8px;
  transition: transform 0.2s;
}
.photo-item:hover {
  transform: scale(1.05);
}
.photo-thumbnail {
  width: 100%;
  height: 400px;
  display: block;
  object-fit: contain;
  background-color: rgba(0, 0, 0, 0.05);
}

.video-gallery {
  margin-bottom: 2rem;
}
.video-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(400px, 1fr));
  gap: 1rem;
}
.video-item {
  display: flex;
  flex-direction: column;
}
.iframe-container {
  position: relative;
  width: 100%;
  padding-bottom: 56.25%; /* 16:9 aspect ratio */
  background-color: #000;
  border-radius: 8px;
  overflow: hidden;
}
.iframe-container iframe {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  border: 0;
}
.video-title {
  font-size: 0.9rem;
  color: var(--color-text);
  font-weight: 500;
}

.photo-link {
  display: block;
  position: relative;
  text-decoration: none;
  color: inherit;
}

.photo-source {
  position: absolute;
  bottom: 0;
  right: 0;
  background: rgba(0, 0, 0, 0.7);
  color: white;
  padding: 4px 8px;
  font-size: 0.8rem;
  border-top-left-radius: 4px;
  opacity: 0;
  transition: opacity 0.2s ease-in-out;
}

.photo-link:hover .photo-source {
  opacity: 1;
}
.tags-section, .usages-section {
  margin-bottom: 1.5rem;
}
.tag-cloud-badge, .usage-cloud-badge, .category-cloud-badge, .status-pill {
  padding: 0.2rem 0.55rem;
  border-radius: 1rem;
  font-size: 0.78rem;
  transition: transform 0.2s;
}
.category-cloud-badge {
  background-color: #4c3575;
  color: #fff;
}
.tag-cloud-badge:hover, .usage-cloud-badge:hover, .category-cloud-badge:hover {
  transform: translateY(-2px);
  color: #fff;
}
.regulatory-section {
  margin-bottom: 1.5rem;
}
.regulatory-list {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.regulatory-badge {
  display: inline-flex;
  align-items: center;
  padding: 0.4rem 0.8rem;
  background-color: #333;
  color: #fff;
  border-radius: 20px;
  text-decoration: none;
  font-size: 0.9rem;
  transition: background-color 0.2s, transform 0.1s;
  border: 1px solid transparent;
}

.regulatory-badge:hover {
  background-color: #444;
  text-decoration: none;
  color: #fff;
  transform: translateY(-1px);
  border-color: rgba(255,255,255,0.2);
}

.reg-body {
  font-weight: 600;
}

.reg-year {
  margin-left: 0.4rem;
  opacity: 0.8;
  font-size: 0.85em;
}
.urls-section {
  margin-top: 2rem;
}

.urls-section h3 {
  color: var(--color-heading);
}
.url-list {
  list-style: none;
  padding: 0;
}
.url-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0.5rem 0;
  border-bottom: 1px solid var(--color-border);
}
.url-title {
  font-weight: 500;
  color: var(--color-text);
}
.btn {
  min-width: 100px;
}
.project-title {
  font-size: 1.75rem;
  font-weight: 700;
  margin: 0;
  color: var(--color-heading);
}

.project-description {
  font-size: 1rem;
  color: var(--color-text);
  margin-bottom: 1.5rem;
}
.company-link-section {
  margin-top: 2rem;
  padding: 1.5rem;
  background: var(--color-background);
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0,0,0,0.1);
  color: var(--color-text);
}
.company-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.company-details {
  flex: 1;
  margin-right: 1rem;
}

h3 {
  color: var(--color-heading);
  font-size: 1rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

.url-title-btn:hover {
  background-color: rgba(var(--color-primary-rgb), 0.1);
  text-decoration: underline;
}

.related-mode-btn {
  min-width: auto;
  font-size: 0.8rem;
}

.related-system-card {
  cursor: pointer;
  background-color: var(--color-background-soft);
  border: 1px solid var(--color-border);
  color: var(--color-text);
  transition: transform 0.15s ease, box-shadow 0.15s ease;
}

.related-system-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.14);
}

.related-card-img {
  height: 140px;
  object-fit: cover;
  background-color: #fff;
}

.related-card-title {
  color: var(--color-heading);
}

.lineage-item {
  padding: 0.4rem 0;
  border-bottom: 1px solid var(--color-border);
}
.lineage-item:last-child {
  border-bottom: none;
}
.lineage-note {
  color: var(--color-text);
  opacity: 0.85;
  margin-top: 0.15rem;
}

.related-reason-badge {
  font-size: 0.72rem;
  font-weight: 500;
  padding: 0.25rem 0.5rem;
}
</style>
