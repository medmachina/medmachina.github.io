<template>
  <header class="site-header px-0 py-2 mb-3 border-bottom">
    <div class="top-nav-bar d-flex align-items-center justify-content-between gap-2">
      <nav class="d-flex align-items-center flex-wrap gap-2" aria-label="Primary navigation">
        <router-link
          to="/"
          class="btn"
          :class="isRobotsActive ? 'btn-primary' : 'btn-outline-primary'"
        >
          Robots
        </router-link>
        <router-link
          to="/companies"
          class="btn"
          :class="isCompaniesActive ? 'btn-primary' : 'btn-outline-primary'"
        >
          Companies
        </router-link>
        <router-link
          to="/updates"
          class="btn"
          :class="isUpdatesActive ? 'btn-primary' : 'btn-outline-primary'"
        >
          Updates
        </router-link>
        <router-link
          to="/map"
          class="btn"
          :class="isMapActive ? 'btn-primary' : 'btn-outline-primary'"
        >
          Map
        </router-link>
        <button
          type="button"
          class="btn"
          :class="isResourcesActive || resourcesOpen ? 'btn-primary' : 'btn-outline-primary'"
          :aria-expanded="resourcesOpen"
          aria-controls="resources-submenu"
          @click="toggleResources"
        >
          Resources <span class="ms-1 small">{{ resourcesOpen ? '▴' : '▾' }}</span>
        </button>
      </nav>

      <router-link to="/" class="site-logo-link" style="display: flex; align-items: center; text-decoration: none; flex-shrink: 0;">
        <img src="/text-logo.svg" alt="medmachina logo" class="global-logo" />
      </router-link>
    </div>

    <nav
      v-if="resourcesOpen"
      id="resources-submenu"
      class="resources-submenu d-flex align-items-center flex-wrap gap-2 pt-2 mt-2 border-top"
      aria-label="Resources submenu"
    >
      <router-link
        to="/publications"
        class="btn btn-sm"
        :class="route.path === '/publications' ? 'btn-primary' : 'btn-outline-secondary'"
      >
        Publications
      </router-link>
      <router-link
        to="/links"
        class="btn btn-sm"
        :class="route.path === '/links' ? 'btn-primary' : 'btn-outline-secondary'"
      >
        Links
      </router-link>
      <router-link
        to="/contribute"
        class="btn btn-sm"
        :class="route.path === '/contribute' ? 'btn-primary' : 'btn-outline-secondary'"
      >
        How to Contribute
      </router-link>
      <button
        type="button"
        class="btn btn-sm btn-outline-secondary"
        @click="openDisclaimer"
      >
        Disclaimer
      </button>
    </nav>
  </header>
</template>

<script setup>
import { ref, computed, watch } from 'vue';
import { useRoute } from 'vue-router';

const route = useRoute();

const RESOURCE_PATHS = ['/publications', '/links', '/contribute'];

const isRobotsActive = computed(
  () => route.path === '/' || route.path.startsWith('/robot/')
);
const isCompaniesActive = computed(
  () => route.path === '/companies' || route.path.startsWith('/company/')
);
const isUpdatesActive = computed(() => route.path === '/updates');
const isMapActive = computed(() => route.path === '/map');
const isResourcesActive = computed(() => RESOURCE_PATHS.includes(route.path));

const resourcesOpen = ref(isResourcesActive.value);

watch(
  () => route.path,
  (newPath) => {
    resourcesOpen.value = RESOURCE_PATHS.includes(newPath);
  }
);

function toggleResources() {
  resourcesOpen.value = !resourcesOpen.value;
}

function openDisclaimer() {
  window.dispatchEvent(new Event('open-disclaimer'));
}
</script>

<style scoped>
.site-header {
  display: flex;
  flex-direction: column !important;
  gap: 0 !important;
  border-color: var(--color-border) !important;
  background-color: var(--color-background) !important;
}

.resources-submenu {
  border-color: var(--color-border) !important;
}

@media (max-width: 768px) {
  .top-nav-bar {
    flex-direction: column-reverse;
    align-items: center !important;
    gap: 0.75rem !important;
  }

  .top-nav-bar nav {
    justify-content: center;
  }

  .resources-submenu {
    justify-content: center;
  }
}
</style>
