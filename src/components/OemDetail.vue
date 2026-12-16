<template>
  <div v-if="item">
    <div class="mb-3 pb-2 border-bottom d-flex flex-wrap align-items-center gap-2">
      <h1 class="mb-0">{{ item.name }}</h1>
      <span class="badge bg-warning text-dark">OEM Subsystem</span>
      <span class="badge bg-secondary">{{ item.subsystem_type }}</span>
    </div>

    <div class="container pt-2 pb-4">
      <!-- Overview card -->
      <div class="card mb-4">
        <div class="card-body">
          <div class="d-flex flex-wrap align-items-center gap-2 mb-2">
            <span v-if="supplier">
              <strong>Supplier:</strong>
              <router-link :to="`/company/${supplier.id}`" class="ms-1">{{ supplier.name }}</router-link>
              <span v-if="supplier.country" class="text-muted"> ({{ supplier.country }})</span>
            </span>
            <span v-if="item.introduction_year" class="ms-md-3">
              <strong>Introduced:</strong> {{ item.introduction_year }}
            </span>
          </div>

          <p v-if="item.also_known_as && item.also_known_as.length" class="small text-muted mb-2">
            <strong>Models / aliases:</strong> {{ item.also_known_as.join(', ') }}
          </p>

          <p v-if="item.db_added" class="mb-2 text-muted" style="font-size: 0.85em;">
            Added to MedMachina: {{ item.db_added }}
          </p>

          <div v-if="descriptionParagraphs.length" class="mb-3">
            <p v-for="(para, pIdx) in descriptionParagraphs" :key="pIdx" class="mb-2">
              <template v-for="(seg, sIdx) in para" :key="sIdx">
                <span v-if="seg.type === 'text'">{{ seg.text }}</span>
                <router-link v-else-if="seg.type === 'router'" :to="seg.to">{{ seg.text }}</router-link>
                <a v-else-if="seg.type === 'external'" :href="seg.href" target="_blank" rel="noopener noreferrer">{{ seg.text }}</a>
              </template>
            </p>
          </div>

          <div v-if="item.tags && item.tags.length" class="d-flex flex-wrap gap-1">
            <span v-for="tag in item.tags" :key="tag" class="badge bg-secondary">
              {{ tag }}
            </span>
          </div>
        </div>
      </div>

      <!-- Used in clinical systems -->
      <div v-if="usedInRobots.length > 0 || unconfirmedUsedInRobots.length > 0 || supplierOemRelationships.length > 0" class="card mb-4">
        <div class="card-body">
          <h2 class="card-title h5 mb-3">Documented Clinical Integrations</h2>

          <div v-if="usedInRobots.length > 0" class="row g-3 mb-3">
            <div v-for="robot in usedInRobots" :key="robot.id" class="col-12 col-md-6 col-lg-4">
              <div class="card h-100 shadow-sm card-clickable" @click="goToRobot(robot.id)">
                <img
                  v-if="robot.photos && robot.photos.length"
                  :src="robot.photos[0].url"
                  :alt="robot.name"
                  class="card-img-top"
                  style="object-fit: cover; max-height: 150px;"
                  @error="handleImageError"
                />
                <div class="card-body py-2 px-3">
                  <div class="fw-semibold">{{ robot.name }}</div>
                  <div class="small text-muted">
                    <span v-if="getRobotCompany(robot.id)">{{ getRobotCompany(robot.id).name }}</span>
                    <span v-if="robot.introduction_year"> · {{ robot.introduction_year }}</span>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div v-if="unconfirmedUsedInRobots.length > 0" class="mb-3">
            <h3 class="h6 text-muted mb-1">Unconfirmed Integrations</h3>
            <p class="small text-muted fst-italic mb-2">{{ UNCONFIRMED_OEM_NOTE }}</p>
            <div class="row g-3">
              <div v-for="robot in unconfirmedUsedInRobots" :key="robot.id" class="col-12 col-md-6 col-lg-4">
                <div class="card h-100 shadow-sm card-clickable card-unconfirmed" @click="goToRobot(robot.id)">
                  <img
                    v-if="robot.photos && robot.photos.length"
                    :src="robot.photos[0].url"
                    :alt="robot.name"
                    class="card-img-top"
                    style="object-fit: cover; max-height: 150px;"
                    @error="handleImageError"
                  />
                  <div class="card-body py-2 px-3">
                    <div class="fw-semibold">{{ robot.name }}</div>
                    <div class="small text-muted">
                      <span v-if="getRobotCompany(robot.id)">{{ getRobotCompany(robot.id).name }}</span>
                      <span v-if="robot.introduction_year"> · {{ robot.introduction_year }}</span>
                    </div>
                    <span class="badge badge-unconfirmed mt-1">Unconfirmed</span>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div v-if="supplierOemRelationships.length > 0">
            <h3 class="h6 text-muted mb-2">OEM Supply Relationships ({{ supplier?.name }})</h3>
            <ul class="list-unstyled mb-0">
              <li v-for="rel in supplierOemRelationships" :key="rel.id" class="mb-2 small">
                <router-link v-if="companiesById.get(rel.target)" :to="`/company/${rel.target}`" class="fw-semibold">
                  {{ companiesById.get(rel.target).name }}
                </router-link>
                <span v-else class="fw-semibold">{{ rel.target_name || rel.target }}</span>
                <span v-if="rel.subtype" class="ms-1"> — {{ rel.subtype }}</span>
                <span v-if="rel.year" class="text-muted"> ({{ rel.year }})</span>
                <span v-if="isUnconfirmed(rel)" class="badge badge-unconfirmed ms-1" :title="UNCONFIRMED_REL_NOTE">Unconfirmed</span>
                <span v-if="isUnconfirmed(rel)" class="d-block text-muted fst-italic">{{ UNCONFIRMED_REL_NOTE }}</span>
                <span v-if="rel.note" class="d-block text-muted">{{ rel.note }}</span>
              </li>
            </ul>
          </div>
        </div>
      </div>

      <!-- Images -->
      <div v-if="validPhotos.length > 0" class="card mb-4">
        <div class="card-body">
          <h2 class="card-title h5">Images</h2>
          <div class="gallery-grid">
            <div v-for="(photo, idx) in validPhotos" :key="idx" class="photo-item">
              <a :href="photo.site || photo.url" target="_blank" rel="noopener noreferrer" class="photo-link">
                <img
                  :src="photo.url"
                  :alt="photo.caption || item.name"
                  class="photo-thumbnail"
                  @error="markPhotoInvalid(photo)"
                />
                <div class="photo-source">{{ photo.caption || 'visit site' }}</div>
              </a>
            </div>
          </div>
        </div>
      </div>

      <!-- Videos -->
      <div v-if="item.videos && item.videos.length > 0" class="card mb-4">
        <div class="card-body">
          <h2 class="card-title h5">Videos</h2>
          <div class="video-grid">
            <div v-for="(video, idx) in item.videos" :key="idx" class="video-item">
              <div class="iframe-container">
                <iframe
                  :src="getVideoEmbedUrl(video.url)"
                  frameborder="0"
                  allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                  allowfullscreen
                ></iframe>
              </div>
              <div v-if="video.title" class="small text-center mt-2">{{ video.title }}</div>
            </div>
          </div>
        </div>
      </div>

      <!-- Links -->
      <div v-if="item.urls && item.urls.length > 0" class="card mb-4">
        <div class="card-body">
          <h2 class="card-title h5">Links</h2>
          <ul class="list-unstyled mb-0">
            <li v-for="u in item.urls" :key="u.url" class="mb-2 d-flex align-items-center flex-wrap gap-2">
              <a :href="u.url" target="_blank" rel="noopener noreferrer">{{ u.caption }}</a>
              <a
                v-if="u.archive_url"
                :href="u.archive_url"
                target="_blank"
                rel="noopener noreferrer"
                class="badge bg-secondary text-decoration-none"
              >
                Archived ↗
              </a>
            </li>
          </ul>
        </div>
      </div>
    </div>
  </div>

  <div v-else-if="!loading" class="container py-4">
    <div class="alert alert-warning">OEM subsystem not found.</div>
  </div>

  <a
    v-if="item"
    :href="`https://github.com/medmachina/medmachina.github.io/edit/main/public/oem/${item.id}.json`"
    target="_blank"
    rel="noopener noreferrer"
    class="btn btn-outline-secondary edit-github-fixed"
    title="Edit this OEM subsystem on GitHub"
  >
    <svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" fill="currentColor" viewBox="0 0 16 16" style="margin-right:4px;">
      <path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.012 8.012 0 0 0 16 8c0-4.42-3.58-8-8-8z"/>
    </svg>
    Edit on GitHub
  </a>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { updateSeo } from '../utils/seo';
import { UNCONFIRMED_OEM_NOTE, UNCONFIRMED_REL_NOTE, isUnconfirmed } from '../utils/verification.js';

const route = useRoute();
const router = useRouter();

const allOem = ref([]);
const allCompanies = ref([]);
const allRobots = ref([]);
const allRelationships = ref([]);
const loading = ref(true);
const invalidPhotos = ref(new Set());

onMounted(async () => {
  try {
    const [oemRes, compRes, robRes, relRes] = await Promise.all([
      fetch('/oem.json'),
      fetch('/companies.json'),
      fetch('/robots.json'),
      fetch('/relationships.json'),
    ]);
    if (oemRes.ok) allOem.value = await oemRes.json();
    if (compRes.ok) allCompanies.value = await compRes.json();
    if (robRes.ok) allRobots.value = await robRes.json();
    if (relRes.ok) allRelationships.value = await relRes.json();
    applySeo();
  } catch (err) {
    console.error('Error loading OEM detail:', err);
  } finally {
    loading.value = false;
  }
});

const item = computed(() =>
  allOem.value.find(o => String(o.id) === String(route.params.id)) || null
);

const companiesById = computed(() => {
  const m = new Map();
  for (const c of allCompanies.value) m.set(c.id, c);
  return m;
});

const supplier = computed(() =>
  item.value ? companiesById.value.get(item.value.company_id) || null : null
);

const usedInRobots = computed(() => {
  if (!item.value?.used_in?.length) return [];
  const byId = new Map(allRobots.value.map(r => [r.id, r]));
  return item.value.used_in.map(id => byId.get(id)).filter(Boolean);
});

const unconfirmedUsedInRobots = computed(() => {
  if (!item.value?.unconfirmed_used_in?.length) return [];
  const confirmedIds = new Set(item.value.used_in || []);
  const byId = new Map(allRobots.value.map(r => [r.id, r]));
  return item.value.unconfirmed_used_in
    .filter(id => !confirmedIds.has(id))
    .map(id => byId.get(id))
    .filter(Boolean);
});

const supplierOemRelationships = computed(() => {
  if (!item.value) return [];
  return allRelationships.value.filter(
    rel => rel.type === 'oem' && rel.source === item.value.company_id
  );
});

function getRobotCompany(robotId) {
  return allCompanies.value.find(c => Array.isArray(c.robots) && c.robots.includes(robotId)) || null;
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

const descriptionParagraphs = computed(() => {
  const desc = item.value?.description;
  if (!desc) return [];
  return String(desc)
    .replace(/\r\n/g, '\n')
    .replace(/\r/g, '\n')
    .split(/\n{2,}/)
    .map(s => s.trim())
    .filter(Boolean)
    .map(parseParagraphSegments);
});

const validPhotos = computed(() =>
  (item.value?.photos || []).filter(p => p?.url && !invalidPhotos.value.has(p.url))
);

function markPhotoInvalid(photo) {
  if (photo.archive_url && photo.url !== photo.archive_url) {
    photo.url = photo.archive_url;
    return;
  }
  invalidPhotos.value.add(photo.url);
}

function getVideoEmbedUrl(url) {
  try {
    const u = new URL(url);
    if (u.hostname.includes('youtube.com')) {
      const v = u.searchParams.get('v');
      if (v) return `https://www.youtube.com/embed/${v}`;
    } else if (u.hostname === 'youtu.be') {
      return `https://www.youtube.com/embed/${u.pathname.slice(1)}`;
    } else if (u.hostname.includes('vimeo.com')) {
      const id = u.pathname.split('/').filter(Boolean).pop();
      if (id) return `https://player.vimeo.com/video/${id}`;
    }
  } catch {
    // ignore malformed URL
  }
  return url;
}

function applySeo() {
  if (!item.value) return;
  const supName = supplier.value?.name || '';
  const title = `${item.value.name}${supName ? ' by ' + supName : ''} - OEM Subsystem | Med Machina`;
  const description = item.value.description
    ? item.value.description.replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
    : `OEM ${item.value.subsystem_type} subsystem supplied by ${supName}.`;
  updateSeo({
    title,
    description,
    path: `/oem/${item.value.id}`,
  });
}

watch(() => route.params.id, () => {
  invalidPhotos.value = new Set();
  applySeo();
  window.scrollTo(0, 0);
});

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

.card-title {
  color: var(--color-heading);
}

.card-clickable {
  cursor: pointer;
  transition: box-shadow 0.2s;
}

.card-clickable:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.14);
}

.gallery-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 1rem;
}

.photo-link {
  display: block;
  text-decoration: none;
  color: var(--color-text);
}

.photo-thumbnail {
  width: 100%;
  height: 180px;
  object-fit: contain;
  background-color: #fff;
  border-radius: 6px;
  border: 1px solid var(--color-border);
}

.photo-source {
  font-size: 0.8rem;
  color: var(--color-text);
  opacity: 0.75;
  margin-top: 0.3rem;
  text-align: center;
}

.video-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 1rem;
}

.iframe-container {
  position: relative;
  width: 100%;
  padding-bottom: 56.25%;
  height: 0;
  overflow: hidden;
  border-radius: 6px;
}

.iframe-container iframe {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
}
</style>
