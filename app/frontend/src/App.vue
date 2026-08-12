<script setup>
import { ref, onMounted, computed } from 'vue'
import { api } from './api.js'

const parts = ref([])
const reorder = ref([])
const tab = ref('parts')
const error = ref('')
const busy = ref(false)

async function loadParts() {
  error.value = ''
  busy.value = true
  try {
    parts.value = await api.listParts()
  } catch (e) {
    error.value = e.message
  } finally {
    busy.value = false
  }
}

async function loadReorder() {
  error.value = ''
  try {
    reorder.value = await api.reorderReport()
  } catch (e) {
    error.value = e.message
  }
}

async function move(part, kind) {
  const qtyStr = window.prompt(`${kind === 'issue' ? 'Issue' : 'Receive'} quantity for ${part.part_number}:`)
  if (!qtyStr) return
  const qty = parseInt(qtyStr, 10)
  if (!Number.isFinite(qty) || qty <= 0) {
    error.value = 'Quantity must be a positive number.'
    return
  }
  error.value = ''
  try {
    const ref = window.prompt('Reference (work order / GRN):') || undefined
    if (kind === 'issue') await api.issue(part.part_number, qty, ref)
    else await api.receive(part.part_number, qty, ref)
    await loadParts()
  } catch (e) {
    error.value = e.message
  }
}

const belowReorder = computed(
  () => (p) => p.status_code === 'A' && p.qty_on_hand <= p.reorder_point,
)

onMounted(loadParts)
</script>

<template>
  <main>
    <header>
      <h1>Plant Stores</h1>
      <p class="subtitle">Modernized from COBOL <code>STOREOPS</code> &middot; FastAPI + Azure SQL</p>
    </header>

    <nav>
      <button :class="{ active: tab === 'parts' }" @click="tab = 'parts'; loadParts()">Parts</button>
      <button :class="{ active: tab === 'reorder' }" @click="tab = 'reorder'; loadReorder()">
        Reorder Report
      </button>
    </nav>

    <p v-if="error" class="error">{{ error }}</p>

    <section v-if="tab === 'parts'">
      <table>
        <thead>
          <tr>
            <th>Part</th>
            <th>Description</th>
            <th>Loc</th>
            <th class="num">On Hand</th>
            <th class="num">Reorder Pt</th>
            <th>Status</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="p in parts" :key="p.part_number" :class="{ low: belowReorder(p) }">
            <td><strong>{{ p.part_number }}</strong></td>
            <td>{{ p.description }}</td>
            <td>{{ p.warehouse_loc }}</td>
            <td class="num">{{ p.qty_on_hand }}</td>
            <td class="num">{{ p.reorder_point }}</td>
            <td>{{ p.status_code }}</td>
            <td>
              <button @click="move(p, 'issue')">Issue</button>
              <button @click="move(p, 'receive')">Receive</button>
            </td>
          </tr>
          <tr v-if="!parts.length && !busy">
            <td colspan="7" class="empty">No parts. Seed the database to see data.</td>
          </tr>
        </tbody>
      </table>
    </section>

    <section v-else>
      <h2>Parts at or below reorder point</h2>
      <table>
        <thead>
          <tr>
            <th>Part</th>
            <th>Description</th>
            <th class="num">On Hand</th>
            <th class="num">Reorder Pt</th>
            <th class="num">Suggest</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="l in reorder" :key="l.part_number" class="low">
            <td><strong>{{ l.part_number }}</strong></td>
            <td>{{ l.description }}</td>
            <td class="num">{{ l.qty_on_hand }}</td>
            <td class="num">{{ l.reorder_point }}</td>
            <td class="num">{{ l.reorder_qty }}</td>
          </tr>
          <tr v-if="!reorder.length">
            <td colspan="5" class="empty">Nothing to reorder.</td>
          </tr>
        </tbody>
      </table>
    </section>
  </main>
</template>

<style>
:root {
  font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
  color: #1a1a2e;
}
body {
  margin: 0;
  background: #f4f6fb;
}
main {
  max-width: 960px;
  margin: 0 auto;
  padding: 2rem 1rem;
}
header h1 {
  margin: 0;
  color: #0b3d91;
}
.subtitle {
  color: #5a6478;
  margin-top: 0.25rem;
}
nav {
  display: flex;
  gap: 0.5rem;
  margin: 1.5rem 0 1rem;
}
nav button {
  border: 1px solid #c4ccda;
  background: #fff;
  padding: 0.5rem 1rem;
  border-radius: 6px;
  cursor: pointer;
}
nav button.active {
  background: #0b3d91;
  color: #fff;
  border-color: #0b3d91;
}
table {
  width: 100%;
  border-collapse: collapse;
  background: #fff;
  border-radius: 8px;
  overflow: hidden;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
}
th,
td {
  padding: 0.6rem 0.75rem;
  border-bottom: 1px solid #eef1f6;
  text-align: left;
}
th.num,
td.num {
  text-align: right;
}
tr.low td {
  background: #fff7ed;
}
td button {
  border: 1px solid #c4ccda;
  background: #fff;
  padding: 0.3rem 0.6rem;
  border-radius: 5px;
  cursor: pointer;
  margin-right: 0.25rem;
}
.error {
  background: #fdecec;
  color: #a01919;
  padding: 0.6rem 0.9rem;
  border-radius: 6px;
}
.empty {
  text-align: center;
  color: #8a92a6;
}
</style>
