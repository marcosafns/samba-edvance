<template>
  <div class="prof-home">

    <!-- ── Saudação ── -->
    <div class="greeting" :class="{ ready: mounted }">
      <div class="greeting-text">
        <span class="greeting-label">{{ saudacao }},</span>
        <h1 class="greeting-name">{{ firstName }}</h1>
        <p class="greeting-sub" v-if="!loading">
          <span v-if="totalPendentes > 0">
            Você tem <strong>{{ totalPendentes }} atribuição{{ totalPendentes > 1 ? 'ões' : '' }}</strong> aguardando questões.
          </span>
          <span v-else-if="collecting.length > 0">Todas as cotas estão completas. 🎉</span>
          <span v-else>Nenhum simulado ativo no momento.</span>
        </p>
        <span v-else class="skeleton-line" />
      </div>
      <NuxtLink to="/dashboard/professor/simulados" class="btn-primary">
        <Icon name="lucide:file-text" class="w-4 h-4" />
        Meus simulados
      </NuxtLink>
    </div>

    <!-- ── Cards de resumo ── -->
    <div class="stats-row" :class="{ ready: mounted }">
      <div v-for="(card, i) in statCards" :key="card.label"
        class="stat-card" :style="`--i:${i}`">
        <div class="stat-icon" :class="card.iconBg">
          <Icon :name="card.icon" class="w-5 h-5" :class="card.iconColor" />
        </div>
        <div class="stat-body">
          <span class="stat-value">
            <span v-if="loading" class="skeleton-num" />
            <span v-else>{{ card.value }}</span>
          </span>
          <span class="stat-label">{{ card.label }}</span>
        </div>
      </div>
    </div>

    <!-- ── Corpo principal ── -->
    <div class="main-grid" :class="{ ready: mounted }">

      <!-- Pendentes -->
      <section class="card">
        <header class="card-header">
          <div class="card-title">
            <span class="dot dot-amber" />
            Pendentes
          </div>
          <span class="badge" :class="totalPendentes > 0 ? 'badge-amber' : 'badge-gray'">
            {{ totalPendentes }}
          </span>
        </header>

        <div v-if="loading" class="card-loading">
          <div v-for="i in 2" :key="i" class="skeleton-row" :style="`--i:${i}`" />
        </div>
        <div v-else-if="atribuicoesPendentes.length === 0" class="card-empty">
          <Icon name="lucide:check-circle-2" class="w-8 h-8 text-emerald-300" />
          <p>Tudo em dia!</p>
        </div>
        <ul v-else class="item-list">
          <!-- Agrupa por simulado -->
          <template v-for="grupo in gruposPendentes.slice(0, 6)" :key="grupo.examId">
            <!-- Cabeçalho do simulado -->
            <li class="group-header">
              <NuxtLink :to="`/dashboard/professor/simulados/${grupo.examId}`" class="group-header-link">
                <div class="item-icon bg-amber-50">
                  <Icon name="lucide:pencil" class="w-3.5 h-3.5 text-amber-500" />
                </div>
                <span class="group-title">{{ grupo.examTitle }}</span>
                <Icon name="lucide:chevron-right" class="item-arrow" />
              </NuxtLink>
            </li>
            <!-- Uma linha por atribuição (matéria + turma) -->
            <li v-for="a in grupo.atribuicoes" :key="a.id" class="assignment-row">
              <NuxtLink :to="`/dashboard/professor/simulados/${grupo.examId}`" class="item-link assignment-link">
                <div class="assign-left">
                  <div class="assign-disc-dot" :style="dotColor(a.discipline_name)" />
                  <div class="assign-info">
                    <span class="assign-disc">{{ a.discipline_name }}</span>
                    <span class="assign-class">{{ a.class_name }}</span>
                  </div>
                </div>
                <div class="assign-right">
                  <div class="progress-bar">
                    <div class="progress-fill bg-amber-400"
                      :style="`width:${calcAssignProgresso(a)}%`" />
                  </div>
                  <span class="assign-count"
                    :class="calcAssignProgresso(a)===100?'text-emerald-600':'text-gray-400'">
                    {{ a.quota_defined
                      ? a.submitted + '/' + a.quota
                      : a.submitted + ' q.' }}
                  </span>
                </div>
              </NuxtLink>
            </li>
          </template>
        </ul>
      </section>

      <!-- Concluídos -->
      <section class="card">
        <header class="card-header">
          <div class="card-title">
            <Icon name="lucide:lock" class="w-3.5 h-3.5 text-blue-400" />
            Concluídos / Travados
          </div>
          <NuxtLink to="/dashboard/professor/simulados" class="link-more">Ver todos →</NuxtLink>
        </header>

        <div v-if="loading" class="card-loading">
          <div v-for="i in 2" :key="i" class="skeleton-row" :style="`--i:${i}`" />
        </div>
        <div v-else-if="concluidos.length === 0" class="card-empty">
          <Icon name="lucide:inbox" class="w-8 h-8 text-gray-200" />
          <p>Nenhum simulado concluído</p>
        </div>
        <ul v-else class="item-list">
          <template v-for="grupo in gruposConcluidos.slice(0, 6)" :key="grupo.examId">
            <li class="group-header">
              <div class="group-header-link no-hover">
                <div class="item-icon" :class="grupo.status === 'locked' ? 'bg-blue-50' : 'bg-emerald-50'">
                  <Icon :name="grupo.status === 'locked' ? 'lucide:lock' : 'lucide:check-circle-2'"
                    class="w-3.5 h-3.5" :class="grupo.status === 'locked' ? 'text-blue-400' : 'text-emerald-400'" />
                </div>
                <span class="group-title">{{ grupo.examTitle }}</span>
                <span class="status-chip" :class="grupo.status === 'locked' ? 'chip-blue' : 'chip-emerald'">
                  {{ statusLabel(grupo.status) }}
                </span>
              </div>
            </li>
            <li v-for="a in grupo.atribuicoes" :key="a.id" class="assignment-row">
              <div class="item-link assignment-link no-hover">
                <div class="assign-left">
                  <div class="assign-disc-dot" :style="dotColor(a.discipline_name)" />
                  <div class="assign-info">
                    <span class="assign-disc">{{ a.discipline_name }}</span>
                    <span class="assign-class">{{ a.class_name }}</span>
                  </div>
                </div>
                <span class="assign-count text-gray-300">
                  {{ a.quota_defined ? a.submitted + '/' + a.quota : a.submitted + ' q.' }}
                </span>
              </div>
            </li>
          </template>
        </ul>
      </section>
    </div>

    <!-- ── Progresso detalhado por atribuição ── -->
    <section v-if="!loading && atribuicoesAtivas.length > 0"
      class="card progress-section" :class="{ ready: mounted }">
      <header class="card-header">
        <div class="card-title">
          <Icon name="lucide:bar-chart-2" class="w-4 h-4 text-gray-400" />
          Progresso por matéria e turma
        </div>
      </header>

      <!-- Agrupado por simulado -->
      <div v-for="grupo in gruposAtivos" :key="grupo.examId" class="prog-exam-group">

        <!-- Nome do simulado -->
        <div class="prog-exam-header">
          <Icon name="lucide:file-text" class="w-3.5 h-3.5 text-blue-400 flex-shrink-0" />
          <span class="prog-exam-title">{{ grupo.examTitle }}</span>
          <NuxtLink :to="`/dashboard/professor/simulados/${grupo.examId}`" class="link-more ml-auto">
            Abrir →
          </NuxtLink>
        </div>

        <!-- Uma linha por atribuição -->
        <div v-for="a in grupo.atribuicoes" :key="a.id" class="prog-assign-row">
          <div class="prog-assign-meta">
            <div class="assign-disc-dot" :style="dotColor(a.discipline_name)" />
            <div>
              <span class="prog-assign-disc">{{ a.discipline_name }}</span>
              <span class="prog-assign-class">{{ a.class_name }}</span>
            </div>
          </div>
          <div class="prog-assign-bar-wrap">
            <div class="progress-bar thick">
              <div class="progress-fill"
                :class="calcAssignProgresso(a)===100?'bg-emerald-400':'bg-blue-400'"
                :style="`width:${calcAssignProgresso(a)}%`" />
            </div>
            <span class="prog-assign-pct"
              :class="calcAssignProgresso(a)===100?'text-emerald-600':'text-gray-500'">
              {{ calcAssignProgresso(a) === 100
                ? '✓ Completo'
                : a.quota_defined
                  ? a.submitted + '/' + a.quota + ' questões'
                  : a.submitted + ' enviada(s)' }}
            </span>
          </div>
        </div>
      </div>
    </section>

  </div>
</template>

<script setup lang="ts">
definePageMeta({ layout: 'dashboard' })

const { user } = useAuth()
const { get }  = useApi()

const exams       = ref<any[]>([])
const classes     = ref<any[]>([])
// assignMap: exam_id -> assignments[] (um item por discipline+class)
const assignMap   = ref<Record<number, any[]>>({})
const loading     = ref(true)
const mounted     = ref(false)

// ── Paleta de cores para disciplinas ─────────────────────────────────────
const DISC_COLORS = [
  '#3b82f6','#8b5cf6','#10b981','#f59e0b','#ef4444',
  '#06b6d4','#ec4899','#84cc16','#f97316','#6366f1',
]
const discColorCache: Record<string, string> = {}
function dotColor(name: string) {
  if (!discColorCache[name]) {
    let h = 0
    for (const c of (name ?? '')) h = (h * 31 + c.charCodeAt(0)) & 0xffff
    discColorCache[name] = DISC_COLORS[h % DISC_COLORS.length]
  }
  return `background: ${discColorCache[name]}`
}

// ── Mount ─────────────────────────────────────────────────────────────────
onMounted(async () => {
  await nextTick()
  setTimeout(() => { mounted.value = true }, 30)

  const [examList, classList] = await Promise.allSettled([
    get<any[]>('/exams/'),
    get<any[]>('/school/my-subjects'),
  ])
  if (examList.status  === 'fulfilled') exams.value   = examList.value
  if (classList.status === 'fulfilled') classes.value = classList.value
  loading.value = false

  // Carrega my-assignment para cada exame → extrai assignments[]
  const results = await Promise.allSettled(
    exams.value.map(e => get<any>(`/exams/${e.id}/my-assignment`).catch(() => null))
  )
  exams.value.forEach((e, i) => {
    const r = results[i]
    const data = r.status === 'fulfilled' ? r.value : null
    if (data) {
      // assignments[] tem um item por (class_id, discipline_id) com submitted/quota
      assignMap.value[e.id] = data.assignments ?? [data]
    }
  })
})

// ── Computed ──────────────────────────────────────────────────────────────
const firstName = computed(() => user.value?.name?.split(' ')[0] ?? '')
const saudacao  = computed(() => {
  const h = new Date().getHours()
  if (h < 12) return 'Bom dia'
  if (h < 18) return 'Boa tarde'
  return 'Boa noite'
})

const collecting = computed(() => exams.value.filter(e => e.status === 'collecting'))
const concluidos = computed(() =>
  exams.value.filter(e => ['locked','generated','published'].includes(e.status))
)

// Todas as atribuições de exames em coleta
const atribuicoesAtivas = computed(() =>
  collecting.value.flatMap(e =>
    (assignMap.value[e.id] ?? []).map(a => ({ ...a, _examId: e.id, _examTitle: e.title }))
  )
)

// Atribuições pendentes (submitted < quota, ou sem quota e submitted === 0)
const atribuicoesPendentes = computed(() =>
  atribuicoesAtivas.value.filter(a => calcAssignProgresso(a) < 100)
)

const totalPendentes = computed(() => atribuicoesPendentes.value.length)

// Grupos de pendentes (agrupados por simulado)
const gruposPendentes = computed(() => {
  const map: Record<number, { examId: number; examTitle: string; atribuicoes: any[] }> = {}
  for (const a of atribuicoesPendentes.value) {
    if (!map[a._examId]) map[a._examId] = { examId: a._examId, examTitle: a._examTitle, atribuicoes: [] }
    map[a._examId].atribuicoes.push(a)
  }
  return Object.values(map)
})

// Grupos de ativos (para seção de progresso)
const gruposAtivos = computed(() => {
  const map: Record<number, { examId: number; examTitle: string; atribuicoes: any[] }> = {}
  for (const a of atribuicoesAtivas.value) {
    if (!map[a._examId]) map[a._examId] = { examId: a._examId, examTitle: a._examTitle, atribuicoes: [] }
    map[a._examId].atribuicoes.push(a)
  }
  return Object.values(map)
})

// Grupos de concluídos
const gruposConcluidos = computed(() =>
  concluidos.value.map(e => ({
    examId:     e.id,
    examTitle:  e.title,
    status:     e.status,
    atribuicoes: assignMap.value[e.id] ?? [],
  }))
)

const statCards = computed(() => [
  { label: 'Simulados atribuídos', value: exams.value.length,      icon: 'lucide:file-text',    iconBg: 'bg-gray-50',   iconColor: 'text-gray-500'   },
  { label: 'Atrib. pendentes',     value: totalPendentes.value,     icon: 'lucide:alert-circle', iconBg: 'bg-amber-50',  iconColor: 'text-amber-500'  },
  { label: 'Simulados travados',   value: concluidos.value.filter(e => e.status === 'locked').length, icon: 'lucide:lock', iconBg: 'bg-blue-50', iconColor: 'text-blue-500' },
  { label: 'Minhas turmas',        value: classes.value.length,     icon: 'lucide:users',        iconBg: 'bg-violet-50', iconColor: 'text-violet-500' },
])

// ── Helpers ───────────────────────────────────────────────────────────────
function calcAssignProgresso(a: any): number {
  const submitted = a.submitted ?? 0
  const quota     = a.quota     ?? 0
  const defined   = typeof a.quota_defined === 'boolean' ? a.quota_defined : quota > 0
  if (defined && quota > 0) return Math.min(100, Math.round(submitted / quota * 100))
  if (submitted > 0)        return 100
  return 0
}

function statusLabel(s: string) {
  return ({ collecting:'Em coleta', locked:'Travado', generated:'Cadernos gerados', published:'Publicado' } as any)[s] ?? s
}
</script>

<style scoped>
.prof-home {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
  padding-bottom: 2rem;
}

/* Saudação */
.greeting {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
  opacity: 0;
  transform: translateY(12px);
  transition: opacity 0.38s ease, transform 0.38s ease;
}
.greeting.ready { opacity: 1; transform: translateY(0); }
.greeting-label {
  display: block;
  font-size: 0.68rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.1em;
  color: #f97316;
  margin-bottom: 0.15rem;
}
.greeting-name { font-size: 1.75rem; font-weight: 800; color: #111827; line-height: 1.1; margin: 0 0 0.35rem; }
.greeting-sub { font-size: 0.875rem; color: #6b7280; margin: 0; }
.greeting-sub strong { color: #111827; font-weight: 700; }

/* Stats */
.stats-row {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 0.75rem;
  opacity: 0;
  transform: translateY(10px);
  transition: opacity 0.38s ease 0.07s, transform 0.38s ease 0.07s;
}
.stats-row.ready { opacity: 1; transform: translateY(0); }
@media (min-width: 640px) { .stats-row { grid-template-columns: repeat(4, 1fr); } }

.stat-card {
  background: white;
  border: 1px solid #f3f4f6;
  border-radius: 1rem;
  padding: 1rem;
  display: flex;
  align-items: center;
  gap: 0.875rem;
  animation: card-in 0.35s ease both;
  animation-delay: calc(var(--i, 0) * 55ms + 80ms);
}
@keyframes card-in {
  from { opacity: 0; transform: translateY(8px); }
  to   { opacity: 1; transform: translateY(0);   }
}
.stat-icon { width: 2.5rem; height: 2.5rem; border-radius: 0.75rem; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.stat-value { display: block; font-size: 1.5rem; font-weight: 800; color: #111827; line-height: 1; }
.stat-label { display: block; font-size: 0.7rem; color: #9ca3af; font-weight: 500; margin-top: 0.2rem; line-height: 1.3; }

/* Main grid */
.main-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 0.75rem;
  opacity: 0;
  transform: translateY(10px);
  transition: opacity 0.38s ease 0.14s, transform 0.38s ease 0.14s;
}
.main-grid.ready { opacity: 1; transform: translateY(0); }
@media (min-width: 768px) { .main-grid { grid-template-columns: 1fr 1fr; } }

/* Card */
.card { background: white; border: 1px solid #f3f4f6; border-radius: 1rem; overflow: hidden; }
.card-header {
  display: flex; align-items: center; justify-content: space-between;
  padding: 0.875rem 1.25rem; border-bottom: 1px solid #f9fafb;
}
.card-title { display: flex; align-items: center; gap: 0.5rem; font-size: 0.8rem; font-weight: 700; color: #111827; }

/* Progress section */
.progress-section {
  opacity: 0;
  transform: translateY(10px);
  transition: opacity 0.38s ease 0.21s, transform 0.38s ease 0.21s;
}
.progress-section.ready { opacity: 1; transform: translateY(0); }

/* Dot blink */
.dot { width: 0.45rem; height: 0.45rem; border-radius: 50%; }
.dot-amber { background: #fbbf24; animation: blink 2s ease infinite; }
@keyframes blink { 0%,100%{opacity:1} 50%{opacity:0.35} }

/* Badge */
.badge { font-size: 0.65rem; font-weight: 700; padding: 0.18rem 0.45rem; border-radius: 9999px; }
.badge-amber { background: #fef3c7; color: #92400e; }
.badge-gray  { background: #f3f4f6; color: #9ca3af; }

/* Skeletons */
.card-loading { padding: 0.75rem 1rem; display: flex; flex-direction: column; gap: 0.5rem; }
.skeleton-row {
  height: 3.25rem; background: #f9fafb; border-radius: 0.75rem;
  animation: shimmer 1.5s ease-in-out infinite;
  animation-delay: calc(var(--i,0) * 120ms);
}
.skeleton-line { display: inline-block; width: 55%; height: 0.875rem; background: #f3f4f6; border-radius: 0.375rem; animation: shimmer 1.5s ease-in-out infinite; }
.skeleton-num  { display: inline-block; width: 2rem; height: 1.5rem; background: #f3f4f6; border-radius: 0.375rem; animation: shimmer 1.5s ease-in-out infinite; }
@keyframes shimmer { 0%,100%{opacity:1} 50%{opacity:0.45} }

.card-empty { display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 2.5rem 1rem; gap: 0.5rem; }
.card-empty p { font-size: 0.78rem; color: #9ca3af; margin: 0; }

/* Item list */
.item-list { list-style: none; margin: 0; padding: 0; }

/* Cabeçalho de grupo (simulado) */
.group-header { border-top: 1px solid #f3f4f6; }
.group-header:first-child { border-top: none; }
.group-header-link {
  display: flex; align-items: center; gap: 0.75rem;
  padding: 0.65rem 1.25rem 0.5rem;
  text-decoration: none;
  background: #fafafa;
  transition: background 0.13s;
}
.group-header-link:not(.no-hover):hover { background: #f3f4f6; }
.group-title { font-size: 0.78rem; font-weight: 700; color: #374151; flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

/* Linha de atribuição (matéria + turma) */
.assignment-row { border-top: 1px solid #f9fafb; }
.assignment-link {
  padding: 0.45rem 1.25rem 0.45rem 2.5rem !important;
}
.item-link {
  display: flex; align-items: center; gap: 0.75rem;
  padding: 0.65rem 1.25rem;
  text-decoration: none;
  transition: background 0.13s;
}
.item-link:not(.no-hover):hover { background: #fafafa; }

.assign-left  { display: flex; align-items: center; gap: 0.625rem; flex: 1; min-width: 0; }
.assign-right { display: flex; align-items: center; gap: 0.5rem; flex-shrink: 0; min-width: 6rem; }
.assign-disc-dot { width: 0.5rem; height: 0.5rem; border-radius: 50%; flex-shrink: 0; }
.assign-info { display: flex; flex-direction: column; gap: 0.05rem; min-width: 0; }
.assign-disc { font-size: 0.75rem; font-weight: 700; color: #374151; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.assign-class { font-size: 0.65rem; color: #9ca3af; font-weight: 500; }
.assign-count { font-size: 0.65rem; font-weight: 700; flex-shrink: 0; white-space: nowrap; }

.item-icon { width: 1.75rem; height: 1.75rem; border-radius: 0.5rem; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.item-arrow { width: 0.875rem; height: 0.875rem; color: #d1d5db; flex-shrink: 0; transition: transform 0.13s, color 0.13s; }
.item-link:hover .item-arrow { color: #9ca3af; transform: translateX(2px); }

/* Status chip */
.status-chip { font-size: 0.6rem; font-weight: 700; padding: 0.15rem 0.4rem; border-radius: 9999px; flex-shrink: 0; }
.chip-blue    { background: #dbeafe; color: #1e40af; }
.chip-emerald { background: #d1fae5; color: #065f46; }

/* Progress */
.progress-bar { flex: 1; height: 0.25rem; background: #f3f4f6; border-radius: 9999px; overflow: hidden; }
.progress-bar.thick { height: 0.4rem; }
.progress-fill { height: 100%; border-radius: 9999px; transition: width 0.7s ease; }

/* Progresso detalhado por atribuição */
.prog-exam-group { border-top: 1px solid #f3f4f6; }
.prog-exam-group:first-child { border-top: none; }

.prog-exam-header {
  display: flex; align-items: center; gap: 0.625rem;
  padding: 0.625rem 1.25rem;
  background: #f8fafc;
  border-bottom: 1px solid #f1f5f9;
}
.prog-exam-title { font-size: 0.75rem; font-weight: 800; color: #1e293b; flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

.prog-assign-row {
  display: flex; align-items: center; gap: 0.75rem;
  padding: 0.625rem 1.25rem;
  border-bottom: 1px solid #f9fafb;
}
.prog-assign-row:last-child { border-bottom: none; }

.prog-assign-meta { display: flex; align-items: center; gap: 0.625rem; width: 10rem; flex-shrink: 0; }
.prog-assign-disc  { display: block; font-size: 0.75rem; font-weight: 700; color: #374151; line-height: 1.2; }
.prog-assign-class { display: block; font-size: 0.62rem; color: #9ca3af; }

.prog-assign-bar-wrap { display: flex; align-items: center; gap: 0.625rem; flex: 1; min-width: 0; }
.prog-assign-pct { font-size: 0.68rem; font-weight: 700; flex-shrink: 0; white-space: nowrap; }

/* Buttons / links */
.btn-primary {
  display: inline-flex; align-items: center; gap: 0.5rem;
  padding: 0.6rem 1.1rem;
  background: #111827; color: white;
  font-size: 0.8rem; font-weight: 700;
  border-radius: 0.75rem; text-decoration: none;
  transition: background 0.13s, transform 0.13s;
  flex-shrink: 0; white-space: nowrap;
}
.btn-primary:hover  { background: #1f2937; transform: translateY(-1px); }
.btn-primary:active { transform: scale(0.97); }

.link-more { font-size: 0.7rem; font-weight: 600; color: #3b82f6; text-decoration: none; white-space: nowrap; }
.link-more:hover { color: #2563eb; }
.ml-auto { margin-left: auto; }
</style>