<template>
  <div class="wizard-page" :class="{ ready: mounted }">

    <!-- Back -->
    <NuxtLink to="/dashboard/coordenador/simulados" class="back-link">
      <Icon name="lucide:arrow-left" class="w-3.5 h-3.5" /> Simulados
    </NuxtLink>

    <!-- Progress rail -->
    <div class="rail">
      <div v-for="(s, i) in steps" :key="i"
        class="rail-step"
        :class="i < step ? 'rail-done' : i === step ? 'rail-active' : 'rail-idle'"
        @click="i < step ? goTo(i) : null">
        <div class="rail-dot">
          <Icon v-if="i < step" name="lucide:check" class="w-3 h-3" />
          <span v-else>{{ i + 1 }}</span>
        </div>
        <span class="rail-label">{{ s.label }}</span>
        <div v-if="i < steps.length - 1" class="rail-line" :class="i < step ? 'rail-line--done' : ''" />
      </div>
    </div>

    <!-- Step card -->
    <div class="step-card">

      <!-- ── STEP 0: Info básica ─────────────────────────────────────── -->
      <template v-if="step === 0">
        <div class="step-header">
          <div class="step-icon bg-blue-50"><Icon name="lucide:file-text" class="w-5 h-5 text-blue-500" /></div>
          <div>
            <h2 class="step-title">Informações básicas</h2>
            <p class="step-sub">Nome, área e formato do simulado</p>
          </div>
        </div>

        <div class="field">
          <label class="field-label">Título <span class="req">*</span></label>
          <input v-model="form.title" placeholder="Ex: Simulado SARESP 2025 — 3ª Série"
            class="field-input" :class="err.title ? 'field-input--err' : ''" @keydown.enter="nextStep" />
          <p v-if="err.title" class="field-err">{{ err.title }}</p>
        </div>

        <div class="field">
          <label class="field-label">Área de conhecimento <span class="field-opt">opcional</span></label>
          <input v-model="form.area" placeholder="Ex: Ciências da Natureza, Matemática..."
            class="field-input" @keydown.enter="nextStep" />
        </div>

        <div class="divider" />

        <div class="field">
          <label class="field-label">Alternativas por questão <span class="req">*</span></label>
          <div class="toggle-row">
            <button v-for="n in [4,5]" :key="n"
              class="toggle-opt" :class="form.options_count===n?'toggle-opt--on':'toggle-opt--off'"
              @click="form.options_count=n">
              <span class="toggle-num">{{ n }}</span>
              <span class="toggle-sub">{{ n===4?'A — D':'A — E' }}</span>
            </button>
          </div>
        </div>

        <div class="divider" />

        <div class="field">
          <label class="field-label">Gabarito fornecido por <span class="req">*</span></label>
          <div class="src-row">
            <button v-for="src in answerSources" :key="src.value"
              class="src-btn" :class="form.answer_source===src.value?'src-btn--on':'src-btn--off'"
              @click="form.answer_source=src.value">
              <Icon :name="src.icon" class="w-4 h-4 flex-shrink-0 mt-0.5" />
              <div>
                <p class="src-label">{{ src.label }}</p>
                <p class="src-desc">{{ src.desc }}</p>
              </div>
            </button>
          </div>
        </div>
      </template>

      <!-- ── STEP 1: Turmas ─────────────────────────────────────────── -->
      <template v-if="step === 1">
        <div class="step-header">
          <div class="step-icon bg-emerald-50"><Icon name="lucide:door-open" class="w-5 h-5 text-emerald-500" /></div>
          <div>
            <h2 class="step-title">Turmas participantes</h2>
            <p class="step-sub">Quais turmas vão realizar este simulado?</p>
          </div>
        </div>

        <div class="search-wrap">
          <Icon name="lucide:search" class="search-icon" />
          <input v-model="buscaTurma" placeholder="Buscar turma..." class="search-input" />
        </div>

        <div v-if="loadingClasses" class="skel-list">
          <div v-for="i in 4" :key="i" class="skel-row" :style="`--i:${i}`" />
        </div>
        <div v-else-if="!classesFiltradas.length" class="empty-list">
          <Icon name="lucide:inbox" class="w-7 h-7 text-gray-200" />
          <p>Nenhuma turma encontrada</p>
        </div>
        <div v-else class="check-list">
          <label v-for="cls in classesFiltradas" :key="cls.id" class="check-item"
            :class="selectedClasses.has(cls.id)?'check-item--on':''">
            <div class="check-box" :class="selectedClasses.has(cls.id)?'check-box--on':''">
              <Icon v-if="selectedClasses.has(cls.id)" name="lucide:check" class="w-3 h-3 text-white" />
            </div>
            <input type="checkbox" class="hidden" :value="cls.id"
              :checked="selectedClasses.has(cls.id)" @change="toggleClass(cls.id)" />
            <span class="check-label">{{ cls.name }}</span>
          </label>
        </div>
        <p v-if="err.classes" class="field-err mt-2">{{ err.classes }}</p>
        <div v-if="selectedClasses.size" class="sel-summary">
          <Icon name="lucide:check-circle-2" class="w-3.5 h-3.5 text-emerald-500" />
          {{ selectedClasses.size }} turma{{ selectedClasses.size!==1?'s':'' }} selecionada{{ selectedClasses.size!==1?'s':'' }}
        </div>
      </template>

      <!-- ── STEP 2: Cotas ──────────────────────────────────────────── -->
      <template v-if="step === 2">
        <div class="step-header">
          <div class="step-icon bg-violet-50"><Icon name="lucide:target" class="w-5 h-5 text-violet-500" /></div>
          <div>
            <h2 class="step-title">Cotas por disciplina</h2>
            <p class="step-sub">Quantas questões cada disciplina deve ter? (0 = sem limite)</p>
          </div>
        </div>

        <div v-if="loadingDiscs" class="skel-list">
          <div v-for="i in 5" :key="i" class="skel-row" :style="`--i:${i}`" />
        </div>
        <div v-else class="quota-list">
          <div v-for="disc in disciplines" :key="disc.id" class="quota-row">
            <span class="quota-name">{{ disc.name }}</span>
            <div class="quota-ctrl">
              <button class="quota-btn" @click="changeQuota(disc.id,-1)">−</button>
              <input :value="quotas[disc.id]??0" type="number" min="0" max="99"
                class="quota-input"
                @input="quotas[disc.id]=Math.max(0,Math.min(99,Number(($event.target as HTMLInputElement).value)))" />
              <button class="quota-btn" @click="changeQuota(disc.id,1)">+</button>
            </div>
          </div>
        </div>

        <div class="quota-total">
          <span>Total de questões</span>
          <span class="quota-total-val">{{ totalQuota }}</span>
        </div>
        <p class="field-hint">Disciplinas com cota 0 serão ignoradas. Você pode ajustar depois.</p>
      </template>

      <!-- ── STEP 3: Professores ────────────────────────────────────── -->
      <template v-if="step === 3">
        <div class="step-header">
          <div class="step-icon bg-amber-50"><Icon name="lucide:users" class="w-5 h-5 text-amber-500" /></div>
          <div>
            <h2 class="step-title">Atribuir professores</h2>
            <p class="step-sub">Defina quem envia questões de cada disciplina em cada turma</p>
          </div>
        </div>

        <!-- Form de atribuição -->
        <div class="assign-form">
          <div class="assign-form-row">
          <div class="field">
            <label class="field-label">Professor</label>
            <div class="sel-wrap">
              <Icon name="lucide:user" class="sel-icon" />
              <select v-model="assignForm.teacher_id" class="sel" @change="assignForm.class_id='';assignForm.discipline_id='';discsFiltradas=[]">
                <option value="">Selecione...</option>
                <option v-for="t in professoresFiltrados" :key="t.id" :value="t.id">{{ t.name }}</option>
              </select>
            </div>
          </div>
          <div class="field">
            <label class="field-label">Turma</label>
            <div class="sel-wrap">
              <Icon name="lucide:door-open" class="sel-icon" />
              <select v-model="assignForm.class_id" class="sel" @change="onChangeTurmaAssign">
                <option value="">Selecione...</option>
                <option v-for="cid in Array.from(selectedClasses)" :key="cid" :value="cid">
                  {{ allClasses.find(c=>c.id===cid)?.name ?? `#${cid}` }}
                </option>
              </select>
            </div>
          </div>
          <div class="field">
            <label class="field-label">
              Disciplina
              <span v-if="assignForm.teacher_id&&assignForm.class_id&&!loadingDiscAssign&&!discsFiltradas.length"
                class="label-warn">sem vínculo nesta turma</span>
            </label>
            <div class="sel-wrap">
              <Icon name="lucide:book-open" class="sel-icon" />
              <select v-model="assignForm.discipline_id" class="sel"
                :disabled="!assignForm.teacher_id||!assignForm.class_id||loadingDiscAssign||!discsFiltradas.length">
                <option value="">{{
                  !assignForm.teacher_id||!assignForm.class_id ? 'Selecione professor e turma'
                  : loadingDiscAssign ? 'Carregando...'
                  : discsFiltradas.length ? 'Selecione...'
                  : 'Nenhuma disponível'
                }}</option>
                <option v-for="d in discsFiltradas" :key="d.id" :value="d.id">{{ d.name }}</option>
              </select>

            </div>
          </div>
          </div>
          <button class="btn-add-assign"
            :disabled="!assignForm.teacher_id||!assignForm.class_id||!assignForm.discipline_id"
            @click="addAssignment">
            <Icon name="lucide:plus" class="w-3.5 h-3.5" /> Adicionar
          </button>
        </div>

        <!-- Lista de atribuições adicionadas -->
        <div v-if="!assignments.length" class="empty-list mt-2">
          <Icon name="lucide:link-2-off" class="w-7 h-7 text-gray-200" />
          <p>Nenhuma atribuição ainda</p>
          <p class="text-xs text-gray-300">Você pode pular e atribuir depois</p>
        </div>
        <div v-else class="assign-list">
          <div v-for="(a, i) in assignments" :key="i" class="assign-item">
            <div class="assign-badges">
              <span class="badge badge--prof">{{ a.teacher_name }}</span>
              <span class="assign-arr">→</span>
              <span class="badge badge--turma">{{ a.class_name }}</span>
              <span class="assign-dot">·</span>
              <span class="badge badge--disc">{{ a.discipline_name }}</span>
            </div>
            <button class="del-assign" @click="assignments.splice(i,1)">
              <Icon name="lucide:x" class="w-3 h-3" />
            </button>
          </div>
        </div>
      </template>

      <!-- ── STEP 4: Revisão ────────────────────────────────────────── -->
      <template v-if="step === 4">
        <div class="step-header">
          <div class="step-icon bg-indigo-50"><Icon name="lucide:check-square" class="w-5 h-5 text-indigo-500" /></div>
          <div>
            <h2 class="step-title">Confirmar e criar</h2>
            <p class="step-sub">Revise antes de criar o simulado</p>
          </div>
        </div>

        <div class="review-grid">
          <div class="review-block">
            <p class="review-label">Título</p>
            <p class="review-val">{{ form.title }}</p>
          </div>
          <div class="review-block">
            <p class="review-label">Área</p>
            <p class="review-val">{{ form.area || '—' }}</p>
          </div>
          <div class="review-block">
            <p class="review-label">Alternativas</p>
            <p class="review-val">{{ form.options_count }} (A–{{ form.options_count===4?'D':'E' }})</p>
          </div>
          <div class="review-block">
            <p class="review-label">Gabarito</p>
            <p class="review-val">{{ form.answer_source==='teachers'?'Professores':'Coordenador (OMR)' }}</p>
          </div>
        </div>

        <div class="review-section">
          <p class="review-section-title">
            <Icon name="lucide:door-open" class="w-3.5 h-3.5" />
            Turmas ({{ selectedClasses.size }})
          </p>
          <div class="review-tags">
            <span v-for="cid in Array.from(selectedClasses)" :key="cid" class="rtag rtag--turma">
              {{ allClasses.find(c=>c.id===cid)?.name ?? `#${cid}` }}
            </span>
          </div>
        </div>

        <div class="review-section">
          <p class="review-section-title">
            <Icon name="lucide:target" class="w-3.5 h-3.5" />
            Cotas ({{ totalQuota }} questões)
          </p>
          <div class="review-quotas">
            <div v-for="disc in disciplines.filter(d=>(quotas[d.id]??0)>0)" :key="disc.id" class="review-quota-row">
              <span class="rq-name">{{ disc.name }}</span>
              <span class="rq-val">{{ quotas[disc.id] }}</span>
            </div>
            <p v-if="!disciplines.filter(d=>(quotas[d.id]??0)>0).length" class="text-xs text-gray-400">Sem cotas definidas</p>
          </div>
        </div>

        <div class="review-section">
          <p class="review-section-title">
            <Icon name="lucide:users" class="w-3.5 h-3.5" />
            Atribuições ({{ assignments.length }})
          </p>
          <div v-if="!assignments.length" class="text-xs text-gray-400 mt-1">Nenhuma atribuição — você pode adicionar depois</div>
          <div v-else class="review-assigns">
            <div v-for="(a,i) in assignments" :key="i" class="review-assign-row">
              <span class="ra-prof">{{ a.teacher_name }}</span>
              <span class="ra-sep">→</span>
              <span class="ra-turma">{{ a.class_name }}</span>
              <span class="ra-sep">·</span>
              <span class="ra-disc">{{ a.discipline_name }}</span>
            </div>
          </div>
        </div>

        <div v-if="errorMsg" class="error-box">
          <Icon name="lucide:alert-circle" class="w-4 h-4 flex-shrink-0" />
          {{ errorMsg }}
        </div>
      </template>

      <!-- Nav buttons -->
      <div class="step-nav">
        <button v-if="step > 0" class="btn-back" @click="step--">
          <Icon name="lucide:arrow-left" class="w-3.5 h-3.5" /> Voltar
        </button>
        <NuxtLink v-else to="/dashboard/coordenador/simulados" class="btn-back">Cancelar</NuxtLink>

        <button v-if="step < steps.length - 1" class="btn-next" @click="nextStep">
          Próximo <Icon name="lucide:arrow-right" class="w-3.5 h-3.5" />
        </button>
        <button v-else class="btn-finish" :disabled="saving" @click="finish">
          <svg v-if="saving" class="spin w-4 h-4" fill="none" viewBox="0 0 24 24">
            <circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" class="opacity-25"/>
            <path fill="currentColor" d="M4 12a8 8 0 018-8v8z" class="opacity-75"/>
          </svg>
          <Icon v-else name="lucide:check" class="w-4 h-4" />
          {{ saving ? 'Criando...' : 'Criar simulado' }}
        </button>
      </div>

    </div>
  </div>
</template>

<script setup lang="ts">
definePageMeta({ layout: 'dashboard' })

const { get, post } = useApi()
const mounted = ref(false)
onMounted(async () => {
  await nextTick(); setTimeout(() => { mounted.value = true }, 30)
  loadData()
})

// ── Steps ─────────────────────────────────────────────────────────────────
const steps = [
  { label: 'Básico',       icon: 'lucide:file-text'   },
  { label: 'Turmas',       icon: 'lucide:door-open'   },
  { label: 'Cotas',        icon: 'lucide:target'      },
  { label: 'Professores',  icon: 'lucide:users'       },
  { label: 'Confirmar',    icon: 'lucide:check-square'},
]
const step = ref(0)
function goTo(i: number) { if (i < step.value) step.value = i }

// ── Form data ──────────────────────────────────────────────────────────────
const form = reactive({ title: '', area: '', options_count: 4, answer_source: 'teachers' })
const err  = reactive({ title: '', classes: '' })
const errorMsg = ref('')
const saving   = ref(false)

const answerSources = [
  { value:'teachers',        label:'Professores',  icon:'lucide:users',      desc:'Cada professor informa o gabarito' },
  { value:'coordinator_omr', label:'Coordenador',  icon:'lucide:user-check', desc:'Coordenador lança via OMR' },
]

// ── Data ────────────────────────────────────────────────────────────────────
const allClasses   = ref<any[]>([])
const disciplines  = ref<any[]>([])
const teachers        = ref<any[]>([])
const teacherSubjects = ref<any[]>([])   // vínculos professor→turma→disciplina

// Apenas professores com vínculo em ao menos uma turma selecionada
const professoresFiltrados = computed(() => {
  if (!selectedClasses.value.size) return teachers.value
  const tidsComVinculo = new Set(
    teacherSubjects.value
      .filter((s:any) => selectedClasses.value.has(s.class_id))
      .map((s:any) => s.teacher_user_id)
  )
  return teachers.value.filter((t:any) => tidsComVinculo.has(t.id))
})
const loadingClasses = ref(true)
const loadingDiscs   = ref(true)

async function loadData() {
  const [cRes, dRes, tRes, tsRes] = await Promise.allSettled([
    get<any[]>('/school/classes'),
    get<any[]>('/disciplines/'),
    get<any[]>('/school/teachers'),
    get<any[]>('/teacher-assignments'),  // vínculos com nomes já resolvidos
  ])
  if (cRes.status==='fulfilled')  { allClasses.value  = cRes.value; loadingClasses.value=false }
  if (dRes.status==='fulfilled')  { disciplines.value = dRes.value; dRes.value.forEach((d:any) => { if (!(d.id in quotas)) quotas[d.id]=0 }); loadingDiscs.value=false }
  if (tRes.status==='fulfilled')  teachers.value = tRes.value
  if (tsRes.status==='fulfilled') teacherSubjects.value = tsRes.value
}

// ── Step 1: Turmas ─────────────────────────────────────────────────────────
const selectedClasses = ref(new Set<number>())
const buscaTurma      = ref('')
const classesFiltradas = computed(() => {
  const q = buscaTurma.value.toLowerCase()
  return q ? allClasses.value.filter(c=>c.name.toLowerCase().includes(q)) : allClasses.value
})
function toggleClass(id: number) {
  const s = new Set(selectedClasses.value)
  s.has(id) ? s.delete(id) : s.add(id)
  selectedClasses.value = s
}

// ── Step 2: Cotas ───────────────────────────────────────────────────────────
const quotas = reactive<Record<number,number>>({})
const totalQuota = computed(() => Object.values(quotas).reduce((s,v)=>s+(v??0),0))
function changeQuota(id: number, delta: number) {
  quotas[id] = Math.max(0, Math.min(99, (quotas[id]??0) + delta))
}

// ── Step 3: Professores ─────────────────────────────────────────────────────
const assignments    = ref<any[]>([])
const discsFiltradas = ref<any[]>([])
const loadingDiscAssign = ref(false)
const assignForm = reactive({ teacher_id: '', class_id: '', discipline_id: '' })

function onChangeTurmaAssign() {
  assignForm.discipline_id = ''; discsFiltradas.value = []
  if (!assignForm.teacher_id || !assignForm.class_id) return
  const tid = Number(assignForm.teacher_id)
  const cid = Number(assignForm.class_id)

  // 1. Disciplinas que este professor ministra nesta turma
  const vinculados = teacherSubjects.value.filter(
    (s:any) => s.teacher_user_id === tid && s.class_id === cid
  )

  // 2. Só disciplinas que têm cota > 0 definida neste simulado
  const comCota = new Set(
    Object.entries(quotas)
      .filter(([, v]) => (v ?? 0) > 0)
      .map(([k]) => Number(k))
  )

  // 3. Disciplinas já atribuídas a OUTRO professor nesta turma
  const jaAtribuidas = new Set(
    assignments.value
      .filter((a:any) => a.class_id === cid && a.teacher_user_id !== tid)
      .map((a:any) => a.discipline_id)
  )

  discsFiltradas.value = vinculados
    .filter((s:any) => comCota.has(s.discipline_id) && !jaAtribuidas.has(s.discipline_id))
    .map((s:any) => ({
      id:   s.discipline_id,
      name: s.discipline_name ?? disciplines.value.find((d:any)=>d.id===s.discipline_id)?.name ?? `#${s.discipline_id}`
    }))
}

function addAssignment() {
  if (!assignForm.teacher_id || !assignForm.class_id || !assignForm.discipline_id) return
  // Evita duplicata
  const exists = assignments.value.some(a =>
    a.teacher_user_id===Number(assignForm.teacher_id) &&
    a.class_id===Number(assignForm.class_id) &&
    a.discipline_id===Number(assignForm.discipline_id)
  )
  if (exists) return
  assignments.value.push({
    teacher_user_id: Number(assignForm.teacher_id),
    class_id:        Number(assignForm.class_id),
    discipline_id:   Number(assignForm.discipline_id),
    teacher_name:    teachers.value.find(t=>t.id===Number(assignForm.teacher_id))?.name ?? `#${assignForm.teacher_id}`,
    class_name:      allClasses.value.find(c=>c.id===Number(assignForm.class_id))?.name ?? `#${assignForm.class_id}`,
    discipline_name: discsFiltradas.value.find(d=>d.id===Number(assignForm.discipline_id))?.name ?? `#${assignForm.discipline_id}`,
  })
  Object.assign(assignForm, { teacher_id:'', class_id:'', discipline_id:'' })
  discsFiltradas.value = []
}

// ── Navigation ──────────────────────────────────────────────────────────────
function nextStep() {
  err.title = ''; err.classes = ''
  if (step.value === 0) {
    if (!form.title.trim()) { err.title = 'O título é obrigatório.'; return }
  }
  if (step.value === 1) {
    if (!selectedClasses.value.size) { err.classes = 'Selecione ao menos uma turma.'; return }
  }
  step.value++
}

// ── Finish: cria tudo em sequência ──────────────────────────────────────────
async function finish() {
  saving.value = true; errorMsg.value = ''
  try {
    // 1. Cria o simulado
    const created = await post<any>('/exams/', {
      title:         form.title.trim(),
      area:          form.area.trim() || null,
      options_count: form.options_count,
      answer_source: form.answer_source,
    })
    if (!created?.id) throw new Error('Erro ao criar simulado.')
    const id = created.id

    // 2. Vincula turmas
    if (selectedClasses.value.size) {
      await post(`/exams/${id}/assign-classes`, {
        class_ids: Array.from(selectedClasses.value)
      }).catch(() => {})
    }

    // 3. Define cotas (apenas as > 0)
    const quotaItems = Object.entries(quotas)
      .map(([k,v]) => ({ discipline_id: Number(k), quota: Number(v) }))
      .filter(it => it.quota > 0)
    if (quotaItems.length) {
      await post(`/exams/${id}/quotas`, { items: quotaItems }).catch(() => {})
    }

    // 4. Atribui professores
    if (assignments.value.length) {
      await post(`/exams/${id}/assign-teachers`, {
        items: assignments.value.map(a => ({
          teacher_user_id: a.teacher_user_id,
          class_id:        a.class_id,
          discipline_id:   a.discipline_id,
        }))
      }).catch(() => {})
    }

    await navigateTo(`/dashboard/coordenador/simulados/${id}`)
  } catch (e: any) {
    errorMsg.value = e?.data?.detail ?? e.message ?? 'Erro ao criar simulado.'
  } finally { saving.value = false }
}
</script>

<style scoped>
.wizard-page {
  max-width:38rem; margin:0 auto; display:flex; flex-direction:column; gap:1.25rem;
  padding-bottom:2rem;
  opacity:0; transform:translateY(10px);
  transition:opacity .35s ease, transform .35s ease;
}
.wizard-page.ready { opacity:1; transform:translateY(0); }

.back-link {
  display:inline-flex; align-items:center; gap:.4rem;
  font-size:.72rem; font-weight:700; color:#9ca3af; text-decoration:none; transition:color .13s;
}
.back-link:hover { color:#374151; }

/* Rail */
.rail { display:flex; align-items:center; gap:0; background:white; border:1px solid #f3f4f6; border-radius:1rem; padding:.75rem 1.25rem; overflow:hidden; }
.rail-step { display:flex; align-items:center; gap:.375rem; flex-shrink:0; cursor:default; }
.rail-step.rail-done { cursor:pointer; }
.rail-dot {
  width:1.625rem; height:1.625rem; border-radius:9999px; font-size:.68rem; font-weight:700;
  display:flex; align-items:center; justify-content:center; flex-shrink:0; transition:all .2s;
}
.rail-idle   .rail-dot { background:#f3f4f6; color:#9ca3af; }
.rail-active .rail-dot { background:#111827; color:white; }
.rail-done   .rail-dot { background:#10b981; color:white; }
.rail-label { font-size:.7rem; font-weight:700; white-space:nowrap; transition:color .2s; display:none; }
@media(min-width:480px) { .rail-label { display:inline; } }
.rail-idle   .rail-label { color:#9ca3af; }
.rail-active .rail-label { color:#111827; }
.rail-done   .rail-label { color:#10b981; }
.rail-line { flex:1; min-width:.75rem; height:1px; background:#f3f4f6; margin:0 .375rem; }
.rail-line--done { background:#d1fae5; }

/* Step card */
.step-card {
  background:white; border:1px solid #f3f4f6; border-radius:1rem;
  padding:1.5rem; display:flex; flex-direction:column; gap:1.125rem;
}
.step-header { display:flex; align-items:center; gap:.875rem; }
.step-icon   { width:2.75rem; height:2.75rem; border-radius:.75rem; display:flex; align-items:center; justify-content:center; flex-shrink:0; }
.step-title  { font-size:1rem; font-weight:800; color:#111827; margin:0 0 .15rem; }
.step-sub    { font-size:.75rem; color:#9ca3af; margin:0; }

/* Fields */
.field       { display:flex; flex-direction:column; gap:.375rem; }
.field-label { font-size:.68rem; font-weight:700; text-transform:uppercase; letter-spacing:.08em; color:#6b7280; display:flex; align-items:center; gap:.5rem; }
.field-opt   { font-size:.65rem; color:#d1d5db; font-weight:600; text-transform:none; letter-spacing:0; }
.req         { color:#f87171; }
.field-input { padding:.625rem .875rem; border:1px solid #e5e7eb; border-radius:.75rem; font-size:.875rem; color:#111827; outline:none; transition:border-color .15s; }
.field-input:focus { border-color:#93c5fd; box-shadow:0 0 0 3px #eff6ff; }
.field-input--err  { border-color:#fca5a5; }
.field-err   { font-size:.72rem; color:#ef4444; font-weight:600; }
.field-hint  { font-size:.7rem; color:#9ca3af; }
.label-warn  { font-size:.65rem; color:#f59e0b; font-weight:600; text-transform:none; letter-spacing:0; }
.divider     { height:1px; background:#f9fafb; }

/* Toggle */
.toggle-row { display:grid; grid-template-columns:1fr 1fr; gap:.5rem; }
.toggle-opt {
  padding:.75rem; border-radius:.75rem; border:2px solid; cursor:pointer;
  display:flex; flex-direction:column; align-items:center; gap:.2rem; transition:all .13s;
}
.toggle-opt--off { border-color:#f3f4f6; background:#fafafa; color:#6b7280; }
.toggle-opt--off:hover { border-color:#d1d5db; }
.toggle-opt--on  { border-color:#111827; background:#111827; color:white; }
.toggle-num { font-size:1.25rem; font-weight:800; line-height:1; }
.toggle-sub { font-size:.65rem; font-weight:600; opacity:.7; }

/* Source */
.src-row { display:grid; grid-template-columns:1fr 1fr; gap:.5rem; }
.src-btn  { padding:.75rem 1rem; border-radius:.75rem; border:2px solid; cursor:pointer; display:flex; align-items:flex-start; gap:.75rem; text-align:left; transition:all .13s; }
.src-btn--off { border-color:#f3f4f6; background:#fafafa; color:#374151; }
.src-btn--off:hover { border-color:#d1d5db; }
.src-btn--on  { border-color:#111827; background:#111827; color:white; }
.src-label { font-size:.8rem; font-weight:700; }
.src-desc  { font-size:.68rem; opacity:.6; margin-top:.2rem; line-height:1.4; }

/* Classes list */
.search-wrap  { position:relative; }
.search-icon  { position:absolute; left:.875rem; top:50%; transform:translateY(-50%); width:1rem; height:1rem; color:#d1d5db; pointer-events:none; }
.search-input { width:100%; padding:.625rem .875rem .625rem 2.5rem; border:1px solid #e5e7eb; border-radius:.75rem; font-size:.8rem; outline:none; }
.search-input:focus { border-color:#93c5fd; }
.skel-list  { display:flex; flex-direction:column; gap:.375rem; }
.skel-row   { height:2.75rem; background:#f9fafb; border-radius:.75rem; animation:shimmer 1.5s ease-in-out infinite; animation-delay:calc(var(--i,0)*60ms); }
.empty-list { display:flex; flex-direction:column; align-items:center; gap:.375rem; padding:2rem 1rem; border:2px dashed #f3f4f6; border-radius:.875rem; text-align:center; }
.empty-list p { font-size:.78rem; color:#9ca3af; margin:0; }
.check-list { display:flex; flex-direction:column; gap:.25rem; max-height:16rem; overflow-y:auto; }
.check-item { display:flex; align-items:center; gap:.75rem; padding:.625rem .875rem; border:1.5px solid #f3f4f6; border-radius:.75rem; cursor:pointer; transition:all .13s; }
.check-item--on { border-color:#bfdbfe; background:#eff6ff; }
.check-item:hover { border-color:#e5e7eb; }
.check-box  { width:1.25rem; height:1.25rem; border-radius:.375rem; border:2px solid #d1d5db; display:flex; align-items:center; justify-content:center; flex-shrink:0; transition:all .13s; }
.check-box--on { border-color:#3b82f6; background:#3b82f6; }
.check-label { font-size:.8rem; font-weight:600; color:#374151; }
.sel-summary { display:flex; align-items:center; gap:.375rem; font-size:.72rem; font-weight:600; color:#059669; padding:.5rem .875rem; background:#f0fdf4; border-radius:.625rem; }

/* Quotas */
.quota-list { display:flex; flex-direction:column; gap:.25rem; max-height:18rem; overflow-y:auto; }
.quota-row  { display:flex; align-items:center; justify-content:space-between; padding:.5rem .875rem; background:#f9fafb; border-radius:.75rem; }
.quota-name { font-size:.8rem; font-weight:600; color:#374151; flex:1; min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.quota-ctrl { display:flex; align-items:center; gap:.25rem; flex-shrink:0; }
.quota-btn  { width:1.75rem; height:1.75rem; border-radius:.5rem; border:1px solid #e5e7eb; background:white; font-size:.875rem; font-weight:700; cursor:pointer; display:flex; align-items:center; justify-content:center; transition:all .13s; }
.quota-btn:hover { background:#f3f4f6; }
.quota-input { width:2.5rem; text-align:center; border:1px solid #e5e7eb; border-radius:.5rem; padding:.25rem; font-size:.8rem; font-weight:700; color:#111827; outline:none; }
.quota-input:focus { border-color:#93c5fd; }
.quota-input::-webkit-inner-spin-button, .quota-input::-webkit-outer-spin-button { -webkit-appearance:none; }
.quota-total { display:flex; align-items:center; justify-content:space-between; padding:.625rem .875rem; background:#f0f9ff; border:1px solid #bae6fd; border-radius:.75rem; font-size:.78rem; font-weight:700; color:#0369a1; }
.quota-total-val { font-size:1.25rem; font-weight:800; color:#111827; }

/* Assign form */
.assign-form { display:flex; flex-direction:column; gap:.75rem; background:#f8fafc; border:1px solid #f1f5f9; border-radius:1rem; padding:1rem; }
.assign-form-row { display:grid; grid-template-columns:1fr 1fr 1fr; gap:.625rem; }
@media(max-width:640px) { .assign-form-row { grid-template-columns:1fr; } }
.sel-wrap  { position:relative; }
.sel-icon  { position:absolute; left:.75rem; top:50%; transform:translateY(-50%); width:.875rem; height:.875rem; color:#94a3b8; pointer-events:none; z-index:1; }
.sel-spin  { position:absolute; right:.75rem; top:50%; transform:translateY(-50%); width:.875rem; height:.875rem; color:#94a3b8; pointer-events:none; }
.sel {
  width:100%; padding:.6rem .75rem .6rem 2.25rem;
  border:1.5px solid #e2e8f0; border-radius:.75rem;
  font-size:.8rem; color:#111827; outline:none;
  background:white; appearance:none;
  transition:border-color .15s, box-shadow .15s;
  cursor:pointer;
}
.sel:focus { border-color:#6366f1; box-shadow:0 0 0 3px #eef2ff; }
.sel:disabled { background:#f8fafc; color:#94a3b8; cursor:not-allowed; border-color:#f1f5f9; }
.sel:not(:disabled):hover { border-color:#c7d2fe; }
.btn-add-assign {
  width:100%; padding:.65rem; background:#111827; color:white; border:none; border-radius:.75rem;
  font-size:.8rem; font-weight:700; cursor:pointer; display:flex; align-items:center;
  justify-content:center; gap:.4rem; transition:all .13s;
}
.btn-add-assign:hover:not(:disabled) { background:#1f2937; transform:translateY(-1px); }
.btn-add-assign:active:not(:disabled) { transform:scale(.98); }
.btn-add-assign:disabled { opacity:.35; cursor:not-allowed; background:#94a3b8; }

/* Assign list */
.assign-list { display:flex; flex-direction:column; gap:.375rem; max-height:12rem; overflow-y:auto; }
.assign-item { display:flex; align-items:center; justify-content:space-between; gap:.5rem; padding:.5rem .75rem; background:#f9fafb; border-radius:.625rem; }
.assign-badges { display:flex; align-items:center; gap:.375rem; flex-wrap:wrap; flex:1; min-width:0; }
.badge { display:inline-flex; align-items:center; padding:.2rem .5rem; border-radius:9999px; font-size:.68rem; font-weight:600; }
.badge--prof  { background:#ede9fe; color:#5b21b6; }
.badge--turma { background:#dbeafe; color:#1d4ed8; }
.badge--disc  { background:#d1fae5; color:#065f46; }
.assign-arr  { font-size:.7rem; color:#d1d5db; }
.assign-dot  { font-size:.7rem; color:#d1d5db; }
.del-assign  { width:1.5rem; height:1.5rem; border-radius:.375rem; border:none; background:none; cursor:pointer; color:#d1d5db; display:flex; align-items:center; justify-content:center; flex-shrink:0; transition:all .13s; }
.del-assign:hover { color:#ef4444; background:#fef2f2; }

/* Review */
.review-grid  { display:grid; grid-template-columns:1fr 1fr; gap:.625rem; }
.review-block { background:#f9fafb; border-radius:.75rem; padding:.75rem .875rem; }
.review-label { font-size:.65rem; font-weight:700; text-transform:uppercase; letter-spacing:.08em; color:#9ca3af; margin:0 0 .2rem; }
.review-val   { font-size:.825rem; font-weight:700; color:#111827; margin:0; }
.review-section { display:flex; flex-direction:column; gap:.5rem; }
.review-section-title { display:flex; align-items:center; gap:.4rem; font-size:.72rem; font-weight:700; color:#6b7280; }
.review-tags  { display:flex; flex-wrap:wrap; gap:.375rem; }
.rtag         { display:inline-flex; padding:.25rem .625rem; border-radius:9999px; font-size:.7rem; font-weight:600; }
.rtag--turma  { background:#dbeafe; color:#1d4ed8; }
.review-quotas { display:flex; flex-direction:column; gap:.2rem; }
.review-quota-row { display:flex; align-items:center; justify-content:space-between; padding:.375rem .625rem; background:#f9fafb; border-radius:.5rem; }
.rq-name { font-size:.75rem; color:#374151; }
.rq-val  { font-size:.75rem; font-weight:700; color:#111827; }
.review-assigns { display:flex; flex-direction:column; gap:.2rem; }
.review-assign-row { display:flex; align-items:center; gap:.375rem; padding:.375rem .625rem; background:#f9fafb; border-radius:.5rem; flex-wrap:wrap; }
.ra-prof  { font-size:.72rem; font-weight:600; color:#5b21b6; }
.ra-turma { font-size:.72rem; font-weight:600; color:#1d4ed8; }
.ra-disc  { font-size:.72rem; font-weight:600; color:#065f46; }
.ra-sep   { font-size:.7rem; color:#d1d5db; }

/* Error */
.error-box { display:flex; align-items:center; gap:.625rem; padding:.625rem .875rem; background:#fef2f2; border:1px solid #fecaca; border-radius:.75rem; font-size:.75rem; color:#dc2626; font-weight:500; }

/* Nav */
.step-nav  { display:flex; gap:.5rem; padding-top:.375rem; border-top:1px solid #f9fafb; margin-top:.25rem; }
.btn-back  { display:inline-flex; align-items:center; gap:.375rem; padding:.6rem 1rem; background:white; color:#6b7280; border:1px solid #e5e7eb; border-radius:.75rem; font-size:.8rem; font-weight:700; cursor:pointer; transition:all .13s; text-decoration:none; }
.btn-back:hover { background:#f9fafb; }
.btn-next  { margin-left:auto; display:inline-flex; align-items:center; gap:.375rem; padding:.6rem 1.25rem; background:#111827; color:white; border:none; border-radius:.75rem; font-size:.8rem; font-weight:700; cursor:pointer; transition:background .13s; }
.btn-next:hover { background:#1f2937; }
.btn-finish { margin-left:auto; display:inline-flex; align-items:center; gap:.375rem; padding:.6rem 1.25rem; background:#111827; color:white; border:none; border-radius:.75rem; font-size:.8rem; font-weight:700; cursor:pointer; transition:all .13s; }
.btn-finish:hover:not(:disabled) { background:#1f2937; }
.btn-finish:disabled { opacity:.5; cursor:not-allowed; }

@keyframes shimmer { 0%,100%{opacity:1} 50%{opacity:.45} }
@keyframes spin { to { transform:rotate(360deg); } }
.spin { animation:spin .8s linear infinite; }
.mt-2 { margin-top:.5rem; }
</style>