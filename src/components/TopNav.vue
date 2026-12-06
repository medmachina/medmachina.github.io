<template>
  <header class="site-header px-0 py-2 mb-3 border-bottom">
    <div class="top-nav-bar d-flex align-items-center justify-content-between gap-2">
      <nav class="d-flex align-items-center flex-wrap gap-2" aria-label="Primary navigation">
        <router-link
          to="/"
          class="btn"
          :class="isRobotsActive ? 'btn-primary' : 'btn-outline-primary'"
        >
          Systems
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
        <router-link
          to="/resources"
          class="btn"
          :class="isResourcesActive ? 'btn-primary' : 'btn-outline-primary'"
        >
          Resources
        </router-link>
      </nav>

      <div class="logo-wrap">
        <router-link
          to="/"
          class="site-logo-link"
          aria-describedby="logo-pronunciation"
        >
          <img src="/text-logo.svg" alt="Med Machina logo" class="global-logo" />
        </router-link>
        <div id="logo-pronunciation" role="tooltip" class="logo-pronunciation-popup">
          <div class="pronunciation-ipa">/mɛd ˈmɑː.kɪ.nə/</div>
          <div class="pronunciation-plain">med <strong>MAH</strong>-kih-nuh</div>
          <div class="pronunciation-note">from Latin <em>māchina</em></div>
        </div>
      </div>
    </div>

    <nav
      v-if="isResourcesActive"
      id="resources-submenu"
      class="resources-submenu d-flex align-items-center flex-wrap gap-2 pt-2 mt-2 border-top"
      aria-label="Resources submenu"
    >
      <router-link
        to="/oem"
        class="btn btn-sm"
        :class="isOemActive ? 'btn-primary' : 'btn-outline-secondary'"
      >
        OEM Subsystems
      </router-link>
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
import { computed } from 'vue';
import { useRoute } from 'vue-router';

const route = useRoute();

const RESOURCE_PATHS = ['/resources', '/oem', '/publications', '/links', '/contribute'];

const isOemActive = computed(
  () => route.path === '/oem' || route.path.startsWith('/oem/')
);
const isRobotsActive = computed(
  () => route.path === '/' || route.path.startsWith('/robot/')
);
const isCompaniesActive = computed(
  () => route.path === '/companies' || route.path.startsWith('/company/')
);
const isUpdatesActive = computed(() => route.path === '/updates');
const isMapActive = computed(() => route.path === '/map');
const isResourcesActive = computed(
  () => isOemActive.value || RESOURCE_PATHS.includes(route.path)
);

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

.logo-wrap {
  position: relative;
  display: inline-flex;
  align-items: center;
  flex-shrink: 0;
}

.site-logo-link {
  display: flex;
  align-items: center;
  text-decoration: none;
}

.logo-pronunciation-popup {
  position: absolute;
  top: calc(100% + 8px);
  right: 0;
  z-index: 300;
  min-width: 190px;
  padding: 0.5rem 0.75rem;
  border-radius: 8px;
  background-color: var(--color-background-soft);
  border: 1px solid var(--color-border);
  color: var(--color-text);
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.22);
  text-align: center;
  white-space: nowrap;
  pointer-events: none;
  opacity: 0;
  transform: translateY(-4px);
  transition: opacity 0.18s ease, transform 0.18s ease;
}

.logo-pronunciation-popup::before {
  content: '';
  position: absolute;
  top: -6px;
  right: 28px;
  width: 10px;
  height: 10px;
  background-color: var(--color-background-soft);
  border-top: 1px solid var(--color-border);
  border-left: 1px solid var(--color-border);
  transform: rotate(45deg);
}

.logo-wrap:hover .logo-pronunciation-popup,
.logo-wrap:focus-within .logo-pronunciation-popup {
  opacity: 1;
  transform: translateY(0);
}

.pronunciation-ipa {
  font-size: 0.92rem;
  font-weight: 600;
  color: var(--color-heading);
  letter-spacing: 0.01em;
}

.pronunciation-plain {
  font-size: 0.82rem;
  margin-top: 0.1rem;
}

.pronunciation-note {
  font-size: 0.72rem;
  opacity: 0.72;
  margin-top: 0.15rem;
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

  .logo-pronunciation-popup {
    right: auto;
    left: 50%;
    transform: translate(-50%, -4px);
  }

  .logo-pronunciation-popup::before {
    right: auto;
    left: 50%;
    margin-left: -5px;
  }

  .logo-wrap:hover .logo-pronunciation-popup,
  .logo-wrap:focus-within .logo-pronunciation-popup {
    transform: translate(-50%, 0);
  }
}
</style>
