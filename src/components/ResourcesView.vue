<template>
  <div class="resources-page">
    <h1 class="visually-hidden">Resources</h1>
    <main class="container-fluid px-0 pt-1 pb-4">
      <p class="text-muted mb-4">
        Supporting hardware datasets, literature, external registries, contribution guidelines, and site disclaimers.
      </p>

      <div class="row g-3">
        <div class="col-12 col-md-6 col-lg-4">
          <div class="card h-100 shadow-sm card-clickable" @click="router.push('/oem')">
            <div class="card-body d-flex flex-column">
              <div class="d-flex align-items-center justify-content-between mb-2">
                <h2 class="h5 card-title mb-0">OEM Subsystems</h2>
                <span v-if="oemCount !== null" class="badge bg-warning text-dark">
                  {{ oemCount }} subsystems
                </span>
              </div>
              <p class="card-text small text-muted mb-3">
                Robotic arms, haptic master interfaces, optical and electromagnetic trackers, 3D optics, and robot-coupled patient-positioning tables supplied by OEMs to clinical system manufacturers.
              </p>
              <div class="mt-auto small">
                <span v-if="oemSupplierCount !== null" class="text-muted">
                  {{ oemSupplierCount }} OEM suppliers indexed
                </span>
              </div>
            </div>
          </div>
        </div>

        <div class="col-12 col-md-6 col-lg-4">
          <div class="card h-100 shadow-sm card-clickable" @click="router.push('/publications')">
            <div class="card-body d-flex flex-column">
              <div class="d-flex align-items-center justify-content-between mb-2">
                <h2 class="h5 card-title mb-0">Publications</h2>
                <span v-if="pubCount !== null" class="badge bg-primary">
                  {{ pubCount }} papers
                </span>
              </div>
              <p class="card-text small text-muted mb-3">
                Curated research articles, clinical trials, and technical surveys covering surgical and medical robotics.
              </p>
            </div>
          </div>
        </div>

        <div class="col-12 col-md-6 col-lg-4">
          <div class="card h-100 shadow-sm card-clickable" @click="router.push('/links')">
            <div class="card-body d-flex flex-column">
              <div class="d-flex align-items-center justify-content-between mb-2">
                <h2 class="h5 card-title mb-0">Links</h2>
              </div>
              <p class="card-text small text-muted mb-3">
                External directories, regulatory databases (FDA, EUDAMED), open-source toolkits, and industry trackers.
              </p>
            </div>
          </div>
        </div>

        <div class="col-12 col-md-6 col-lg-4">
          <div class="card h-100 shadow-sm card-clickable" @click="router.push('/updates')">
            <div class="card-body d-flex flex-column">
              <div class="d-flex align-items-center justify-content-between mb-2">
                <h2 class="h5 card-title mb-0">Updates</h2>
                <span v-if="updatesCount !== null" class="badge bg-info text-dark">
                  {{ updatesCount }} updates
                </span>
              </div>
              <p class="card-text small text-muted mb-3">
                Chronological log of newly added surgical robotic systems, companies, OEM subsystems, dataset updates, and site changes.
              </p>
            </div>
          </div>
        </div>

        <div class="col-12 col-md-6 col-lg-4">
          <div class="card h-100 shadow-sm card-clickable" @click="router.push('/contribute')">
            <div class="card-body d-flex flex-column">
              <div class="d-flex align-items-center justify-content-between mb-2">
                <h2 class="h5 card-title mb-0">How to Contribute</h2>
              </div>
              <p class="card-text small text-muted mb-3">
                JSON schemas, editorial guidelines, and instructions for adding or updating systems, companies, OEM subsystems, and relationships via GitHub.
              </p>
            </div>
          </div>
        </div>

        <div class="col-12 col-md-6 col-lg-4">
          <div class="card h-100 shadow-sm card-clickable" @click="openDisclaimer">
            <div class="card-body d-flex flex-column">
              <div class="d-flex align-items-center justify-content-between mb-2">
                <h2 class="h5 card-title mb-0">Disclaimer</h2>
              </div>
              <p class="card-text small text-muted mb-3">
                Scope, best-effort accuracy notice, and non-clinical informational disclaimer for the Med Machina directory.
              </p>
            </div>
          </div>
        </div>
      </div>
    </main>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue';
import { useRouter } from 'vue-router';

const router = useRouter();
const oemCount = ref(null);
const oemSupplierCount = ref(null);
const pubCount = ref(null);
const updatesCount = ref(null);

onMounted(async () => {
  try {
    const [oemRes, compRes, pubRes, updRes] = await Promise.all([
      fetch('/oem.json'),
      fetch('/companies.json'),
      fetch('/publications.json'),
      fetch('/updates.json'),
    ]);
    if (oemRes.ok) {
      const oem = await oemRes.json();
      if (Array.isArray(oem)) oemCount.value = oem.length;
    }
    if (compRes.ok) {
      const comps = await compRes.json();
      if (Array.isArray(comps)) {
        oemSupplierCount.value = comps.filter(c => c.company_type === 'oem').length;
      }
    }
    if (pubRes.ok) {
      const pubs = await pubRes.json();
      if (Array.isArray(pubs)) pubCount.value = pubs.length;
    }
    if (updRes.ok) {
      const upds = await updRes.json();
      if (Array.isArray(upds)) updatesCount.value = upds.length;
    }
  } catch (err) {
    console.error('Error loading resources counts:', err);
  }
});

function openDisclaimer() {
  window.dispatchEvent(new Event('open-disclaimer'));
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
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.card-clickable:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.14);
}
</style>
