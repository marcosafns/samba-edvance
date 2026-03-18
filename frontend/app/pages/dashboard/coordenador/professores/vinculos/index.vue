<template>
  <div class="page">

    <!-- Toast -->
    <Transition name="toast">
      <div v-if="toast.show" class="toast" :class="`toast--${toast.type}`">
        <Icon :name="toast.type==='ok'?'lucide:check-circle-2':'lucide:alert-circle'" class="w-4 h-4 flex-shrink-0" />
        {{ toast.msg }}
      </div>
    </Transition>

    <!-- Header -->
    <div class="page-header fade-in" :class="{ ready: mounted }">
      <div>
        <NuxtLink to="/dashboard/coordenador/professores" class="back-link">
          <Icon name="lucide:arrow-left" class="w-3.5 h-3.5" /> Professores
        </NuxtLink>
        <h1 class="page-title">Vínculos docentes</h1>
        <p class="page-sub">
          <span v-if="loading" class="skel-line" />
          <span v-else>{{ assignments.length }} vínculo{{ assignments.length !== 1 ? 's' : '' }} · {{ nProfessores }} professor{{ nProfessores !== 1 ? 'es' : '' }}</span>
        </p>
      </div>
      <button class="btn-primary" @click="abrirModal">
        <Icon name="lucide:plus" class="w-4 h-4" /> Novo vínculo
      </button>
    </div>

    <!-- Filtros -->
    <div class="filters fade-in" :class="{ ready: mounted }" style="--d:.05s">
      <div class="search-wrap">
        <Icon name="lucide:search" class="search-icon" />
        <input v-model="busca" placeholder="Buscar professor, turma ou disciplina..." class="search-input" />
        <button v-if="busca" class="search-clear" @click="busca=''"><Icon name="lucide:x" class="w-3.5 h-3.5" /></button>
      </div>
      <button v-if="filtroAtivo" class="btn-limpar" @click="limparFiltros">
        <Icon name="lucide:x" class="w-3 h-3" /> Limpar filtros
      </button>
    </div>

    <!-- Skeleton -->
    <div v-if="loading" class="grupos fade-in" :class="{ ready: mounted }" style="--d:.08s">
      <div v-for="i in 5" :key="i" class="skel-grupo" :style="`--i:${i}`" />
    </div>

    <!-- Empty -->
    <div v-else-if="!grupos.length" class="empty-state fade-in" :class="{ ready: mounted }" style="--d:.08s">
      <Icon name="lucide:link-2-off" class="w-10 h-10 text-gray-200" />
      <p class="empty-title">{{ filtroAtivo ? 'Nenhum resultado' : 'Nenhum vínculo cadastrado' }}</p>
      <p class="empty-sub">{{ filtroAtivo ? 'Tente outros filtros' : 'Associe professores a turmas e disciplinas' }}</p>
      <button v-if="!filtroAtivo" class="btn-primary mt-4" @click="abrirModal">
        <Icon name="lucide:plus" class="w-4 h-4" /> Criar primeiro vínculo
      </button>
    </div>

    <!-- Cards de professores -->
    <div v-else class="grupos fade-in" :class="{ ready: mounted }" style="--d:.08s">
      <div v-for="(g, gi) in grupos" :key="g.teacherId" class="grupo-card" :style="`--i:${gi}`">
        <div class="grupo-header" @click="toggleExpand(g.teacherId)">
          <div class="grupo-avatar" :style="avatarStyle(g.teacherName)">{{ iniciais(g.teacherName) }}</div>
          <div class="grupo-info">
            <span class="grupo-nome">{{ g.teacherName }}</span>
            <span class="grupo-count">{{ g.links.length }} vínculo{{ g.links.length !== 1 ? 's' : '' }}</span>
          </div>
          <Icon :name="expandidos.has(g.teacherId) ? 'lucide:chevron-up' : 'lucide:chevron-down'" class="chevron" />
        </div>

        <Transition name="expand">
          <div v-if="expandidos.has(g.teacherId)" class="grupo-body">
            <div class="links-grid">
              <div v-for="link in g.links" :key="link.id" class="link-card">
                <div class="link-card-body">
                  <div class="link-chip link-chip--turma">
                    <Icon name="lucide:door-open" class="w-3 h-3" />
                    {{ link.class_name }}
                  </div>
                  <div class="link-card-disc">{{ link.discipline_name }}</div>
                </div>
                <button
                  class="link-del"
                  :class="confirmId === link.id ? 'link-del--on' : ''"
                  :title="confirmId === link.id ? 'Clique para confirmar' : 'Remover vínculo'"
                  @click="clicarRemover(link.id)">
                  <Icon :name="confirmId === link.id ? 'lucide:check' : 'lucide:trash-2'" class="w-3.5 h-3.5" />
                  <span class="link-del-label">{{ confirmId === link.id ? 'Confirmar' : '' }}</span>
                </button>
              </div>
            </div>
          </div>
        </Transition>
      </div>
    </div>

    <!-- Modal novo vínculo — wizard em 3 passos por cards -->
    <Transition name="modal">
      <div v-if="showModal" class="modal-overlay" @click.self="fecharModal">
        <div class="modal-box">

          <!-- Título + step indicator -->
          <div class="modal-top">
            <div class="modal-icon" :class="stepIconBg">
              <Icon :name="stepIcon" class="w-5 h-5" :class="stepIconColor" />
            </div>
            <div>
              <h3 class="modal-title">{{ stepTitle }}</h3>
              <div class="step-pills">
                <div v-for="s in 3" :key="s" class="step-pill"
                  :class="step >= s ? 'step-pill--on' : ''">{{ s }}</div>
              </div>
            </div>
          </div>

          <!-- STEP 1: Selecionar professor -->
          <template v-if="step === 1">
            <div class="step-search">
              <Icon name="lucide:search" class="search-icon" />
              <input v-model="buscarProf" placeholder="Buscar professor..." class="search-input" autofocus />
            </div>
            <div class="card-grid">
              <button v-for="t in profsFiltrados" :key="t.id"
                class="pick-card" :class="form.teacher_user_id === t.id ? 'pick-card--on' : ''"
                @click="selecionarProf(t.id)">
                <div class="pick-avatar" :style="avatarStyle(t.name)">{{ iniciais(t.name) }}</div>
                <span class="pick-label">{{ t.name }}</span>
                <Icon v-if="form.teacher_user_id === t.id" name="lucide:check-circle-2" class="pick-check" />
              </button>
            </div>
          </template>

          <!-- STEP 2: Selecionar turma -->
          <template v-if="step === 2">
            <p class="step-context">
              <span class="step-avatar-sm" :style="avatarStyle(nomeProf(form.teacher_user_id))">{{ iniciais(nomeProf(form.teacher_user_id)) }}</span>
              {{ nomeProf(form.teacher_user_id) }}
            </p>
            <div class="step-search">
              <Icon name="lucide:search" class="search-icon" />
              <input v-model="buscarTurma" placeholder="Buscar turma..." class="search-input" autofocus />
            </div>
            <div class="card-grid">
              <button v-for="c in turmasFiltradas" :key="c.id"
                class="pick-card pick-card--turma" :class="form.class_id === c.id ? 'pick-card--on' : ''"
                @click="selecionarTurma(c.id)">
                <Icon name="lucide:door-open" class="pick-turma-icon" />
                <span class="pick-label">{{ c.name }}</span>
                <Icon v-if="form.class_id === c.id" name="lucide:check-circle-2" class="pick-check" />
              </button>
            </div>
          </template>

          <!-- STEP 3: Selecionar disciplina -->
          <template v-if="step === 3">
            <p class="step-context">
              <span class="step-avatar-sm" :style="avatarStyle(nomeProf(form.teacher_user_id))">{{ iniciais(nomeProf(form.teacher_user_id)) }}</span>
              {{ nomeProf(form.teacher_user_id) }}
              <span class="step-ctx-sep">·</span>
              <span class="step-ctx-turma">{{ nomeTurma(form.class_id) }}</span>
            </p>
            <div v-if="loadingDiscs" class="loading-discs">
              <Icon name="lucide:loader-2" class="w-5 h-5 animate-spin text-gray-400" />
              <span>Carregando disciplinas...</span>
            </div>
            <div v-else-if="!discsDaTurma.length" class="empty-discs">
              <Icon name="lucide:book-x" class="w-7 h-7 text-gray-200" />
              <p>Nenhuma disciplina disponível</p>
              <p class="text-xs text-gray-300">Professor sem vínculo ou disciplinas já atribuídas</p>
            </div>
            <div v-else class="card-grid">
              <button v-for="d in discsDaTurma" :key="d.discipline_id"
                class="pick-card pick-card--disc" :class="form.discipline_id === d.discipline_id ? 'pick-card--on' : ''"
                @click="form.discipline_id = d.discipline_id">
                <Icon name="lucide:book-open" class="pick-disc-icon" />
                <span class="pick-label">{{ d.discipline_name }}</span>
                <Icon v-if="form.discipline_id === d.discipline_id" name="lucide:check-circle-2" class="pick-check" />
              </button>
            </div>
          </template>

          <!-- Erro -->
          <Transition name="slide-down">
            <p v-if="modalErr" class="error-msg">
              <Icon name="lucide:alert-circle" class="w-3.5 h-3.5 flex-shrink-0" />
              {{ modalErr }}
            </p>
          </Transition>

          <!-- Ações -->
          <div class="modal-actions">
            <button class="btn-cancel" @click="step > 1 ? step-- : fecharModal()">
              <Icon :name="step > 1 ? 'lucide:arrow-left' : 'lucide:x'" class="w-3.5 h-3.5" />
              {{ step > 1 ? 'Voltar' : 'Cancelar' }}
            </button>
            <button v-if="step < 3" class="btn-primary"
              :disabled="(step===1 && !form.teacher_user_id) || (step===2 && !form.class_id)"
              @click="avancarStep">
              Próximo <Icon name="lucide:arrow-right" class="w-3.5 h-3.5" />
            </button>
            <button v-else class="btn-primary" :disabled="!form.discipline_id || saving" @click="criarVinculo">
              <svg v-if="saving" class="spin w-4 h-4" fill="none" viewBox="0 0 24 24">
                <circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" class="opacity-25"/>
                <path fill="currentColor" d="M4 12a8 8 0 018-8v8z" class="opacity-75"/>
              </svg>
              <Icon v-else name="lucide:check" class="w-3.5 h-3.5" />
              {{ saving ? 'Salvando...' : 'Criar vínculo' }}
            </button>
          </div>
        </div>
      </div>
    </Transition>

  </div>
</template>

<script setup lang="ts">
definePageMeta({ layout: 'dashboard' })

const { get, post, delete: del } = useApi()
const mounted = ref(false)

const teachers    = ref<any[]>([])
const classes     = ref<any[]>([])
const assignments = ref<any[]>([])
const loading     = ref(true)
const busca       = ref('')

const filtroAtivo = computed(() => !!busca.value)

const filtrados = computed(() => {
  if (!busca.value) return assignments.value
  const q = busca.value.toLowerCase()
  return assignments.value.filter(a =>
    a.teacher_name?.toLowerCase().includes(q) ||
    a.discipline_name?.toLowerCase().includes(q) ||
    a.class_name?.toLowerCase().includes(q)
  )
})

const grupos = computed(() => {
  const map = new Map<number, { teacherId:number; teacherName:string; links:any[] }>()
  for (const a of filtrados.value) {
    if (!map.has(a.teacher_user_id))
      map.set(a.teacher_user_id, { teacherId: a.teacher_user_id, teacherName: a.teacher_name, links: [] })
    map.get(a.teacher_user_id)!.links.push(a)
  }
  return [...map.values()].sort((a, b) => a.teacherName.localeCompare(b.teacherName, 'pt-BR'))
})

const teachersOrdenados = computed(() => [...teachers.value].sort((a,b) => a.name.localeCompare(b.name,'pt-BR')))
const classesOrdenadas  = computed(() => [...classes.value].sort((a,b)  => a.name.localeCompare(b.name,'pt-BR')))
const nProfessores      = computed(() => new Set(assignments.value.map(a => a.teacher_user_id)).size)

const expandidos = ref(new Set<number>())
function toggleExpand(id: number) {
  const s = new Set(expandidos.value); s.has(id) ? s.delete(id) : s.add(id); expandidos.value = s
}

// ── Modal wizard ─────────────────────────────────────────────────────────────
const showModal    = ref(false)
const step         = ref(1)
const saving       = ref(false)
const modalErr     = ref('')
const loadingDiscs = ref(false)
const discsDaTurma = ref<any[]>([])
const buscarProf   = ref('')
const buscarTurma  = ref('')
const form         = reactive({ teacher_user_id: 0, class_id: 0, discipline_id: 0 })

const profsFiltrados  = computed(() => {
  const q = buscarProf.value.toLowerCase()
  return q ? teachersOrdenados.value.filter(t => t.name.toLowerCase().includes(q)) : teachersOrdenados.value
})
const turmasFiltradas = computed(() => {
  const q = buscarTurma.value.toLowerCase()
  return q ? classesOrdenadas.value.filter(c => c.name.toLowerCase().includes(q)) : classesOrdenadas.value
})

const stepTitle   = computed(() => ['Selecionar professor','Selecionar turma','Selecionar disciplina'][step.value-1])
const stepIcon    = computed(() => ['lucide:user','lucide:door-open','lucide:book-open'][step.value-1])
const stepIconBg  = computed(() => ['bg-blue-50','bg-emerald-50','bg-violet-50'][step.value-1])
const stepIconColor = computed(() => ['text-blue-500','text-emerald-500','text-violet-500'][step.value-1])

function abrirModal() {
  Object.assign(form, { teacher_user_id: 0, class_id: 0, discipline_id: 0 })
  discsDaTurma.value = []; modalErr.value = ''
  buscarProf.value = ''; buscarTurma.value = ''
  step.value = 1; showModal.value = true
}
function fecharModal() { showModal.value = false }

function selecionarProf(id: number) {
  form.teacher_user_id = id; form.class_id = 0; form.discipline_id = 0
}
async function selecionarTurma(id: number) {
  form.class_id = id; form.discipline_id = 0
  discsDaTurma.value = []; loadingDiscs.value = true
  try {
    const todas = await get<any[]>(`/school/classes/${id}/disciplines`)
    const jaAtribuidas = new Set(
      assignments.value
        .filter((a:any) => a.class_id === id && a.teacher_user_id !== form.teacher_user_id)
        .map((a:any) => a.discipline_id)
    )
    discsDaTurma.value = todas.filter((d:any) => !jaAtribuidas.has(d.discipline_id))
  } catch { discsDaTurma.value = [] }
  finally { loadingDiscs.value = false }
}

async function avancarStep() {
  if (step.value === 2) await selecionarTurma(form.class_id)
  step.value++
}

const confirmId = ref<number|null>(null)
let confirmTimer: ReturnType<typeof setTimeout> | null = null
function clicarRemover(id: number) {
  if (confirmId.value === id) { removerVinculo(id); return }
  confirmId.value = id
  if (confirmTimer) clearTimeout(confirmTimer)
  confirmTimer = setTimeout(() => { confirmId.value = null }, 3000)
}

function nomeProf(id: any)  { return teachers.value.find(t => t.id === Number(id))?.name ?? `#${id}` }
function nomeTurma(id: any) { return classes.value.find(c => c.id === Number(id))?.name  ?? `#${id}` }
function limparFiltros()    { busca.value = '' }

const CORES = ['#3b82f6','#8b5cf6','#10b981','#f59e0b','#ef4444','#06b6d4','#ec4899','#84cc16']
function avatarStyle(name: string) {
  let h = 0; for (const c of (name??'')) h = (h * 31 + c.charCodeAt(0)) & 0xffff
  const cor = CORES[h % CORES.length]
  return `background:${cor}18;color:${cor}`
}
function iniciais(name: string) {
  return (name??'').split(' ').filter(Boolean).slice(0,2).map(w=>w[0]?.toUpperCase()).join('')
}

const toast = reactive({ show: false, msg: '', type: 'ok' as 'ok'|'err' })
let toastTimer: ReturnType<typeof setTimeout> | null = null
function showToast(msg: string, type: 'ok'|'err' = 'ok') {
  if (toastTimer) clearTimeout(toastTimer)
  Object.assign(toast, { msg, type, show: true })
  toastTimer = setTimeout(() => { toast.show = false }, 3000)
}

async function criarVinculo() {
  saving.value = true; modalErr.value = ''
  try {
    const created = await post<any>('/teacher-assignments', {
      teacher_user_id: form.teacher_user_id,
      class_id:        form.class_id,
      discipline_id:   form.discipline_id,
    })
    assignments.value.push(created)
    expandidos.value = new Set([...expandidos.value, created.teacher_user_id])
    fecharModal(); showToast('Vínculo criado com sucesso!')
  } catch (e:any) {
    modalErr.value = e?.data?.detail ?? e.message ?? 'Erro ao criar vínculo.'
  } finally { saving.value = false }
}

async function removerVinculo(id: number) {
  confirmId.value = null
  try {
    await del(`/teacher-assignments/${id}`)
    assignments.value = assignments.value.filter(a => a.id !== id)
    showToast('Vínculo removido.')
  } catch (e:any) {
    showToast(e?.data?.detail ?? 'Erro ao remover.', 'err')
  }
}

onMounted(async () => {
  await nextTick(); setTimeout(() => { mounted.value = true }, 30)
  try {
    const [tRes, cRes, aRes] = await Promise.allSettled([
      get<any[]>('/school/teachers'),
      get<any[]>('/school/classes'),
      get<any[]>('/teacher-assignments'),
    ])
    if (tRes.status === 'fulfilled') teachers.value    = tRes.value
    if (cRes.status === 'fulfilled') classes.value     = cRes.value
    if (aRes.status === 'fulfilled') assignments.value = aRes.value
    expandidos.value = new Set(grupos.value.slice(0, 5).map(g => g.teacherId))
  } finally { loading.value = false }
})
</script>

<style scoped>
.page { display:flex; flex-direction:column; gap:1.25rem; padding-bottom:2rem; }
.fade-in { opacity:0; transform:translateY(10px); transition:opacity .35s ease var(--d,.0s), transform .35s ease var(--d,.0s); }
.fade-in.ready { opacity:1; transform:translateY(0); }
.page-header { display:flex; align-items:flex-start; justify-content:space-between; gap:1rem; flex-wrap:wrap; }
.back-link   { display:inline-flex; align-items:center; gap:.4rem; font-size:.72rem; font-weight:700; color:#9ca3af; text-decoration:none; margin-bottom:.5rem; transition:color .13s; }
.back-link:hover { color:#374151; }
.page-title  { font-size:1.35rem; font-weight:800; color:#111827; margin:0 0 .2rem; }
.page-sub    { font-size:.8rem; color:#9ca3af; margin:0; }
.skel-line   { display:inline-block; width:12rem; height:.875rem; background:#f3f4f6; border-radius:.375rem; animation:shimmer 1.5s infinite; }

/* Filtros */
.filters    { display:flex; gap:.625rem; flex-wrap:wrap; align-items:center; }
.search-wrap { position:relative; flex:1; min-width:200px; }
.search-icon { position:absolute; left:.875rem; top:50%; transform:translateY(-50%); width:1rem; height:1rem; color:#d1d5db; pointer-events:none; }
.search-input { width:100%; padding:.625rem .875rem .625rem 2.5rem; border:1px solid #e5e7eb; border-radius:.75rem; font-size:.8rem; background:white; outline:none; transition:border-color .15s; }
.search-input:focus { border-color:#93c5fd; box-shadow:0 0 0 3px #eff6ff; }
.search-clear { position:absolute; right:.75rem; top:50%; transform:translateY(-50%); color:#d1d5db; background:none; border:none; cursor:pointer; }
.search-clear:hover { color:#6b7280; }
.btn-limpar { display:inline-flex; align-items:center; gap:.3rem; padding:.5rem .875rem; font-size:.72rem; font-weight:700; color:#6b7280; background:white; border:1px solid #e5e7eb; border-radius:.75rem; cursor:pointer; transition:all .13s; }
.btn-limpar:hover { color:#374151; border-color:#d1d5db; }

/* Grupos */
.grupos    { display:flex; flex-direction:column; gap:.625rem; }
.skel-grupo { height:3.75rem; background:white; border:1px solid #f3f4f6; border-radius:1rem; animation:shimmer 1.5s infinite; animation-delay:calc(var(--i,0)*70ms); }
.empty-state { display:flex; flex-direction:column; align-items:center; gap:.5rem; padding:4rem 1rem; background:white; border:2px dashed #f3f4f6; border-radius:1rem; text-align:center; }
.empty-title { font-size:.875rem; font-weight:700; color:#9ca3af; margin:.5rem 0 0; }
.empty-sub   { font-size:.75rem; color:#d1d5db; margin:0; }

.grupo-card { background:white; border:1px solid #f3f4f6; border-radius:1rem; overflow:hidden; transition:border-color .13s; animation:card-in .32s ease both; animation-delay:calc(var(--i,0)*40ms); }
.grupo-card:hover { border-color:#e5e7eb; }
@keyframes card-in { from{opacity:0;transform:translateY(6px)} to{opacity:1;transform:none} }
.grupo-header { display:flex; align-items:center; gap:.875rem; padding:.875rem 1.25rem; cursor:pointer; user-select:none; transition:background .13s; }
.grupo-header:hover { background:#fafafa; }
.grupo-avatar { width:2.5rem; height:2.5rem; border-radius:9999px; font-size:.78rem; font-weight:700; display:flex; align-items:center; justify-content:center; flex-shrink:0; }
.grupo-info  { flex:1; min-width:0; }
.grupo-nome  { display:block; font-size:.875rem; font-weight:700; color:#111827; }
.grupo-count { display:block; font-size:.68rem; color:#9ca3af; margin-top:.1rem; }
.chevron     { width:1rem; height:1rem; color:#d1d5db; flex-shrink:0; }
.grupo-body  { border-top:1px solid #f9fafb; padding:.875rem 1.25rem; }

/* Link cards grid */
.links-grid  { display:grid; grid-template-columns:repeat(auto-fill, minmax(220px, 1fr)); gap:.625rem; }
.link-card   { display:flex; align-items:center; justify-content:space-between; gap:.625rem; background:#f8fafc; border:1.5px solid #f1f5f9; border-radius:.875rem; padding:.625rem .875rem; transition:all .13s; }
.link-card:hover { border-color:#e2e8f0; background:#f1f5f9; }
.link-card-body  { flex:1; min-width:0; display:flex; flex-direction:column; gap:.3rem; }
.link-chip { display:inline-flex; align-items:center; gap:.3rem; padding:.2rem .5rem; border-radius:9999px; font-size:.65rem; font-weight:700; width:fit-content; }
.link-chip--turma { background:#dbeafe; color:#1d4ed8; }
.link-card-disc  { font-size:.78rem; font-weight:700; color:#1e293b; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.link-del { width:1.875rem; height:1.875rem; border-radius:.5rem; border:none; background:white; cursor:pointer; display:flex; align-items:center; justify-content:center; gap:.25rem; color:#cbd5e1; border:1px solid #e2e8f0; transition:all .13s; flex-shrink:0; }
.link-del:hover  { color:#ef4444; border-color:#fecaca; background:#fef2f2; }
.link-del--on    { color:#ef4444; border-color:#fecaca; background:#fef2f2; animation:pulse-del .65s ease infinite; }
.link-del-label  { font-size:.62rem; font-weight:700; }
@keyframes pulse-del { 0%,100%{opacity:1} 50%{opacity:.55} }

/* Modal wizard */
.modal-overlay { position:fixed; inset:0; z-index:50; display:flex; align-items:center; justify-content:center; padding:1rem; background:rgba(0,0,0,.3); backdrop-filter:blur(3px); }
.modal-box { background:white; border-radius:1.25rem; padding:1.5rem; width:100%; max-width:28rem; display:flex; flex-direction:column; gap:1rem; box-shadow:0 32px 80px rgba(0,0,0,.16); max-height:90vh; overflow-y:auto; }
.modal-top { display:flex; align-items:flex-start; gap:.875rem; }
.modal-icon { width:2.75rem; height:2.75rem; border-radius:.875rem; display:flex; align-items:center; justify-content:center; flex-shrink:0; }
.modal-title { font-size:.9rem; font-weight:800; color:#111827; margin:0 0 .5rem; }
.step-pills  { display:flex; gap:.3rem; }
.step-pill   { width:1.5rem; height:.25rem; border-radius:9999px; background:#f3f4f6; transition:background .2s; }
.step-pill--on { background:#111827; }

/* Step content */
.step-search { position:relative; }
.step-context { display:flex; align-items:center; gap:.5rem; font-size:.8rem; font-weight:600; color:#374151; padding:.5rem .75rem; background:#f8fafc; border-radius:.75rem; }
.step-avatar-sm { width:1.75rem; height:1.75rem; border-radius:9999px; font-size:.6rem; font-weight:700; display:flex; align-items:center; justify-content:center; flex-shrink:0; }
.step-ctx-sep   { color:#d1d5db; }
.step-ctx-turma { color:#2563eb; font-weight:700; }

/* Pick cards */
.card-grid { display:flex; flex-direction:column; gap:.375rem; max-height:18rem; overflow-y:auto; padding-right:.25rem; }
.pick-card { display:flex; align-items:center; gap:.75rem; padding:.625rem .875rem; border:1.5px solid #f3f4f6; border-radius:.875rem; background:white; cursor:pointer; text-align:left; transition:all .15s; width:100%; }
.pick-card:hover { border-color:#e5e7eb; background:#fafafa; transform:translateX(2px); }
.pick-card--on   { border-color:#6366f1; background:#eef2ff; }
.pick-card--turma.pick-card--on { border-color:#2563eb; background:#eff6ff; }
.pick-card--disc.pick-card--on  { border-color:#7c3aed; background:#f5f3ff; }
.pick-avatar { width:2rem; height:2rem; border-radius:9999px; font-size:.65rem; font-weight:700; display:flex; align-items:center; justify-content:center; flex-shrink:0; }
.pick-turma-icon { width:1.125rem; height:1.125rem; color:#2563eb; flex-shrink:0; }
.pick-disc-icon  { width:1.125rem; height:1.125rem; color:#7c3aed; flex-shrink:0; }
.pick-label { flex:1; font-size:.8rem; font-weight:600; color:#374151; min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.pick-check { width:1.125rem; height:1.125rem; color:#6366f1; flex-shrink:0; }

.loading-discs { display:flex; align-items:center; justify-content:center; gap:.75rem; padding:2rem; font-size:.8rem; color:#9ca3af; }
.empty-discs   { display:flex; flex-direction:column; align-items:center; gap:.375rem; padding:2rem 1rem; text-align:center; }
.empty-discs p { font-size:.78rem; color:#9ca3af; margin:0; }

/* Buttons */
.btn-primary { display:inline-flex; align-items:center; gap:.4rem; padding:.6rem 1.1rem; background:#111827; color:white; font-size:.8rem; font-weight:700; border-radius:.75rem; border:none; cursor:pointer; white-space:nowrap; transition:all .13s; }
.btn-primary:hover:not(:disabled) { background:#1f2937; }
.btn-primary:disabled { opacity:.4; cursor:not-allowed; }
.btn-cancel  { display:inline-flex; align-items:center; gap:.4rem; padding:.6rem 1.1rem; background:white; color:#6b7280; font-size:.8rem; font-weight:700; border-radius:.75rem; border:1px solid #e5e7eb; cursor:pointer; transition:all .13s; }
.btn-cancel:hover { background:#f9fafb; }
.modal-actions { display:flex; gap:.5rem; padding-top:.25rem; }

/* Error */
.error-msg { display:flex; align-items:center; gap:.4rem; font-size:.72rem; color:#ef4444; font-weight:600; }

/* Toast */
.toast { position:fixed; bottom:1.5rem; right:1.5rem; z-index:60; display:flex; align-items:center; gap:.75rem; padding:.75rem 1.125rem; border-radius:.875rem; font-size:.8rem; font-weight:600; min-width:14rem; box-shadow:0 8px 24px rgba(0,0,0,.12); }
.toast--ok  { background:#111827; color:white; }
.toast--err { background:#dc2626; color:white; }

@keyframes shimmer { 0%,100%{opacity:1} 50%{opacity:.45} }
@keyframes spin    { to{transform:rotate(360deg)} }
.spin { animation:spin .8s linear infinite; }
.mt-4 { margin-top:1rem; }

.modal-enter-active { transition:opacity .18s ease; }
.modal-leave-active { transition:opacity .15s ease; }
.modal-enter-from, .modal-leave-to { opacity:0; }
.expand-enter-active { transition:all .25s ease; overflow:hidden; }
.expand-leave-active { transition:all .2s ease; overflow:hidden; }
.expand-enter-from, .expand-leave-to { opacity:0; max-height:0; }
.expand-enter-to, .expand-leave-from { max-height:80rem; }
.slide-down-enter-active { transition:all .18s ease; overflow:hidden; }
.slide-down-leave-active { transition:all .14s ease; overflow:hidden; }
.slide-down-enter-from, .slide-down-leave-to { opacity:0; max-height:0; transform:translateY(-4px); }
.slide-down-enter-to, .slide-down-leave-from { max-height:3rem; }
.toast-enter-active { transition:all .3s cubic-bezier(.175,.885,.32,1.275); }
.toast-leave-active { transition:all .2s ease; }
.toast-enter-from   { opacity:0; transform:translateY(12px) scale(.95); }
.toast-leave-to     { opacity:0; transform:translateY(6px); }
</style>