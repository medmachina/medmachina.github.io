<template>
  <div class="row g-3">
    <div v-for="item in items" :key="item.id" class="col-12 col-md-6 col-lg-4">
      <div class="card h-100 shadow-sm card-clickable" @click="goToDetail(item)">
        <template v-if="getFirstPhotoUrl(item)">
          <img
            :src="getFirstPhotoUrl(item)"
            alt="photo"
            class="card-img-top rounded-top"
            style="object-fit:cover; max-height:180px; border-top-left-radius:1rem; border-top-right-radius:1rem;"
            @error="handleImageError(item, $event)"
          />
        </template>
        <div class="card-body">
          <h5 class="card-title">
            {{ item.name }}
            <span v-if="getCompanyForItem(item)" style="font-size:0.9em; color:var(--color-text-muted);">(<router-link :to="`/company/${getCompanyForItem(item).id}`" @click.stop>{{ getCompanyForItem(item).name }}</router-link>)</span>
          </h5>
          <div class="mb-0">
            <span
              v-for="cat in (item.categories || [])"
              :key="cat"
              class="badge category-card-badge me-1"
              :title="getCategoryDescription(cat)"
              @click.stop="emit('select-category', cat)"
            >{{ cat }}</span>
            <span v-for="(tag, idx) in (item.tags || []).slice(0,5)" :key="tag" class="badge bg-secondary me-1" :title="getTagDescription(tag)">{{ tag }}</span>
            <span v-if="(item.tags || []).length > 5">...</span>
            <span v-for="(usage, idx) in (item.usages || [])" :key="usage" class="badge bg-success me-1" :title="getUsageDescription(usage)">{{ usage }}</span>
            <!-- Regulatory bodies (show body and year) -->
            <template v-for="reg in getUniqueRegulatory(item)" :key="'reg-'+reg.body">
              <span
                class="badge bg-info text-dark ms-1"
                v-if="reg.body"
              >{{ reg.body }}</span>
            </template>
            <!-- Units Deployed Badge -->
            <span
              v-if="item.units_deployed?.count != null"
              class="badge bg-primary ms-1"
              :title="getUnitsDeployedTooltip(item.units_deployed)"
            >{{ getUnitsCategory(item.units_deployed.count) }}</span>
            <!-- NEW badge for recently added robots -->
            <span
              v-if="isRecentlyAdded(item)"
              class="badge ms-1"
              style="background-color: #e8650a;"
              title="Recently added to the database"
            >★ NEW</span>
            <!-- Lifecycle Status Badge -->
            <span
              v-if="item.lifecycle?.status === 'discontinued'"
              class="badge bg-danger ms-1 status-pill"
              :title="item.lifecycle.note || 'Discontinued'"
            >Discontinued</span>
            <span
              v-else-if="item.lifecycle?.status === 'development_halted'"
              class="badge bg-warning text-dark ms-1 status-pill"
              :title="item.lifecycle.note || 'Development Halted'"
            >Dev Halted</span>
            <span
              v-else-if="item.lifecycle?.status === 'premarket'"
              class="badge bg-info text-dark ms-1 status-pill"
              :title="item.lifecycle.note || 'In premarket development / clinical trials'"
            >Premarket</span>
            <span
              v-if="getCountryFlags(item).length"
              class="flag-inline-spacer"
              :style="{ width: `${getCountryFlags(item).length * 24 + 4}px` }"
              aria-hidden="true"
            ></span>
          </div>
<!-- ...existing template code... -->
        </div>
        <div
          v-if="getCountryFlags(item).length"
          class="card-country-flags"
        >
          <img
            v-for="flag in getCountryFlags(item)"
            :key="flag.code"
            :src="flag.flagUrl"
            :alt="`${flag.name} flag`"
            :title="flag.name"
            class="country-flag-icon"
            loading="lazy"
            @error="$event.target.style.display = 'none'"
          />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router';
import { ref } from 'vue';
import { getCategoryDescription, getTagDescription, getUsageDescription } from '../utils/tagDescriptions.js';
import { getUnitsCategory, getUnitsDeployedTooltip } from '../utils/unitsDeployed.js';
import { getCountriesFromString } from '../utils/countryCodes.js';

const emit = defineEmits(['select-category']);

const props = defineProps({
  items: {
    type: Array,
    required: true
  },
  companies: {
    type: Array,
    default: () => []
  },
  regulatoryData: {
    type: Object,
    default: () => ({})
  },
  unitsDeployedData: {
    type: Object,
    default: () => ({})
  }
});

const invalidImageUrls = ref(new Set());
const router = useRouter();

function goToDetail(item) {
  router.push(`/robot/${item.id}`);
}

function getFirstPhotoUrl(item) {
  if (!item.photos || !item.photos.length) {
    return null;
  }
  if (invalidImageUrls.value.has(item.photos[0].url)) {
    return null;
  }
  return item.photos[0].url;
}

function handleImageError(item, event) {
  const url = event.target.src;
  console.warn(`Image not available for ${item.name}: ${url}`);

  // Mark this URL as invalid
  invalidImageUrls.value.add(url);

  // Try the next image URL if available
  if (item.photos && item.photos.length > 1) {
    const currentIndex = item.photos.findIndex(photo => photo.url === url);
    if (currentIndex >= 0 && currentIndex + 1 < item.photos.length) {
      // Try the next URL that is not already known to be invalid
      for (let i = currentIndex + 1; i < item.photos.length; i++) {
        if (!invalidImageUrls.value.has(item.photos[i].url)) {
          event.target.src = item.photos[i].url;
          return;
        }
      }
    }
  }

  // If no valid URL is found, hide the image
  event.target.style.display = 'none';
}

function getCompanyForItem(item) {
  if (!props.companies || !props.companies.length) return null;
  return props.companies.find(c => c.robots && c.robots.includes(item.id));
}

function getCountryFlags(item) {
  const company = getCompanyForItem(item);
  return company?.country ? getCountriesFromString(company.country) : [];
}


function getUniqueRegulatory(item) {
  const regulatory = (typeof item === 'object' ? item?.regulatory : props.regulatoryData[item]) || props.regulatoryData[item?.id] || [];
  if (!regulatory) return [];
  const seen = new Set();
  return regulatory.filter(reg => {
    if (!reg.body) return false;
    if (seen.has(reg.body)) return false;
    seen.add(reg.body);
    return true;
  });
}

const ONE_MONTH_MS = 30 * 24 * 60 * 60 * 1000;
function isRecentlyAdded(item) {
  if (!item.db_added) return false;
  const addedDate = new Date(item.db_added);
  return (Date.now() - addedDate.getTime()) < ONE_MONTH_MS;
}
</script>

<style scoped>
.card-clickable {
  position: relative;
  cursor: pointer;
  transition: box-shadow 0.2s;
  background-color: var(--color-background-soft);
  border: 1px solid var(--color-border);
  color: var(--color-text);
}
.card-clickable:hover {
  box-shadow: 0 4px 12px rgba(0,0,0,0.12);
}
.card-body {
  background-color: var(--color-background-soft);
  color: var(--color-text);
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
.category-card-badge {
  background-color: #4c3575;
  color: #ffffff;
  cursor: pointer;
}
.category-card-badge:hover {
  background-color: #3a275c;
}
.status-pill {
  font-size: 0.72rem;
  padding: 0.2rem 0.5rem;
  border-radius: 1rem;
  font-weight: 500;
  vertical-align: middle;
}
.card-country-flags {
  position: absolute;
  right: 10px;
  bottom: 8px;
  display: flex;
  align-items: center;
  gap: 4px;
  pointer-events: auto;
}
.flag-inline-spacer {
  display: inline-block;
  height: 15px;
  vertical-align: middle;
  pointer-events: none;
}
.country-flag-icon {
  width: 20px;
  height: 15px;
  border-radius: 2px;
  object-fit: cover;
  box-shadow: 0 0 0 1px rgba(128, 128, 128, 0.28);
  opacity: 0.9;
  transition: opacity 0.15s ease;
}
.card-clickable:hover .country-flag-icon {
  opacity: 1;
}
</style>
