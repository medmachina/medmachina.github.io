<template>
  <div class="row g-3">
    <div v-for="company in companies" :key="company.name" class="col-12 col-md-6 col-lg-4">
      <div class="card h-100 shadow-sm card-clickable" @click="goToDetail(company)">
        <div class="card-body">
          <h5 class="card-title">
            {{ company.name }}
            <span
              v-if="company.company_type === 'oem'"
              class="badge ms-1 status-pill bg-warning text-dark"
              title="OEM subsystem supplier"
            >
              OEM
            </span>
            <span
              v-if="company.status && company.status.state !== 'active'"
              class="badge ms-1 status-pill"
              :class="getCompanyStatusBadgeClass(company.status.state)"
              :title="company.status.note || company.status.state"
            >
              {{ formatCompanyState(company.status.state) }}
            </span>
          </h5>
          <h6 class="card-subtitle mb-2">{{ company.country }}</h6>
          <div class="mb-2 d-flex flex-wrap align-items-center gap-1">
            <span v-if="company.employee_count" class="badge bg-info text-dark" title="Number of employees">
              👥 {{ company.employee_count.toLocaleString() }}
            </span>
            <StockSticker v-if="company.stock" :stock="company.stock" />
            <span
              v-if="isRecentlyAdded(company)"
              class="badge"
              style="background-color: #e8650a;"
              title="Recently added to the database"
            >★ NEW</span>
          </div>
          <div class="mb-2" v-if="company.robots && company.robots.length">
<!--            <span class="badge bg-info me-1">{{ company.robots.length }} robots</span>-->
            <span v-for="robotId in getSortedRobotIds(company.robots)" :key="robotId" class="badge bg-secondary me-1 robot-link robot-badge-ellipsis" @click.stop="goToRobot(robotId)" :title="getRobotName(robotId)">
              {{ getRobotName(robotId) }}
            </span>
          </div>
          <div class="mb-2" v-if="company.oem_subsystems && company.oem_subsystems.length">
            <span v-for="oemId in company.oem_subsystems" :key="oemId" class="badge bg-warning text-dark me-1 robot-link robot-badge-ellipsis" @click.stop="goToOem(oemId)" :title="getOemName(oemId)">
              {{ getOemName(oemId) }}
            </span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router';
import { ref, onMounted } from 'vue';
import StockSticker from './StockSticker.vue';

const props = defineProps({
  companies: {
    type: Array,
    required: true
  }
});

const router = useRouter();
const robotsData = ref([]);
const oemData = ref([]);

onMounted(async () => {
  try {
    const [response, oemRes] = await Promise.all([
      fetch('/robots.json'),
      fetch('/oem.json'),
    ]);
    if (response.ok) {
      robotsData.value = await response.json();
    } else {
      console.error('Failed to fetch robots data');
    }
    if (oemRes.ok) {
      oemData.value = await oemRes.json();
    }
  } catch (error) {
    console.error('Error fetching robots/oem data:', error);
  }
});

function getRobotName(robotId) {
  const robot = robotsData.value.find(r => r.id === robotId);
  return robot ? robot.name : robotId;
}

function getOemName(oemId) {
  const item = oemData.value.find(o => o.id === oemId);
  return item ? item.name : oemId;
}

function getSortedRobotIds(robotIds) {
  if (!robotsData.value.length) return robotIds;
  
  // Get robot objects for the IDs
  const robots = robotIds
    .map(id => robotsData.value.find(r => r.id === id))
    .filter(r => r); // Remove any undefined entries
  
  // Sort by introduction_year (oldest first), nulls at end
  robots.sort((a, b) => {
    if (a.introduction_year === null && b.introduction_year === null) return 0;
    if (a.introduction_year === null) return 1;
    if (b.introduction_year === null) return -1;
    return a.introduction_year - b.introduction_year;
  });
  
  return robots.map(r => r.id);
}

function goToDetail(company) {
  router.push(`/company/${company.name}`);
}

function goToRobot(robotId) {
  router.push(`/robot/${robotId}`);
}

function goToOem(oemId) {
  router.push(`/oem/${oemId}`);
}

function formatCompanyState(state) {
  if (state === 'acquired') return 'Acquired';
  if (state === 'merged') return 'Merged';
  if (state === 'defunct') return 'Defunct';
  if (state === 'liquidated') return 'Liquidated';
  if (state === 'restructuring') return 'Insolvent';
  return state;
}

function getCompanyStatusBadgeClass(state) {
  if (state === 'acquired' || state === 'merged') return 'bg-info text-dark';
  if (state === 'defunct' || state === 'liquidated') return 'bg-danger';
  if (state === 'restructuring') return 'bg-warning text-dark';
  return 'bg-secondary';
}

const ONE_MONTH_MS = 30 * 24 * 60 * 60 * 1000;
function isRecentlyAdded(company) {
  if (!company.db_added) return false;
  const addedDate = new Date(company.db_added);
  return (Date.now() - addedDate.getTime()) < ONE_MONTH_MS;
}
</script>

<style scoped>
.card-clickable {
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
.card-subtitle {
  color: var(--color-text-light, #aaa);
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
.robot-link {
  cursor: pointer;
  transition: background-color 0.2s;
  max-width: 200px;
  display: inline-block;
}
.robot-badge-ellipsis {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.robot-link:hover {
  background-color: var(--color-primary);
}
.status-pill {
  font-size: 0.72rem;
  padding: 0.2rem 0.5rem;
  border-radius: 1rem;
  font-weight: 500;
  vertical-align: middle;
}
</style>
