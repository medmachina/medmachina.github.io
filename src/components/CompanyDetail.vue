<template>
  <div v-if="company">
    <div class="mb-3 pb-2 border-bottom d-flex flex-wrap align-items-center gap-2">
      <h1 class="mb-0">{{ company.name }}</h1>
      <span v-if="company.company_type === 'oem'" class="badge bg-warning text-dark">OEM Supplier</span>
    </div>

    <div class="container pt-2 pb-4">

      <div class="card mb-4">
        <div class="card-body">
          <p v-if="company.status" class="mb-2">
            <strong>Status:</strong>
            <span class="badge ms-2 status-pill" :class="getCompanyStatusBadgeClass(company.status.state)">
              {{ formatCompanyState(company.status.state) }}
            </span>
            <span v-if="company.status.year" class="ms-1 text-muted">({{ company.status.year }})</span>
            <span v-if="company.status.successor" class="ms-1 fw-semibold">
              <span v-if="company.status.state === 'acquired'">by</span>
              <span v-else-if="company.status.state === 'merged'">with / into</span>
              <span v-else>→</span>
              {{ company.status.successor }}
            </span>
            <span v-if="company.status.note" class="ms-2 small">{{ company.status.note }}</span>
            <a v-if="company.status.source_url" :href="company.status.source_url" target="_blank" rel="noopener noreferrer" class="ms-2 small text-muted">(source)</a>
          </p>
          <p class="d-flex flex-wrap align-items-center gap-2">
            <span><strong>Country:</strong> {{ company.country }}</span>
            <router-link
              v-if="company.location"
              :to="{ path: '/map', query: { company: companyId } }"
              class="badge rounded-pill map-pill-btn text-decoration-none"
              :title="`View ${company.name} on the map`"
            >
              <svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" fill="currentColor" viewBox="0 0 16 16" class="me-1" aria-hidden="true">
                <path d="M8 16s6-5.686 6-10A6 6 0 0 0 2 6c0 4.314 6 10 6 10m0-7a3 3 0 1 1 0-6 3 3 0 0 1 0 6"/>
              </svg>Map
            </router-link>
          </p>
          <p v-if="company.founded_year"><strong>Founded:</strong> {{ company.founded_year }}</p>
          <p v-if="company.employee_count"><strong>Employees:</strong> {{ company.employee_count.toLocaleString() }}</p>
          <p v-if="company.stock" class="d-flex align-items-center gap-2">
            <strong>Stock:</strong>
            <StockSticker :stock="company.stock" />
          </p>
          <p v-if="company.db_added" class="mb-2 text-muted" style="font-size:0.85em;">
            Added to MedMachina: {{ company.db_added }}
          </p>
          <div v-if="company.description" class="mb-3">
            <p v-for="(para, pIdx) in descriptionParagraphs" :key="pIdx" class="mb-2">
              <template v-for="(seg, sIdx) in para" :key="sIdx">
                <span v-if="seg.type === 'text'">{{ seg.text }}</span>
                <router-link v-else-if="seg.type === 'router'" :to="seg.to">{{ seg.text }}</router-link>
                <a v-else-if="seg.type === 'external'" :href="seg.href" target="_blank" rel="noopener noreferrer">{{ seg.text }}</a>
              </template>
            </p>
          </div>

          <p v-if="company.urls && company.urls.length || company.linkedin_url || company.opencorporates_url">
            <strong>Links:</strong>
          </p>
          <ul v-if="company.urls && company.urls.length || company.linkedin_url || company.opencorporates_url" class="list-unstyled">
            <li v-for="url in company.urls" :key="url.url" class="mb-2 d-flex align-items-center flex-wrap gap-2">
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
            <li v-if="company.linkedin_url || company.opencorporates_url" class="mb-2 d-flex flex-wrap align-items-center gap-2">
              <a v-if="company.linkedin_url" :href="company.linkedin_url" target="_blank" rel="noopener noreferrer" class="linkedin-link">
                <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" class="linkedin-icon">
                  <path d="M19 0h-14c-2.761 0-5 2.239-5 5v14c0 2.761 2.239 5 5 5h14c2.762 0 5-2.239 5-5v-14c0-2.761-2.238-5-5-5zm-11 19h-3v-11h3v11zm-1.5-12.268c-.966 0-1.75-.79-1.75-1.764s.784-1.764 1.75-1.764 1.75.79 1.75 1.764-.783 1.764-1.75 1.764zm13.5 12.268h-3v-5.604c0-3.368-4-3.113-4 0v5.604h-3v-11h3v1.765c1.396-2.586 7-2.777 7 2.476v6.759z"/>
                </svg>
                <span>LinkedIn</span>
              </a>
              <a v-if="company.opencorporates_url" :href="company.opencorporates_url" target="_blank" rel="noopener noreferrer" class="opencorporates-link">
                <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="currentColor" viewBox="0 0 16 16" class="opencorporates-icon">
                  <path d="M8 16A8 8 0 1 0 8 0a8 8 0 0 0 0 16zM7 6.5C7 7.328 6.552 8 6 8s-1-.672-1-1.5S5.448 5 6 5s1 .672 1 1.5zM4.285 9.567a.5.5 0 0 1 .683.183A3.498 3.498 0 0 0 8 11.5a3.498 3.498 0 0 0 3.032-1.75.5.5 0 1 1 .866.5A4.498 4.498 0 0 1 8 12.5a4.498 4.498 0 0 1-3.898-2.25.5.5 0 0 1 .183-.683zM10 8c-.552 0-1-.672-1-1.5S9.448 5 10 5s1 .672 1 1.5S10.552 8 10 8z"/>
                </svg>
                <span>OpenCorporates</span>
              </a>
            </li>
            <!-- Patent search links -->
            <li v-if="company.patents" class="mb-2">
              <a :href="company.patents.google_patents_url" target="_blank" rel="noopener noreferrer" class="patent-link">
                <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="currentColor" viewBox="0 0 16 16" class="patent-icon">
                  <path d="M14 4.5V14a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V2a2 2 0 0 1 2-2h5.5zm-3 0A1.5 1.5 0 0 1 9.5 3V1L14 5.5zM8.5 7.5a.5.5 0 0 0-1 0v3.793l-1.146-1.147a.5.5 0 0 0-.707.707l2 2a.5.5 0 0 0 .707 0l2-2a.5.5 0 0 0-.707-.707L8.5 11.293z"/>
                </svg>
                <span>Google Patents</span>
              </a>
              <a :href="company.patents.lens_url" target="_blank" rel="noopener noreferrer" class="patent-link ms-3">
                <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="currentColor" viewBox="0 0 16 16" class="patent-icon">
                  <path d="M14 4.5V14a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V2a2 2 0 0 1 2-2h5.5zm-3 0A1.5 1.5 0 0 1 9.5 3V1L14 5.5zM5.5 8a.5.5 0 0 0 0 1h5a.5.5 0 0 0 0-1zm0 2a.5.5 0 0 0 0 1h5a.5.5 0 0 0 0-1zm0 2a.5.5 0 0 0 0 1h2a.5.5 0 0 0 0-1z"/>
                </svg>
                <span>Lens.org Patents</span>
              </a>
              <span v-if="company.patents.count" class="text-muted ms-2" style="font-size:0.85em;">
                (~{{ company.patents.count.toLocaleString() }} patents)
              </span>
            </li>
          </ul>

          <!-- Edit on GitHub: fixed bottom-right via global style in main.css -->
        </div>
      </div>

      <div class="card mb-4" v-if="hasEcosystemGraph">
        <div class="card-body">
          <h2 class="card-title h5 mb-3">Corporate Lineage &amp; Ecosystem</h2>
          <CompanyTimeGraph
            :companies="allCompanies"
            :robots="allRobots"
            :relationships="allRelationships"
            :focus-company-id="companyId"
          />
        </div>
      </div>

      <div class="card mb-4" v-if="companyOemSubsystems.length > 0">
        <div class="card-body">
          <h2 class="card-title h5">OEM Subsystems</h2>
          <div class="row g-3">
            <div v-for="oem in companyOemSubsystems" :key="oem.id" class="col-12 col-md-6 col-lg-4">
              <div class="card h-100 shadow-sm card-clickable" @click="goToOemDetail(oem)">
                <template v-if="getFirstPhotoUrl(oem)">
                  <img :src="getFirstPhotoUrl(oem)" alt="photo" class="card-img-top rounded-top"
                       style="object-fit:contain; max-height:180px; background:#fff; border-top-left-radius:1rem; border-top-right-radius:1rem;"
                       @error="handleImageError" />
                </template>
                <div class="card-body">
                  <h5 class="card-title">{{ oem.name }}</h5>
                  <div class="mb-2">
                    <span class="badge bg-warning text-dark me-1">{{ oem.subsystem_type }}</span>
                    <span v-for="tag in (oem.tags || []).slice(0, 3)" :key="tag" class="badge bg-secondary me-1">{{ tag }}</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div class="card mb-4" v-if="companyRobots.length > 0">
        <div class="card-body">
          <h2 class="card-title h5">Systems</h2>
          <div class="row g-3">
            <div v-for="robot in companyRobots" :key="robot.id" class="col-12 col-md-6 col-lg-4">
              <div class="card h-100 shadow-sm card-clickable" @click="goToRobotDetail(robot)">
                <template v-if="getFirstPhotoUrl(robot)">
                  <img :src="getFirstPhotoUrl(robot)" alt="photo" class="card-img-top rounded-top"
                       style="object-fit:cover; max-height:180px; border-top-left-radius:1rem; border-top-right-radius:1rem;"
                       @error="handleImageError" />
                </template>
                <div class="card-body">
                  <h5 class="card-title">{{ robot.name }}</h5>
                  <div class="mb-2">
                    <span v-for="(tag, idx) in robot.tags.slice(0,5)" :key="tag" class="badge bg-secondary me-1">{{ tag }}</span>
                    <span v-if="robot.tags.length > 5">...</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
  <div v-else class="container py-4">
    <div class="alert alert-warning">
      Company not found
    </div>
  </div>

  <!-- Edit on GitHub: fixed bottom-right -->
  <a
    v-if="company && companyId"
    :href="`https://github.com/medmachina/medmachina.github.io/edit/main/public/companies/${companyId}.json`"
    target="_blank"
    rel="noopener noreferrer"
    class="btn btn-outline-secondary edit-github-fixed"
    title="Edit this company on GitHub"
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
import CompanyTimeGraph from './CompanyTimeGraph.vue';
import StockSticker from './StockSticker.vue';

const route = useRoute();
const router = useRouter();

const company = ref(null);
const allCompanies = ref([]);
const allRobots = ref([]);
const allOem = ref([]);
const allRelationships = ref([]);

function normalizeSlug(str) {
  if (!str) return '';
  return str.normalize('NFKD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9]+/g, '_')
    .replace(/^_+|_+$/g, '');
}

function resolveCompany(param) {
  if (!param || !allCompanies.value.length) return null;
  const decoded = decodeURIComponent(param);
  const normalizedParam = normalizeSlug(decoded);

  return allCompanies.value.find(c => {
    if (c.id && c.id === decoded) return true;
    if (c.name && c.name === decoded) return true;
    if (c.id && normalizeSlug(c.id) === normalizedParam) return true;
    if (c.name && normalizeSlug(c.name) === normalizedParam) return true;
    return false;
  }) || null;
}

function updateCompanySeo() {
  if (!company.value) return;
  const title = `${company.value.name} - Medical Robotics Company | Med Machina`;
  const description = company.value.description 
    ? `${company.value.description}. Explore surgical robots and regulatory portfolio for ${company.value.name}.`
    : `Explore surgical robotics portfolio and company information for ${company.value.name}.`;
  
  const sameAs = [];
  if (company.value.linkedin_url) sameAs.push(company.value.linkedin_url);
  if (company.value.opencorporates_url) sameAs.push(company.value.opencorporates_url);
  if (company.value.urls && company.value.urls[0]) sameAs.push(company.value.urls[0].url);

  const jsonLd = {
    '@context': 'https://schema.org',
    '@type': 'Organization',
    'name': company.value.name,
    'description': description,
    'url': `https://medmachina.github.io/company/${company.value.id || encodeURIComponent(company.value.name)}`,
    'address': company.value.country ? { '@type': 'PostalAddress', 'addressCountry': company.value.country } : undefined,
    'sameAs': sameAs.length ? sameAs : undefined
  };

  updateSeo({
    title,
    description,
    path: `/company/${encodeURIComponent(company.value.name)}`,
    jsonLd
  });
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
  const desc = company.value?.description;
  if (!desc) return [];
  const text = String(desc).replace(/\r\n/g, '\n').replace(/\r/g, '\n');
  return text
    .split(/\n{2,}/)
    .map(s => s.trim())
    .filter(s => s.length > 0)
    .map(parseParagraphSegments);
});

onMounted(async () => {
  try {
    const [companyResponse, robotsResponse, oemResponse, relationshipsResponse] = await Promise.all([
      fetch('/companies.json'),
      fetch('/robots.json'),
      fetch('/oem.json'),
      fetch('/relationships.json')
    ]);
    allCompanies.value = await companyResponse.json();
    company.value = resolveCompany(route.params.name);
    allRobots.value = await robotsResponse.json();
    if (oemResponse.ok) {
      allOem.value = await oemResponse.json();
    }
    if (relationshipsResponse.ok) {
      allRelationships.value = await relationshipsResponse.json();
    }

    updateCompanySeo();
  } catch (error) {
    console.error('Error loading data:', error);
  }
});

watch(() => route.params.name, (newName) => {
  company.value = resolveCompany(newName);
  updateCompanySeo();
  window.scrollTo(0, 0);
});

const companyId = computed(() => {
  if (!company.value) return '';
  if (company.value.id) return company.value.id;
  return company.value.name.normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim().replace(/[^a-z0-9]+/g, '_').replace(/^_+|_+$/g, '');
});

const hasEcosystemGraph = computed(() => {
  if (!company.value || !allCompanies.value.length) return false;
  const cid = companyId.value;
  if (company.value.status && company.value.status.state && company.value.status.state !== 'active') return true;
  return allRelationships.value.some(rel => rel.source === cid || rel.target === cid);
});

const companyRobots = computed(() => {
  if (!company.value || !company.value.robots || !allRobots.value.length) {
    return [];
  }

  const filtered = allRobots.value.filter(robot => company.value.robots.includes(robot.id));
  
  // Sort by introduction_year (oldest first), with nulls at the end
  return filtered.sort((a, b) => {
    if (a.introduction_year === null && b.introduction_year === null) return 0;
    if (a.introduction_year === null) return 1;
    if (b.introduction_year === null) return -1;
    return a.introduction_year - b.introduction_year;
  });
});

const companyOemSubsystems = computed(() => {
  if (!company.value || !allOem.value.length) return [];
  const cid = companyId.value;
  const listed = company.value.oem_subsystems || [];
  return allOem.value
    .filter(o => o.company_id === cid || listed.includes(o.id))
    .sort((a, b) => (a.introduction_year ?? 9999) - (b.introduction_year ?? 9999) || a.name.localeCompare(b.name));
});

function goToRobotDetail(robot) {
  router.push(`/robot/${robot.id}`);
}

function goToOemDetail(oem) {
  router.push(`/oem/${oem.id}`);
}

function getFirstPhotoUrl(item) {
  return item.photos && item.photos.length > 0 ? item.photos[0].url : null;
}

function handleImageError(event) {
  event.target.src = '/text-logo.svg'; // Fallback image on error
}

function formatCompanyState(state) {
  if (state === 'acquired') return 'Acquired';
  if (state === 'merged') return 'Merged';
  if (state === 'defunct') return 'Defunct';
  if (state === 'liquidated') return 'Liquidated';
  if (state === 'restructuring') return 'Insolvency / Restructuring';
  if (state === 'active') return 'Active';
  return state;
}

function getCompanyStatusBadgeClass(state) {
  if (state === 'acquired' || state === 'merged') return 'bg-info text-dark';
  if (state === 'defunct' || state === 'liquidated') return 'bg-danger';
  if (state === 'restructuring') return 'bg-warning text-dark';
  if (state === 'active') return 'bg-success';
  return 'bg-secondary';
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

.card-text {
  color: var(--color-text);
}

.text-ellipsis {
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
  text-overflow: ellipsis;
}

.title {
  color: var(--color-heading);
}

.card-clickable {
  cursor: pointer;
  transition: box-shadow 0.2s;
}

.card-clickable:hover {
  box-shadow: 0 4px 16px rgba(255,255,255,0.1);
}

.linkedin-container {
  margin: 1rem 0;
}

.linkedin-link {
  display: inline-flex;
  align-items: center;
  padding: 0.5rem 1rem;
  border-radius: 4px;
  background-color: #0077B5;
  color: white;
  text-decoration: none;
  font-weight: 500;
  transition: background-color 0.2s;
}

.linkedin-link:hover {
  background-color: #005582;
  color: white;
}

.linkedin-icon {
  width: 18px;
  height: 18px;
  fill: currentColor;
  margin-right: 8px;
}

.opencorporates-container {
  margin: 1rem 0;
}

.opencorporates-link {
  display: inline-flex;
  align-items: center;
  padding: 0.5rem 1rem;
  border-radius: 4px;
  background-color: #2c5f2d;
  color: white;
  text-decoration: none;
  font-weight: 500;
  transition: background-color 0.2s;
}

.opencorporates-link:hover {
  background-color: #1e4620;
  color: white;
}

.opencorporates-icon {
  width: 18px;
  height: 18px;
  fill: currentColor;
  margin-right: 8px;
}

.patent-link {
  display: inline-flex;
  align-items: center;
  padding: 0.5rem 1rem;
  border-radius: 4px;
  background-color: var(--color-background-soft);
  border: 1px solid var(--color-border);
  color: var(--color-text);
  text-decoration: none;
  font-weight: 500;
}

.patent-link:hover {
  background-color: var(--color-background-mute);
  color: var(--color-heading);
}

.patent-icon {
  width: 18px;
  height: 18px;
  fill: currentColor;
  margin-right: 8px;
}

.status-pill {
  font-size: 0.78rem;
  padding: 0.2rem 0.55rem;
  border-radius: 1rem;
  font-weight: 500;
  vertical-align: middle;
}

.map-pill-btn {
  display: inline-flex;
  align-items: center;
  font-size: 0.78rem;
  font-weight: 500;
  padding: 0.25rem 0.65rem;
  background-color: #0d6efd;
  color: #fff;
  transition: background-color 0.15s ease, transform 0.15s ease;
}

.map-pill-btn:hover {
  background-color: #0b5ed7;
  color: #fff;
  transform: translateY(-1px);
}
</style>
