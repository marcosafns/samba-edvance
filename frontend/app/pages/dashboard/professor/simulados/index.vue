<template>
  <div class="page">

    <!-- Header -->
    <div class="page-header fade-in" :class="{ ready: mounted }">
      <div>
        <h1 class="page-title">Meus simulados</h1>
        <p class="page-sub">Simulados em que você foi atribuído</p>
      </div>
      <button class="btn-refresh" :class="loading?'loading':''" @click="recarregar">
        <Icon :name="loading?'lucide:loader-2':'lucide:refresh-cw'" class="w-3.5 h-3.5" :class="loading?'animate-spin':''" />
        Atualizar
      </button>
    </div>

    <!-- Filtros -->
    <div class="pills fade-in" :class="{ ready: mounted }" style="--d:.05s">
      <button v-for="f in filtros" :key="f.value"
        class="pill" :class="filtroAtivo===f.value?'pill-on':'pill-off'"
        @click="filtroAtivo=f.value">
        {{ f.label }}
        <span class="pill-count">{{ contarFiltro(f.value) }}</span>
      </button>
    </div>

    <!-- Skeleton -->
    <div v-if="loading" class="list fade-in" :class="{ ready: mounted }" style="--d:.08s">
      <div v-for="i in 4" :key="i" class="skel-card" :style="`--i:${i}`" />
    </div>

    <!-- Empty -->
    <div v-else-if="!listaFiltrada.length" class="empty-state fade-in" :class="{ ready: mounted }" style="--d:.08s">
      <Icon name="lucide:clipboard-list" class="w-10 h-10 text-gray-200" />
      <p>{{ filtroAtivo==='todos' ? 'Aguarde ser atribuído pelo coordenador' : 'Nenhum simulado neste filtro' }}</p>
    </div>

    <!-- Lista -->
    <div v-else class="list fade-in" :class="{ ready: mounted }" style="--d:.08s">
      <div v-for="(item, idx) in listaFiltrada" :key="item.exam.id"
        class="exam-card"
        :class="item.exam.status==='collecting' ? 'exam-card--active' : ''"
        :style="`--i:${idx}`">

        <!-- Linha principal do simulado -->
        <component :is="itemTo(item) ? 'NuxtLink' : 'div'"
          :to="itemTo(item) || undefined"
          class="exam-row"
          :class="itemTo(item) ? 'exam-row--link' : ''">

          <div class="row-icon" :class="iconBg(item)">
            <Icon :name="iconName(item)" class="w-5 h-5"
              :class="[iconColor(item), item.progessoGeral>0&&item.progessoGeral<100?'animate-pulse':'']" />
          </div>

          <div class="row-body">
            <div class="row-top">
              <span class="row-title">{{ item.exam.title }}</span>
              <span class="status-badge" :class="statusBadge(item.exam.status)">
                {{ statusLabel(item.exam.status) }}
              </span>
            </div>

            <!-- Barra de progresso GERAL (só quando uma única atribuição) -->
            <template v-if="item.exam.status==='collecting' && item.assignments.length === 1">
              <div class="prog-row">
                <div class="prog-bar">
                  <div class="prog-fill"
                    :class="item.progessoGeral===100?'bg-emerald-400':'bg-blue-400'"
                    :style="`width:${item.progessoGeral}%`" />
                </div>
                <span class="prog-text" :class="item.progessoGeral===100?'text-emerald-600':''">
                  {{ fmtAssign(item.assignments[0]) }}
                </span>
                <span v-if="item.progessoGeral<100 && item.assignments[0].quota>0" class="faltam-tag">
                  faltam {{ item.assignments[0].quota - item.assignments[0].submitted }}
                </span>
              </div>
            </template>

            <!-- Várias atribuições: mostra só o resumo geral na linha principal -->
            <template v-else-if="item.exam.status==='collecting' && item.assignments.length > 1">
              <div class="prog-row">
                <div class="prog-bar">
                  <div class="prog-fill"
                    :class="item.progessoGeral===100?'bg-emerald-400':'bg-blue-400'"
                    :style="`width:${item.progessoGeral}%`" />
                </div>
                <span class="prog-text" :class="item.progessoGeral===100?'text-emerald-600':''">
                  {{ item.progessoGeral }}% · {{ item.assignments.length }} atribuições
                </span>
              </div>
            </template>

            <p v-else class="row-meta">
              {{ item.exam.options_count }} alternativas
              <template v-if="item.totalSubmitted > 0">
                · {{ item.totalSubmitted }} questão(ões) enviada(s)
              </template>
            </p>
          </div>

          <Icon v-if="itemTo(item)" name="lucide:chevron-right" class="row-arrow" />
          <Icon v-else name="lucide:lock" class="w-3.5 h-3.5 text-gray-200 flex-shrink-0" />
        </component>

        <!-- Sub-linhas por atribuição (matéria + turma) — só em coleta com múltiplas -->
        <template v-if="item.exam.status==='collecting' && item.assignments.length > 1">
          <NuxtLink
            v-for="a in item.assignments" :key="a.id"
            :to="`/dashboard/professor/simulados/${item.exam.id}`"
            class="assign-row">
            <div class="assign-left">
              <div class="assign-dot" :style="dotColor(a.discipline_name)" />
              <div class="assign-info">
                <span class="assign-disc">{{ a.discipline_name }}</span>
                <span class="assign-class">{{ a.class_name }}</span>
              </div>
            </div>
            <div class="assign-right">
              <div class="prog-bar sm">
                <div class="prog-fill"
                  :class="calcAssignProg(a)===100?'bg-emerald-400':'bg-blue-400'"
                  :style="`width:${calcAssignProg(a)}%`" />
              </div>
              <span class="assign-count" :class="calcAssignProg(a)===100?'text-emerald-600':'text-gray-400'">
                {{ fmtAssign(a) }}
                <Icon v-if="calcAssignProg(a)===100" name="lucide:check" class="w-2.5 h-2.5 inline" />
              </span>
            </div>
          </NuxtLink>
        </template>

        <!-- Sub-linhas para simulados NÃO em coleta com atribuições -->
        <template v-else-if="item.exam.status!=='collecting' && item.assignments.length > 0">
          <div v-for="a in item.assignments" :key="a.id" class="assign-row assign-row--done">
            <div class="assign-left">
              <div class="assign-dot" :style="dotColor(a.discipline_name)" />
              <div class="assign-info">
                <span class="assign-disc">{{ a.discipline_name }}</span>
                <span class="assign-class">{{ a.class_name }}</span>
              </div>
            </div>
            <span class="assign-count text-gray-300">
              {{ fmtAssign(a) }}
            </span>
          </div>
        </template>

      </div>
    </div>

  </div>
</template>

<script setup lang="ts">
definePageMeta({ layout: 'dashboard' })
const { get } = useApi()

const items       = ref<any[]>([])
const loading     = ref(true)
const mounted     = ref(false)
const filtroAtivo = ref('todos')

const filtros = [
  { value:'todos',      label:'Todos'      },
  { value:'collecting', label:'Em coleta'  },
  { value:'concluido',  label:'Concluídos' },
  { value:'outros',     label:'Outros'     },
]

// ── Paleta de cores por disciplina ────────────────────────────────────────
const DISC_COLORS = ['#3b82f6','#8b5cf6','#10b981','#f59e0b','#ef4444','#06b6d4','#ec4899','#84cc16','#f97316','#6366f1']
const _colorCache: Record<string, string> = {}
function dotColor(name: string) {
  if (!_colorCache[name]) {
    let h = 0; for (const c of (name??'')) h = (h*31+c.charCodeAt(0))&0xffff
    _colorCache[name] = DISC_COLORS[h % DISC_COLORS.length]
  }
  return `background:${_colorCache[name]}`
}

// ── Helpers de progresso ──────────────────────────────────────────────────
function calcAssignProg(a: any): number {
  const sub = a.submitted ?? 0
  const q   = a.quota     ?? 0
  const def = typeof a.quota_defined === 'boolean' ? a.quota_defined : q > 0
  if (def && q > 0) return Math.min(100, Math.round(sub / q * 100))
  if (sub > 0) return 100
  return 0
}

function calcGeralProg(assignments: any[]): number {
  if (!assignments.length) return 0
  const totalQ = assignments.reduce((s, a) => s + (a.quota ?? 0), 0)
  const totalS = assignments.reduce((s, a) => s + (a.submitted ?? 0), 0)
  if (totalQ > 0) return Math.min(100, Math.round(totalS / totalQ * 100))
  if (totalS > 0) return 100
  return 0
}

function fmtAssign(a: any): string {
  const sub = a.submitted ?? 0
  const q   = a.quota     ?? 0
  const def = typeof a.quota_defined === 'boolean' ? a.quota_defined : q > 0
  if (def && q > 0) return `${sub}/${q}`
  return `${sub} q.`
}

// ── Lista computed ────────────────────────────────────────────────────────
const listaOrdenada = computed(() =>
  [...items.value].sort((a, b) => {
    if (a.exam.status==='collecting' && b.exam.status!=='collecting') return -1
    if (a.exam.status!=='collecting' && b.exam.status==='collecting') return 1
    return b.progessoGeral - a.progessoGeral
  })
)
const listaFiltrada = computed(() => {
  if (filtroAtivo.value==='todos')      return listaOrdenada.value
  if (filtroAtivo.value==='collecting') return listaOrdenada.value.filter(i => i.exam.status==='collecting')
  if (filtroAtivo.value==='concluido')  return listaOrdenada.value.filter(i => i.progessoGeral===100)
  return listaOrdenada.value.filter(i => i.exam.status!=='collecting')
})

function contarFiltro(v: string) {
  if (v==='todos')      return items.value.length
  if (v==='collecting') return items.value.filter(i => i.exam.status==='collecting').length
  if (v==='concluido')  return items.value.filter(i => i.progessoGeral===100).length
  return items.value.filter(i => i.exam.status!=='collecting').length
}

function itemTo(item: any) {
  if (item.exam.status==='collecting') return `/dashboard/professor/simulados/${item.exam.id}`
  if (['generated','published'].includes(item.exam.status)) return '/dashboard/professor/resultados'
  return null
}

// ── Status helpers ────────────────────────────────────────────────────────
function statusLabel(s: string) {
  return ({collecting:'Em coleta',locked:'Travado',published:'Publicado',generated:'Resultados',draft:'Rascunho'}as any)[s]??s
}
function statusBadge(s: string) {
  return ({collecting:'sb-amber',locked:'sb-blue',published:'sb-emerald',generated:'sb-purple',draft:'sb-gray'}as any)[s]??'sb-gray'
}
function iconName(item: any) {
  const s = item.exam.status; const p = item.progessoGeral
  if (['published','generated'].includes(s)) return 'lucide:check-circle-2'
  if (s!=='collecting') return 'lucide:clock'
  if (p===100) return 'lucide:check-circle-2'
  if (p>0)     return 'lucide:circle-dot'
  return 'lucide:clipboard-list'
}
function iconBg(item: any) {
  const s = item.exam.status; const p = item.progessoGeral
  if (['published','generated'].includes(s)) return 'bg-emerald-50'
  if (s!=='collecting') return 'bg-blue-50'
  if (p===100) return 'bg-emerald-50'
  if (p>0)     return 'bg-amber-50'
  return 'bg-gray-50'
}
function iconColor(item: any) {
  const s = item.exam.status; const p = item.progessoGeral
  if (['published','generated'].includes(s)) return 'text-emerald-500'
  if (s!=='collecting') return 'text-blue-400'
  if (p===100) return 'text-emerald-500'
  if (p>0)     return 'text-amber-500'
  return 'text-gray-400'
}

// ── Carregar dados ────────────────────────────────────────────────────────
async function carregarDados() {
  loading.value = true
  try {
    const exams = await get<any[]>('/exams/')
    const assignResults = await Promise.allSettled(
      exams.map(e => get<any>(`/exams/${e.id}/my-assignment`).catch(() => null))
    )
    items.value = exams.map((exam, i) => {
      const data       = assignResults[i].status==='fulfilled' ? assignResults[i].value : null
      const assignments: any[] = data ? (data.assignments ?? [data]) : []
      const progessoGeral  = calcGeralProg(assignments)
      const totalSubmitted = assignments.reduce((s, a) => s + (a.submitted ?? 0), 0)
      return { exam, assignments, progessoGeral, totalSubmitted }
    })
  } catch { items.value = [] } finally { loading.value = false }
}

async function recarregar() { await carregarDados() }

onMounted(async () => {
  await nextTick(); setTimeout(() => { mounted.value = true }, 30)
  await carregarDados()
})
onActivated(carregarDados)
</script>

<style scoped>
.page { display:flex; flex-direction:column; gap:1.25rem; padding-bottom:2rem; }
.fade-in { opacity:0; transform:translateY(10px); transition:opacity .35s ease var(--d,.0s), transform .35s ease var(--d,.0s); }
.fade-in.ready { opacity:1; transform:translateY(0); }
.page-header { display:flex; align-items:flex-start; justify-content:space-between; gap:1rem; flex-wrap:wrap; }
.page-title  { font-size:1.35rem; font-weight:800; color:#111827; margin:0 0 .2rem; }
.page-sub    { font-size:.8rem; color:#9ca3af; margin:0; }
.btn-refresh { display:inline-flex; align-items:center; gap:.4rem; padding:.5rem .875rem; font-size:.75rem; font-weight:700; color:#6b7280; background:white; border:1px solid #e5e7eb; border-radius:.75rem; cursor:pointer; transition:all .13s; }
.btn-refresh:hover:not(.loading) { color:#374151; border-color:#d1d5db; }
.btn-refresh.loading { pointer-events:none; opacity:.7; }
.pills { display:flex; gap:.375rem; flex-wrap:wrap; }
.pill  { display:inline-flex; align-items:center; gap:.35rem; padding:.4rem .75rem; border-radius:9999px; font-size:.72rem; font-weight:700; border:1.5px solid; cursor:pointer; transition:all .13s; }
.pill-off { border-color:#e5e7eb; background:white; color:#6b7280; }
.pill-off:hover { border-color:#d1d5db; }
.pill-on  { border-color:#111827; background:#111827; color:white; }
.pill-count { font-size:.62rem; opacity:.65; }

.list { display:flex; flex-direction:column; gap:.5rem; }
.skel-card { height:5rem; background:white; border:1px solid #f3f4f6; border-radius:1rem; animation:shimmer 1.5s infinite; animation-delay:calc(var(--i,0)*70ms); }
.empty-state { display:flex; flex-direction:column; align-items:center; gap:.5rem; padding:4rem 1rem; background:white; border:2px dashed #f3f4f6; border-radius:1rem; }
.empty-state p { font-size:.8rem; color:#9ca3af; margin:0; }

/* Card container (simulado + sub-linhas) */
.exam-card {
  background: white;
  border: 1px solid #f3f4f6;
  border-radius: 1rem;
  overflow: hidden;
  animation: card-in .35s ease both;
  animation-delay: calc(var(--i,0) * 40ms);
}
.exam-card--active { border-left: 3px solid #f59e0b; }
@keyframes card-in { from{opacity:0;transform:translateY(6px)} to{opacity:1;transform:translateY(0)} }

/* Linha principal do simulado */
.exam-row {
  display:flex; align-items:center; gap:.875rem; padding:.875rem 1.25rem;
  text-decoration:none; color:inherit;
}
.exam-row--link { transition:background .13s; cursor:pointer; }
.exam-row--link:hover { background:#fafafa; }

.row-icon { width:2.75rem; height:2.75rem; border-radius:.75rem; display:flex; align-items:center; justify-content:center; flex-shrink:0; }
.row-body { flex:1; min-width:0; display:flex; flex-direction:column; gap:.35rem; }
.row-top  { display:flex; align-items:center; gap:.5rem; flex-wrap:wrap; }
.row-title { font-size:.875rem; font-weight:700; color:#111827; flex:1; min-width:0; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.row-meta  { font-size:.72rem; color:#9ca3af; }
.row-arrow { width:.875rem; height:.875rem; color:#d1d5db; flex-shrink:0; transition:transform .13s, color .13s; }
.exam-row--link:hover .row-arrow { color:#9ca3af; transform:translateX(2px); }

/* Badge de status */
.status-badge { font-size:.62rem; font-weight:700; padding:.15rem .45rem; border-radius:9999px; flex-shrink:0; }
.sb-amber   { background:#fef3c7; color:#92400e; }
.sb-blue    { background:#dbeafe; color:#1e40af; }
.sb-emerald { background:#d1fae5; color:#065f46; }
.sb-purple  { background:#ede9fe; color:#5b21b6; }
.sb-gray    { background:#f3f4f6; color:#6b7280; }

/* Progresso */
.prog-row  { display:flex; align-items:center; gap:.5rem; }
.prog-bar  { flex:1; height:.25rem; background:#f3f4f6; border-radius:9999px; overflow:hidden; }
.prog-bar.sm { width:4rem; flex:none; }
.prog-fill { height:100%; border-radius:9999px; transition:width .6s ease; }
.prog-text { font-size:.68rem; font-weight:700; flex-shrink:0; }
.faltam-tag { font-size:.62rem; font-weight:700; padding:.1rem .4rem; border-radius:9999px; background:#fef3c7; color:#92400e; flex-shrink:0; }

/* Sub-linha de atribuição (matéria + turma) */
.assign-row {
  display: flex; align-items: center; gap: .75rem;
  padding: .45rem 1.25rem .45rem 2.75rem;
  border-top: 1px solid #f9fafb;
  text-decoration: none; color: inherit;
  transition: background .13s;
}
.assign-row:not(.assign-row--done):hover { background: #fafafa; }
.assign-row--done { background: #fafafa; }

.assign-left  { display:flex; align-items:center; gap:.5rem; flex:1; min-width:0; }
.assign-right { display:flex; align-items:center; gap:.5rem; flex-shrink:0; }
.assign-dot   { width:.45rem; height:.45rem; border-radius:50%; flex-shrink:0; }
.assign-info  { display:flex; flex-direction:column; gap:.05rem; min-width:0; }
.assign-disc  { font-size:.75rem; font-weight:700; color:#374151; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.assign-class { font-size:.63rem; color:#9ca3af; }
.assign-count { font-size:.68rem; font-weight:700; white-space:nowrap; flex-shrink:0; }

@keyframes shimmer { 0%,100%{opacity:1} 50%{opacity:.45} }
</style>