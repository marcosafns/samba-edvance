<template>
  <div class="page">

    <!-- ── Modal: selecionar turma/disciplina ─────────────────────────────── -->
    <Transition name="pop">
      <div v-if="showClassSelector" class="modal-overlay" @click.self="fecharSeletor">
        <div class="modal-box modal-box--selector">

          <div class="flex items-center gap-3 mb-1">
            <div class="modal-icon-wrap bg-blue-50">
              <Icon name="lucide:book-open" class="w-5 h-5 text-blue-600" />
            </div>
            <div>
              <h3 class="modal-title">Selecionar contexto</h3>
              <p class="modal-sub">Escolha uma ou mais turmas/disciplinas</p>
            </div>
          </div>

          <!-- Tabs de modo -->
          <div class="selector-mode-tabs">
            <button class="mode-tab" :class="selectorMode==='single'?'mode-tab--on':''"
              @click="selectorMode='single'">
              <Icon name="lucide:mouse-pointer-click" class="w-3.5 h-3.5" />
              Editar uma turma
            </button>
            <button class="mode-tab" :class="selectorMode==='multi'?'mode-tab--on':''"
              @click="selectorMode='multi'; selecionadosModal=new Set(turmasSelecionadas.map(a=>a.id))">
              <Icon name="lucide:layers" class="w-3.5 h-3.5" />
              Importar para várias
            </button>
          </div>

          <!-- Hint modo multi -->
          <Transition name="slide-down">
            <div v-if="selectorMode==='multi'" class="selector-hint">
              <Icon name="lucide:info" class="w-3.5 h-3.5 flex-shrink-0 text-blue-400" />
              <span>Selecione as turmas que receberão o mesmo arquivo importado. O CRUD manual usa apenas a turma ativa.</span>
            </div>
          </Transition>

          <!-- Selecionar todas (modo multi) -->
          <div v-if="selectorMode==='multi' && myAssignments.length > 1" class="flex items-center justify-between px-1 mb-1">
            <span class="text-xs text-gray-400 font-semibold">{{ selecionadosModal.size }}/{{ myAssignments.length }} selecionadas</span>
            <div class="flex gap-2">
              <button class="text-xs font-bold text-blue-500 hover:underline"
                @click="selecionadosModal = new Set(myAssignments.map(a=>a.id))">Todas</button>
              <span class="text-gray-200">|</span>
              <button class="text-xs font-bold text-gray-400 hover:underline"
                @click="selecionadosModal = new Set()">Nenhuma</button>
            </div>
          </div>

          <!-- Lista de turmas/disciplinas -->
          <div class="class-options">
            <div v-for="a in myAssignments" :key="a.id"
              class="class-opt"
              :class="[
                selectorMode==='multi'
                  ? selecionadosModal.has(a.id) ? 'class-opt--active' : ''
                  : progressoAtivo?.id===a.id   ? 'class-opt--active' : ''
              ]"
              @click="selectorMode==='single' ? selecionarUnico(a) : toggleModalSel(a.id)">

              <!-- Checkbox / radio visual -->
              <div class="class-opt-check-wrap">
                <template v-if="selectorMode==='multi'">
                  <div class="check-box" :class="selecionadosModal.has(a.id)?'check-box--on':''">
                    <Icon v-if="selecionadosModal.has(a.id)" name="lucide:check" class="w-3 h-3 text-white" />
                  </div>
                </template>
                <template v-else>
                  <div class="radio-dot" :class="progressoAtivo?.id===a.id?'radio-dot--on':''"/>
                </template>
              </div>

              <!-- Avatar disciplina -->
              <div class="class-opt-avatar" :style="avatarStyle(a.discipline_name)">
                {{ a.discipline_name?.[0]?.toUpperCase() }}
              </div>

              <!-- Info -->
              <div class="flex-1 min-w-0">
                <p class="opt-label">{{ a.discipline_name }}</p>
                <p class="opt-sub">{{ a.class_name }}</p>
              </div>

              <!-- Progresso mini -->
              <div class="opt-prog-mini">
                <div class="opt-prog-bar">
                  <div class="opt-prog-fill"
                    :class="calcProgressoAssignment(a)===100?'bg-emerald-400':'bg-blue-400'"
                    :style="`width:${calcProgressoAssignment(a)}%`" />
                </div>
                <span class="opt-prog-text"
                  :class="calcProgressoAssignment(a)===100?'text-emerald-600':'text-gray-400'">
                  {{ a.quota_defined ? a.submitted+'/'+a.quota : a.submitted+' q.' }}
                  <Icon v-if="calcProgressoAssignment(a)===100" name="lucide:check" class="w-2.5 h-2.5 inline" />
                </span>
              </div>
            </div>
          </div>

          <!-- Ações -->
          <div class="modal-actions-row">
            <button class="btn-cancel-sm" @click="fecharSeletor">Cancelar</button>
            <button v-if="selectorMode==='multi'" class="btn-confirm"
              :disabled="selecionadosModal.size===0"
              @click="confirmarMulti">
              <Icon name="lucide:check" class="w-3.5 h-3.5" />
              Confirmar ({{ selecionadosModal.size }} turma{{ selecionadosModal.size!==1?'s':'' }})
            </button>
          </div>
        </div>
      </div>
    </Transition>

    <!-- ── Toast ──────────────────────────────────────────────────────────── -->
    <Transition name="toast">
      <div v-if="toast.show" class="toast" :class="`toast-${toast.type}`">
        <Icon :name="toast.type==='success'?'lucide:check-circle-2':toast.type==='error'?'lucide:alert-circle':'lucide:info'" class="w-4 h-4 flex-shrink-0" />
        {{ toast.message }}
      </div>
    </Transition>

    <!-- ── Header ─────────────────────────────────────────────────────────── -->
    <div class="page-header fade-in" :class="{ ready: mounted }">
      <div class="flex items-center gap-3">
        <NuxtLink to="/dashboard/professor/simulados" class="back-btn">
          <Icon name="lucide:arrow-left" class="w-4 h-4" />
        </NuxtLink>
        <div>
          <div v-if="loadingExam" class="skel-line" />
          <h1 v-else class="page-title">{{ exam?.title }}</h1>
          <div v-if="exam && !loadingExam" class="page-sub-row">
            <span class="page-sub">
              {{ progressoAtivo?.discipline_name ?? '—' }} · {{ progressoAtivo?.class_name ?? '—' }} · A–{{ exam?.options_count===4?'D':'E' }}
            </span>
            <button v-if="myAssignments.length>1" class="btn-trocar" @click="showClassSelector=true">
              <Icon name="lucide:repeat-2" class="w-3 h-3" /> Trocar
            </button>
          </div>
        </div>
      </div>

      <!-- Progresso no header -->
      <div v-if="exam && !loadingExam" class="header-prog">
        <template v-if="myAssignments.length > 1">
          <div v-for="a in myAssignments" :key="a.id"
            class="prog-pill"
            :class="[progressoAtivo?.id===a.id?'prog-pill--active':'', calcProgressoAssignment(a)===100?'prog-pill--done':'']"
            @click="selecionarAssignment(a)">
            <span class="prog-pill-disc">{{ a.discipline_name?.split(' ')[0] }}</span>
            <span class="prog-pill-class">{{ a.class_name }}</span>
            <div class="prog-pill-bar">
              <div class="prog-pill-fill"
                :class="calcProgressoAssignment(a)===100?'bg-emerald-400':'bg-blue-400'"
                :style="`width:${calcProgressoAssignment(a)}%`" />
            </div>
            <span class="prog-pill-txt">{{ a.quota_defined ? a.submitted+'/'+a.quota : a.submitted+' q.' }}</span>
          </div>
        </template>
        <template v-else>
          <div class="header-prog-info">
            <span class="text-xs text-gray-400">Progresso</span>
            <span class="header-prog-count"
              :class="cotaAtingida?'text-emerald-600':cotaExcedida?'text-red-500':'text-gray-900'">
              {{ (progressoAtivo?.submitted??0) }}{{ cotaDefinida ? '/'+progressoAtivo.quota : '' }}
            </span>
            <span v-if="!cotaDefinida" class="text-xs text-amber-500 font-semibold">sem cota</span>
          </div>
          <div class="header-prog-bar">
            <div class="prog-fill" :class="cotaAtingida?'bg-emerald-500':'bg-blue-500'" :style="`width:${progresso}%`" />
          </div>
          <Icon v-if="cotaAtingida" name="lucide:check-circle-2" class="w-5 h-5 text-emerald-500 flex-shrink-0" />
        </template>
      </div>
    </div>

    <!-- ── Turmas selecionadas para importação (badge multi) ──────────────── -->
    <Transition name="slide-down">
      <div v-if="turmasSelecionadas.length > 1" class="multi-banner fade-in" :class="{ ready: mounted }">
        <div class="flex items-center gap-2 flex-wrap flex-1">
          <div class="multi-banner-icon">
            <Icon name="lucide:layers" class="w-4 h-4 text-blue-600" />
          </div>
          <span class="text-sm font-bold text-blue-900">Importação para {{ turmasSelecionadas.length }} turmas:</span>
          <div v-for="a in turmasSelecionadas" :key="a.id" class="multi-tag">
            <span class="multi-tag-disc">{{ a.discipline_name?.split(' ')[0] }}</span>
            <span class="multi-tag-class">{{ a.class_name }}</span>
            <button class="multi-tag-x" @click="removerTurmaSelecionada(a.id)">
              <Icon name="lucide:x" class="w-2.5 h-2.5" />
            </button>
          </div>
        </div>
        <button class="btn-trocar" @click="showClassSelector=true; selectorMode='multi'">
          <Icon name="lucide:edit-2" class="w-3 h-3" /> Editar
        </button>
      </div>
    </Transition>

    <!-- ── Bloqueado / vazio / erro ───────────────────────────────────────── -->
    <div v-if="loadingExam" class="loading-state fade-in" :class="{ ready: mounted }" style="--d:.06s">
      <Icon name="lucide:loader-2" class="w-5 h-5 animate-spin text-gray-400" /><span>Carregando simulado...</span>
    </div>
    <div v-else-if="!exam" class="empty-state fade-in" :class="{ ready: mounted }" style="--d:.06s">
      <Icon name="lucide:file-x" class="w-10 h-10 text-gray-200" /><p>Simulado não encontrado ou sem acesso.</p>
    </div>
    <div v-else-if="exam?.status !== 'collecting'" class="locked-state fade-in" :class="{ ready: mounted }" style="--d:.06s">
      <div class="locked-icon"><Icon name="lucide:lock" class="w-6 h-6 text-blue-400" /></div>
      <p class="locked-title">{{ exam.status==='locked'?'Simulado travado':exam.status==='generated'?'Cadernos gerados':'Simulado publicado' }}</p>
      <p class="locked-sub">Não é mais possível enviar questões.</p>
      <NuxtLink to="/dashboard/professor/resultados" class="btn-primary mt-4">
        <Icon name="lucide:bar-chart-2" class="w-4 h-4" /> Ver resultados
      </NuxtLink>
    </div>

    <template v-else>

      <!-- Banner: cota completa -->
      <Transition name="slide-down">
        <div v-if="cotaAtingida && !enviado" class="completion-banner fade-in" :class="{ ready: mounted }" style="--d:.06s">
          <div class="flex items-center gap-3">
            <div class="w-9 h-9 rounded-xl bg-white/20 flex items-center justify-center flex-shrink-0">
              <Icon name="lucide:check-circle-2" class="w-5 h-5 text-white" />
            </div>
            <div>
              <p class="text-sm font-bold text-white">Todas as questões cadastradas!</p>
              <p class="text-xs text-emerald-100">Cota completa — o coordenador pode prosseguir.</p>
            </div>
          </div>
          <button class="btn-completion" @click="concluirEnvio">
            <Icon name="lucide:send" class="w-4 h-4" /> Concluir
          </button>
        </div>
      </Transition>

      <!-- Banner: enviado -->
      <Transition name="pop">
        <div v-if="enviado" class="sent-banner">
          <Icon name="lucide:check-circle-2" class="w-8 h-8 animate-bounce" />
          <p class="font-bold">Questões enviadas com sucesso!</p>
          <p class="text-sm text-emerald-100">Redirecionando...</p>
        </div>
      </Transition>

      <div class="main-grid fade-in" :class="{ ready: mounted }" style="--d:.08s">

        <!-- ── COLUNA ESQUERDA ── -->
        <div class="left-col">

          <!-- Upload arquivo -->
          <div class="card">
            <div class="card-header">
              <div class="card-title">
                <Icon name="lucide:file-up" class="w-4 h-4 text-blue-500" /> Importar arquivo
              </div>
              <div class="flex items-center gap-2">
                <!-- Indicador de destino do upload -->
                <div v-if="turmasSelecionadas.length > 1" class="upload-dest-badge upload-dest-badge--multi"
                  @click="showClassSelector=true; selectorMode='multi'">
                  <Icon name="lucide:layers" class="w-3 h-3" />
                  {{ turmasSelecionadas.length }} turmas
                  <Icon name="lucide:chevron-down" class="w-3 h-3" />
                </div>
                <div v-else-if="progressoAtivo" class="upload-dest-badge"
                  @click="myAssignments.length>1 && (showClassSelector=true)">
                  <Icon name="lucide:users" class="w-3 h-3" />
                  {{ progressoAtivo.class_name }}
                  <Icon v-if="myAssignments.length>1" name="lucide:chevron-down" class="w-3 h-3" />
                </div>
                <span class="text-xs text-gray-400">.docx · .txt · .pdf</span>
              </div>
            </div>
            <div class="p-4">
              <div class="drop-zone"
                :class="isDragging?'drop--drag':uploadStatus==='success'?'drop--ok':uploadStatus==='error'?'drop--err':uploadStatus==='loading'?'drop--loading':''"
                @dragover.prevent="isDragging=true" @dragleave="isDragging=false" @drop.prevent="handleDrop"
                @click="triggerFileInput">
                <input ref="fileInput" type="file" accept=".docx,.txt,.pdf" class="hidden" @change="handleFileChange" />
                <template v-if="uploadStatus==='idle'">
                  <Icon name="lucide:upload-cloud" class="w-8 h-8 text-gray-300" />
                  <p class="drop-label">Arraste ou clique para enviar</p>
                  <p class="drop-hint">Suporta imagens e fórmulas</p>
                </template>
                <template v-else-if="uploadStatus==='loading'">
                  <svg class="animate-spin w-7 h-7 text-blue-500" fill="none" viewBox="0 0 24 24">
                    <circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" class="opacity-25"/>
                    <path fill="currentColor" d="M4 12a8 8 0 018-8v8z" class="opacity-75"/>
                  </svg>
                  <p class="drop-label text-blue-700">
                    Processando{{ turmasSelecionadas.length>1 ? ` (${uploadTurmaAtual}/${turmasSelecionadas.length})` : '...' }}
                  </p>
                  <p class="drop-hint truncate max-w-full">{{ uploadedFileName }}</p>
                </template>
                <template v-else-if="uploadStatus==='success'">
                  <Icon name="lucide:check-circle-2" class="w-8 h-8 text-emerald-400" />
                  <p class="drop-label text-emerald-700 truncate max-w-full">{{ uploadedFileName }}</p>
                  <p v-if="uploadResultMsg" class="drop-hint text-emerald-600">{{ uploadResultMsg }}</p>
                  <button class="drop-reset" @click.stop="resetUpload">Novo arquivo</button>
                </template>
                <template v-else-if="uploadStatus==='error'">
                  <Icon name="lucide:alert-circle" class="w-8 h-8 text-red-400" />
                  <p class="drop-label text-red-600">Erro ao processar</p>
                  <p class="drop-hint text-red-400 truncate max-w-full">{{ uploadError }}</p>
                  <button class="drop-reset" @click.stop="resetUpload">Tentar novamente</button>
                </template>
              </div>
            </div>
          </div>

          <!-- Formulário questão manual -->
          <div class="card" :class="editandoId!==null?'card--editing':''">
            <div class="card-header" :class="editandoId!==null?'card-header--editing':''">
              <div class="card-title">
                <Icon :name="editandoId!==null?'lucide:pencil':'lucide:plus-circle'" class="w-4 h-4"
                  :class="editandoId!==null?'text-blue-600':'text-gray-500'" />
                {{ editandoId!==null?`Editando questão #${editandoIndex+1}`:'Nova questão' }}
              </div>
              <!-- Destino do CRUD: sempre turma ativa única -->
              <div class="flex items-center gap-2">
                <div v-if="editandoId===null && progressoAtivo" class="crud-dest-badge">
                  <Icon name="lucide:pencil" class="w-3 h-3 text-gray-400" />
                  {{ progressoAtivo.class_name }} · {{ progressoAtivo.discipline_name }}
                </div>
                <button v-if="editandoId!==null" class="cancel-edit" @click="cancelarEdicao">
                  <Icon name="lucide:x" class="w-3.5 h-3.5" /> Cancelar
                </button>
              </div>
            </div>
            <div class="p-4 flex flex-col gap-4">

              <!-- Enunciado -->
              <div class="field">
                <div class="field-label-row">
                  <label class="field-label">Enunciado <span class="req">*</span></label>
                  <div class="toolbar">
                    <button class="toolbar-btn" @click="showLatexHelp=!showLatexHelp" title="Inserir fórmula LaTeX">
                      <span class="math-sym">∑</span> Fórmula
                    </button>
                    <label class="toolbar-btn" title="Imagem no enunciado">
                      <input type="file" accept="image/*" class="hidden" @change="uploadImagem($event,'stem')" />
                      <Icon name="lucide:image" class="w-3.5 h-3.5"
                        :class="uploadingImagem==='stem'?'animate-pulse text-blue-500':''" />
                      {{ uploadingImagem==='stem'?'Enviando…':'Imagem' }}
                    </label>
                  </div>
                </div>
                <textarea ref="stemRef" v-model="novaQuestao.stem" rows="4"
                  placeholder="Digite o enunciado. Use $formula$ para LaTeX inline ou $$formula$$ para bloco."
                  class="field-textarea" :class="editandoId!==null?'bg-blue-50/30':''" />
                <Transition name="slide-down">
                  <div v-if="stemPreview" class="preview-box">
                    <p class="preview-label"><Icon name="lucide:eye" class="w-3 h-3" /> Preview</p>
                    <div class="question-content text-sm text-gray-800" v-html="stemPreview" />
                  </div>
                </Transition>
                <div v-if="imagensDoEnunciado.length" class="images-strip">
                  <div v-for="img in imagensDoEnunciado" :key="img.id" class="image-thumb">
                    <img :src="img.url" :alt="`img ${img.id}`" />
                    <button v-if="editandoId!==null" class="img-del" @click="deletarImagem(img.id)">
                      <Icon name="lucide:x" class="w-3 h-3" />
                    </button>
                  </div>
                </div>
                <div v-if="imagensPendentes.filter(i=>i.context==='stem').length" class="images-strip">
                  <div v-for="(img, idx) in imagensPendentes.filter(i=>i.context==='stem')" :key="idx" class="image-thumb image-thumb--pending">
                    <img :src="img.previewUrl" alt="preview" />
                    <button class="img-del" @click="imagensPendentes.splice(imagensPendentes.indexOf(img),1);URL.revokeObjectURL(img.previewUrl)">
                      <Icon name="lucide:x" class="w-3 h-3" />
                    </button>
                    <span class="pending-badge">pendente</span>
                  </div>
                </div>
              </div>

              <!-- Ajuda LaTeX -->
              <Transition name="slide-down">
                <div v-if="showLatexHelp" class="latex-help">
                  <div class="latex-help-header">
                    <span>Clique em um exemplo para inserir</span>
                    <button @click="showLatexHelp=false"><Icon name="lucide:x" class="w-3.5 h-3.5" /></button>
                  </div>
                  <div class="latex-grid">
                    <button v-for="ex in latexExamples" :key="ex.code" class="latex-ex" @click="inserirLatex(ex.code)">
                      <code>{{ ex.code }}</code>
                      <span>{{ ex.label }}</span>
                    </button>
                  </div>
                </div>
              </Transition>

              <!-- Alternativas -->
              <div class="field">
                <label class="field-label">Alternativas <span class="req">*</span></label>
                <div class="opts-list">
                  <div v-for="(_, i) in novaQuestao.options.slice(0, exam?.options_count ?? 4)" :key="i" class="opt-row">
                    <button class="opt-sel"
                      :class="novaQuestao.correct_label===letras[i]?'opt-sel--on':''"
                      @click="novaQuestao.correct_label=letras[i]">
                      {{ letras[i] }}
                    </button>
                    <input v-model="novaQuestao.options[i].text" type="text"
                      :placeholder="`Alternativa ${letras[i]}`"
                      class="field-input"
                      :class="novaQuestao.correct_label===letras[i]?'field-input--correct':''" />
                    <label class="opt-img-btn" :title="`Imagem para ${letras[i]}`">
                      <input type="file" accept="image/*" class="hidden" @change="uploadImagem($event,`option_${letras[i]}`)" />
                      <Icon name="lucide:image" class="w-3 h-3"
                        :class="uploadingImagem===`option_${letras[i]}`?'animate-pulse text-blue-500':'text-gray-300'" />
                    </label>
                  </div>
                </div>
                <p class="field-hint">Clique na letra para marcar o gabarito · use $formula$ para LaTeX</p>
              </div>

              <Transition name="slide-down">
                <div v-if="manualError" class="error-box">
                  <Icon name="lucide:alert-circle" class="w-4 h-4 flex-shrink-0" />{{ manualError }}
                </div>
              </Transition>

              <div v-if="editandoId===null && !cotaDefinida" class="quota-reached-box quota-reached-box--warn">
                <Icon name="lucide:alert-triangle" class="w-4 h-4 flex-shrink-0" />
                O coordenador ainda não definiu a cota desta disciplina. Você pode enviar questões, mas sem limite definido.
              </div>
              <div v-if="editandoId===null && cotaAtingida && cotaDefinida" class="quota-reached-box">
                <Icon name="lucide:check-circle-2" class="w-4 h-4 text-emerald-500 flex-shrink-0" />
                Cota completa — {{ progressoAtivo?.submitted }}/{{ progressoAtivo?.quota }} questões enviadas.
              </div>
              <div v-else-if="editandoId===null && cotaExcedida" class="quota-reached-box quota-reached-box--over">
                <Icon name="lucide:alert-triangle" class="w-4 h-4 flex-shrink-0" />
                Atenção: {{ progressoAtivo?.submitted }} enviadas, cota é {{ progressoAtivo?.quota }}. Remova o excedente.
              </div>

              <button class="btn-submit"
                :class="[!questaoValida||savingManual?'btn-submit--disabled':'', editandoId!==null?'btn-submit--edit':'']"
                :disabled="!questaoValida||savingManual" @click="salvarQuestao">
                <Icon v-if="savingManual" name="lucide:loader-2" class="w-4 h-4 animate-spin" />
                <Icon v-else :name="editandoId!==null?'lucide:check':'lucide:plus'" class="w-4 h-4" />
                {{ savingManual?'Salvando...':editandoId!==null?'Salvar alterações':cotaAtingida?'Cota atingida':'Adicionar questão' }}
              </button>
            </div>
          </div>
        </div>

        <!-- ── COLUNA DIREITA ── -->
        <div class="right-col">
          <div class="list-header">
            <h3 class="list-title">
              Questões <span class="count-badge">{{ questoes.length }}</span>
              <!-- Indicador: questões desta turma/disciplina -->
              <span v-if="progressoAtivo" class="list-context-badge">
                {{ progressoAtivo.class_name }} · {{ progressoAtivo.discipline_name }}
              </span>
            </h3>
            <div class="list-actions">
              <span v-if="cotaDefinida && !cotaAtingida && !cotaExcedida" class="faltam-tag">
                faltam {{ Math.max(0,(progressoAtivo?.quota??0)-(progressoAtivo?.submitted??0)) }}
              </span>
              <span v-if="cotaExcedida" class="faltam-tag faltam-tag--over">
                {{ (progressoAtivo?.submitted??0)-(progressoAtivo?.quota??0) }} a mais
              </span>
              <span v-else-if="cotaAtingida" class="completa-tag">
                <Icon name="lucide:check" class="w-3 h-3" /> Cota completa
              </span>
              <div v-if="questoes.length>0" class="flex items-center gap-1">
                <button v-if="!confirmandoLimpar" class="btn-danger-sm" @click="confirmandoLimpar=true">
                  <Icon name="lucide:trash-2" class="w-3 h-3" /> Excluir todas
                </button>
                <template v-else>
                  <span class="text-xs text-red-600 font-semibold">Confirmar?</span>
                  <button class="btn-danger-sm" @click="excluirTodasQuestoes">Sim</button>
                  <button class="btn-cancel-sm" @click="confirmandoLimpar=false">Não</button>
                </template>
              </div>
            </div>
          </div>

          <div v-if="!questoes.length" class="empty-q">
            <Icon name="lucide:file-question" class="w-8 h-8 text-gray-200" />
            <p>Nenhuma questão ainda</p>
            <p class="text-xs text-gray-300">Use o formulário ou importe um arquivo</p>
          </div>

          <TransitionGroup name="list-item" tag="div" class="q-list">
            <div v-for="(q, i) in questoes" :key="q.id"
              class="q-card group" :class="editandoId===q.id?'q-card--editing':''">
              <div class="q-card-header">
                <span class="q-num" :class="editandoId===q.id?'q-num--editing':''">{{ i+1 }}</span>
                <span v-if="q.has_images||q.images?.length" class="img-tag">
                  <Icon name="lucide:image" class="w-2.5 h-2.5" /> imagem
                </span>
                <span v-if="q.source&&q.source!=='manual'" class="source-tag">{{ q.source }}</span>
                <div class="q-actions">
                  <button class="q-action" :class="editandoId===q.id?'q-action--on':''" @click="editarQuestao(q)">
                    <Icon name="lucide:pencil" class="w-3.5 h-3.5" />
                  </button>
                  <button class="q-action" :class="confirmandoDelecaoId===q.id?'q-action--del-on':''" @click="clicarRemover(q.id)">
                    <Icon name="lucide:trash-2" class="w-3.5 h-3.5" />
                  </button>
                  <button v-if="confirmandoDelecaoId===q.id" class="q-action" @click.stop="confirmandoDelecaoId=null">
                    <Icon name="lucide:x" class="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
              <Transition name="slide-down">
                <div v-if="confirmandoDelecaoId===q.id" class="del-confirm">
                  <span>Remover esta questão?</span>
                  <button class="del-yes" @click="removerQuestao(q.id)">Remover</button>
                  <button class="del-no" @click="confirmandoDelecaoId=null">Cancelar</button>
                </div>
              </Transition>
              <div class="q-stem question-content" v-html="renderStem(q.stem, q.images??[])" />
              <div class="q-opts">
                <div v-for="opt in q.options" :key="opt.label"
                  class="q-opt" :class="q.correct_label===opt.label?'q-opt--correct':''">
                  <span class="opt-letter" :class="q.correct_label===opt.label?'opt-letter--correct':''">{{ opt.label }}</span>
                  <div class="question-content flex-1 min-w-0" v-html="renderOption(opt.text, opt.label, q.images??[])" />
                  <Icon v-if="q.correct_label===opt.label" name="lucide:check" class="w-3 h-3 text-emerald-500 flex-shrink-0 mt-0.5" />
                </div>
              </div>
            </div>
          </TransitionGroup>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
definePageMeta({ layout: 'dashboard' })
useHead({ link: [{ rel:'stylesheet', href:'https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.css' }] })

const route   = useRoute()
const { get, post, patch, delete: deleteReq, upload } = useApi()
const { renderStem, renderOption } = useQuestionRenderer()
const examId = Number(route.params.id)
const letras = ['A','B','C','D','E']
const mounted = ref(false)

const exam             = ref<any>(null)
const questoes         = ref<any[]>([])
const loadingExam      = ref(true)
const myAssignments    = ref<any[]>([])
const progressoAtivo   = ref<any>(null)
const showClassSelector  = ref(false)
const selectorMode       = ref<'single'|'multi'>('single')
const selecionadosModal  = ref<Set<number>>(new Set())
// Turmas ativas para importação (pode ser múltiplas)
const turmasSelecionadas = ref<any[]>([])

// Upload
const fileInput        = ref<HTMLInputElement|null>(null)
const uploadStatus     = ref<'idle'|'loading'|'success'|'error'>('idle')
const uploadedFileName = ref('')
const uploadError      = ref('')
const uploadResultMsg  = ref('')
const uploadTurmaAtual = ref(0)
const isDragging       = ref(false)

// Form / estado
const savingManual     = ref(false)
const manualError      = ref('')
const editandoId       = ref<number|null>(null)
const enviado          = ref(false)
const confirmandoDelecaoId = ref<number|null>(null)
const confirmandoLimpar    = ref(false)
const toast = reactive({show:false,message:'',type:'success' as 'success'|'error'|'info'})
let toastTimer: any = null

// Imagens
const uploadingImagem  = ref<string|null>(null)
const imagensEditando  = ref<any[]>([])
const imagensPendentes = ref<{file:File, context:string, previewUrl:string}[]>([])

// LaTeX
const showLatexHelp = ref(false)
const stemRef       = ref<HTMLTextAreaElement|null>(null)
const latexExamples = [
  { code:'$x^2$',               label:'Potência'       },
  { code:'$\\sqrt{x}$',         label:'Raiz'           },
  { code:'$\\frac{a}{b}$',      label:'Fração'         },
  { code:'$\\pi$',              label:'Pi (π)'         },
  { code:'$\\alpha$',           label:'Alfa (α)'       },
  { code:'$\\theta$',           label:'Teta (θ)'       },
  { code:'$\\sum_{i=1}^{n}$',   label:'Somatório'      },
  { code:'$\\int_{a}^{b}$',     label:'Integral'       },
  { code:'$$E=mc^2$$',          label:'Bloco centrado' },
  { code:'$\\vec{v}$',          label:'Vetor'          },
  { code:'$\\infty$',           label:'Infinito'       },
  { code:'$\\neq$',             label:'Diferente (≠)'  },
  { code:'$\\leq$',             label:'Menor/igual (≤)'},
  { code:'$\\geq$',             label:'Maior/igual (≥)'},
  { code:'$\\Delta$',           label:'Delta (Δ)'      },
  { code:'$\\cdot$',            label:'Ponto (·)'      },
]

// ── Computed ───────────────────────────────────────────────────────────────
const progressInfo = computed(() => progressoAtivo.value)

const imagensDoEnunciado = computed(() =>
  editandoId.value!==null
    ? imagensEditando.value.filter(i=>i.context==='stem')
    : imagensPendentes.value.filter(i=>i.context==='stem').map(i=>({id:'p_'+i.previewUrl, url:i.previewUrl, context:'stem'}))
)

const editandoIndex = computed(()=>questoes.value.findIndex(q=>q.id===editandoId.value))
const novaQuestao   = reactive({stem:'',options:letras.map(l=>({label:l,text:''})),correct_label:'A'})

const stemPreview = ref('')
let previewTimer: any = null
watch(()=>novaQuestao.stem, val=>{
  if (previewTimer) clearTimeout(previewTimer)
  if (!val.trim()||!val.includes('$')){stemPreview.value='';return}
  previewTimer=setTimeout(()=>{stemPreview.value=renderStem(val,[])},400)
})

const progresso = computed(()=>{
  if (!progressoAtivo.value) return 0
  const quota=progressoAtivo.value.quota??0; const submitted=progressoAtivo.value.submitted??0
  if (quota > 0) return Math.min(100, Math.round(submitted/quota*100))
  return 0
})

const cotaDefinida = computed(()=>{
  const a=progressoAtivo.value; if (!a) return false
  if (typeof a.quota_defined==='boolean') return a.quota_defined
  return (a.quota??0) > 0
})

const cotaAtingida = computed(()=>{
  if (!cotaDefinida.value) return false
  const quota=progressoAtivo.value?.quota??0; const submitted=progressoAtivo.value?.submitted??0
  return quota>0 && submitted>=quota
})

const cotaExcedida = computed(()=>{
  if (!cotaDefinida.value) return false
  const quota=progressoAtivo.value?.quota??0; const submitted=progressoAtivo.value?.submitted??0
  return quota>0 && submitted>quota
})

const podeEnviarMais = computed(()=>{
  if (!cotaDefinida.value) return true
  return (progressoAtivo.value?.submitted??0) < (progressoAtivo.value?.quota??0)
})

function calcProgressoAssignment(a: any) {
  const quota=a.quota??0; const submitted=a.submitted??0
  if (quota>0) return Math.min(100, Math.round(submitted/quota*100))
  return 0
}

const questaoValida = computed(()=>{
  const count=exam.value?.options_count??4
  const formOk=novaQuestao.stem.trim()!==''&&novaQuestao.options.slice(0,count).every(o=>o.text.trim()!=='')
  if (editandoId.value!==null) return formOk
  return formOk && podeEnviarMais.value
})

// ── Helpers ────────────────────────────────────────────────────────────────
const AVATAR_COLORS = ['#3b82f6','#8b5cf6','#10b981','#f59e0b','#ef4444','#06b6d4','#ec4899']
function avatarStyle(name: string) {
  let h=0; for (const c of (name??'')) h=(h*31+c.charCodeAt(0))&0xffff
  const cor=AVATAR_COLORS[h%AVATAR_COLORS.length]
  return `background:${cor}18;color:${cor};width:2rem;height:2rem;border-radius:9999px;display:flex;align-items:center;justify-content:center;font-size:.72rem;font-weight:700;flex-shrink:0`
}

function showToast(message: string, type: 'success'|'error'|'info'='success') {
  if (toastTimer) clearTimeout(toastTimer)
  toast.message=message; toast.type=type; toast.show=true
  toastTimer=setTimeout(()=>{toast.show=false},3500)
}

function normalizeQuestion(q: any) { return {...q,images:q.images??[]} }

// ── Seleção de turmas ──────────────────────────────────────────────────────
function selecionarUnico(a: any) {
  progressoAtivo.value = { ...a }
  selecionadosModal.value = new Set([a.id])
  turmasSelecionadas.value = [a]
  showClassSelector.value = false
}

function selecionarAssignment(a: any) { selecionarUnico(a) }

function fecharSeletor() { showClassSelector.value = false }

function toggleModalSel(id: number) {
  const s = new Set(selecionadosModal.value)
  s.has(id) ? s.delete(id) : s.add(id)
  selecionadosModal.value = s
}

function confirmarMulti() {
  turmasSelecionadas.value = myAssignments.value.filter(a => selecionadosModal.value.has(a.id))
  if (turmasSelecionadas.value.length > 0)
    progressoAtivo.value = { ...turmasSelecionadas.value[0] }
  showClassSelector.value = false
}

function removerTurmaSelecionada(id: number) {
  turmasSelecionadas.value = turmasSelecionadas.value.filter(a => a.id !== id)
  selecionadosModal.value = new Set(turmasSelecionadas.value.map(a => a.id))
  if (turmasSelecionadas.value.length > 0 && progressoAtivo.value?.id === id)
    progressoAtivo.value = { ...turmasSelecionadas.value[0] }
}

// ── LaTeX ──────────────────────────────────────────────────────────────────
function inserirLatex(code: string) {
  const ta=stemRef.value
  if (!ta) { novaQuestao.stem+=code; showLatexHelp.value=false; return }
  const s=ta.selectionStart??novaQuestao.stem.length
  const e=ta.selectionEnd??novaQuestao.stem.length
  novaQuestao.stem=novaQuestao.stem.slice(0,s)+code+novaQuestao.stem.slice(e)
  nextTick(()=>{ ta.focus(); ta.setSelectionRange(s+code.length,s+code.length) })
  showLatexHelp.value=false
}

// ── Upload imagem ──────────────────────────────────────────────────────────
async function uploadImagem(event: Event, context: string) {
  const file=(event.target as HTMLInputElement).files?.[0]; if (!file) return
  if (editandoId.value===null) {
    const previewUrl=URL.createObjectURL(file)
    imagensPendentes.value.push({file,context,previewUrl})
    showToast('Imagem adicionada — será enviada ao salvar.','info')
    ;(event.target as HTMLInputElement).value=''; return
  }
  uploadingImagem.value=context
  try {
    const fd=new FormData(); fd.append('file',file); fd.append('context',context)
    const img=await upload<any>(`/exams/${examId}/questions/${editandoId.value}/images`,fd)
    imagensEditando.value.push(img)
    const idx=questoes.value.findIndex(q=>q.id===editandoId.value)
    if (idx!==-1) questoes.value[idx]={...questoes.value[idx],has_images:true,images:[...(questoes.value[idx].images??[]),img]}
    showToast('Imagem adicionada!')
  } catch(e:any){showToast(e.message??'Erro ao enviar imagem.','error')}
  finally { uploadingImagem.value=null; (event.target as HTMLInputElement).value='' }
}

async function deletarImagem(imgId: number) {
  if (!editandoId.value) return
  try {
    await deleteReq(`/exams/${examId}/questions/${editandoId.value}/images/${imgId}`)
    imagensEditando.value=imagensEditando.value.filter(i=>i.id!==imgId)
    const idx=questoes.value.findIndex(q=>q.id===editandoId.value)
    if (idx!==-1) { const imgs=(questoes.value[idx].images??[]).filter((i:any)=>i.id!==imgId); questoes.value[idx]={...questoes.value[idx],images:imgs,has_images:imgs.length>0} }
  } catch(e:any){showToast(e.message??'Erro ao remover imagem.','error')}
}

// ── Mount ──────────────────────────────────────────────────────────────────
onMounted(async ()=>{
  await nextTick(); setTimeout(()=>{mounted.value=true},30)
  loadingExam.value=true
  try {
    const [examData,questoesData,myAssignmentData]=await Promise.all([
      get<any>(`/exams/${examId}`),
      get<any[]>(`/exams/${examId}/questions`),
      get<any>(`/exams/${examId}/my-assignment`).catch(()=>null),
    ])
    exam.value=examData
    questoes.value=(questoesData??[]).map(normalizeQuestion)

    if (myAssignmentData) {
      myAssignments.value = myAssignmentData.assignments ?? [myAssignmentData]
      if (myAssignments.value.length===1) {
        progressoAtivo.value={...myAssignments.value[0]}
        turmasSelecionadas.value=[myAssignments.value[0]]
        selecionadosModal.value=new Set([myAssignments.value[0].id])
      } else {
        progressoAtivo.value={...myAssignments.value[0]}
        turmasSelecionadas.value=[myAssignments.value[0]]
        selecionadosModal.value=new Set([myAssignments.value[0].id])
        showClassSelector.value=true
      }
    } else {
      progressoAtivo.value={submitted:questoes.value.length,quota:0,class_id:null,discipline_id:null,class_name:null,discipline_name:null}
    }
  } catch { exam.value=null } finally { loadingExam.value=false }
})

// ── Upload arquivo ─────────────────────────────────────────────────────────
function triggerFileInput(){if(uploadStatus.value==='loading')return;fileInput.value?.click()}
function handleDrop(e: DragEvent){isDragging.value=false;const f=e.dataTransfer?.files[0];if(f)processFile(f)}
function handleFileChange(e: Event){const f=(e.target as HTMLInputElement).files?.[0];if(f)processFile(f)}

async function processFile(file: File){
  const allowed=['.docx','.txt','.pdf']
  const ext='.'+file.name.split('.').pop()?.toLowerCase()
  if (!allowed.includes(ext)){uploadStatus.value='error';uploadError.value='Formato não suportado. Use .docx, .txt ou .pdf';return}
  uploadedFileName.value=file.name; uploadStatus.value='loading'; uploadError.value=''; uploadResultMsg.value=''

  const alvos = turmasSelecionadas.value.length > 0
    ? turmasSelecionadas.value
    : progressoAtivo.value ? [progressoAtivo.value] : []

  if (!alvos.length){uploadStatus.value='error';uploadError.value='Selecione ao menos uma turma.';return}

  uploadTurmaAtual.value=0
  const erros: string[]=[]
  for (const alvo of alvos) {
    uploadTurmaAtual.value++
    const fd=new FormData(); fd.append('file',file)
    fd.append('class_id',String(alvo.class_id??0))
    fd.append('discipline_id',String(alvo.discipline_id??0))
    try {
      await upload<any>(`/exams/${examId}/questions/upload`,fd)
    } catch(e:any){
      erros.push(`${alvo.class_name} (${alvo.discipline_name}): ${e?.data?.detail??e.message??'Erro'}`)
    }
  }

  if (erros.length===0) {
    uploadStatus.value='success'
    uploadResultMsg.value = alvos.length>1
      ? `Importado para ${alvos.length} turmas com sucesso!`
      : 'Importado com sucesso!'
    showToast(uploadResultMsg.value)
  } else {
    uploadStatus.value='error'
    uploadError.value=erros.join(' | ')
    showToast(uploadError.value,'error')
  }

  try {
    questoes.value=(await get<any[]>(`/exams/${examId}/questions`)).map(normalizeQuestion)
    await recarregarProgresso()
  } catch {}
}

function resetUpload(){
  uploadStatus.value='idle'; uploadedFileName.value=''; uploadError.value=''; uploadResultMsg.value=''
  if (fileInput.value) fileInput.value.value=''
}

// ── CRUD questões ──────────────────────────────────────────────────────────
async function salvarQuestao(){
  manualError.value=''; savingManual.value=true
  const count=exam.value?.options_count??4
  const payload={
    stem:novaQuestao.stem.trim(),
    options:novaQuestao.options.slice(0,count).map(o=>({label:o.label,text:o.text.trim()})),
    correct_label:novaQuestao.correct_label||undefined,
    discipline_id:progressoAtivo.value?.discipline_id,
    class_id:progressoAtivo.value?.class_id,
  }
  try{
    if (editandoId.value!==null){
      await patch<any>(`/exams/${examId}/questions/${editandoId.value}`,payload)
      editandoId.value=null; imagensEditando.value=[]
      showToast('Questão atualizada!')
    } else {
      const created=await post<any>(`/exams/${examId}/questions`,payload)
      if (imagensPendentes.value.length>0){
        for (const item of imagensPendentes.value){
          const fd=new FormData(); fd.append('file',item.file); fd.append('context',item.context)
          await upload<any>(`/exams/${examId}/questions/${created.id}/images`,fd).catch(()=>{})
        }
        imagensPendentes.value=[]
      }
      showToast('Questão adicionada!')
    }
    resetForm()
    questoes.value=(await get<any[]>(`/exams/${examId}/questions`)).map(normalizeQuestion)
    await recarregarProgresso()
  }catch(e:any){manualError.value=e?.data?.detail??e.message??'Erro ao salvar questão.';showToast(manualError.value,'error')}
  finally{savingManual.value=false}
}

function editarQuestao(q: any){
  editandoId.value=q.id
  novaQuestao.stem=q.stem
  novaQuestao.correct_label=q.correct_label??'A'
  novaQuestao.options=letras.map(l=>({label:l,text:q.options.find((o:any)=>o.label===l)?.text??''}))
  imagensEditando.value=[...(q.images??[])]
  manualError.value=''
  window.scrollTo({top:0,behavior:'smooth'})
}

function cancelarEdicao(){editandoId.value=null;imagensEditando.value=[];resetForm()}

function clicarRemover(id: number){
  if(confirmandoDelecaoId.value===id)removerQuestao(id)
  else{confirmandoDelecaoId.value=id;setTimeout(()=>{if(confirmandoDelecaoId.value===id)confirmandoDelecaoId.value=null},3000)}
}

async function removerQuestao(id: number){
  confirmandoDelecaoId.value=null
  try{
    await deleteReq(`/exams/${examId}/questions/${id}`)
    questoes.value=questoes.value.filter(q=>q.id!==id)
    if(editandoId.value===id)cancelarEdicao()
    await recarregarProgresso(); showToast('Questão removida.')
  }catch(e:any){showToast(e.message??'Erro ao remover.','error')}
}

async function excluirTodasQuestoes(){
  confirmandoLimpar.value=false; let removidas=0
  for(const id of questoes.value.map((q:any)=>q.id)){
    try{await deleteReq(`/exams/${examId}/questions/${id}`);questoes.value=questoes.value.filter((q:any)=>q.id!==id);removidas++}catch{}
  }
  await recarregarProgresso(); showToast(`${removidas} questão(ões) removida(s).`)
}

function resetForm(){
  novaQuestao.stem=''; novaQuestao.options=letras.map(l=>({label:l,text:''})); novaQuestao.correct_label='A'
  manualError.value=''; stemPreview.value=''; showLatexHelp.value=false
  imagensPendentes.value.forEach(i=>URL.revokeObjectURL(i.previewUrl))
  imagensPendentes.value=[]
}

function concluirEnvio(){enviado.value=true;setTimeout(()=>navigateTo('/dashboard/professor'),1800)}

async function recarregarProgresso(){
  try{
    const updated=await get<any>(`/exams/${examId}/my-assignment`).catch(()=>null)
    if (updated){
      const updatedList=updated.assignments??[updated]
      myAssignments.value=updatedList
      if (progressoAtivo.value){
        const fresh=updatedList.find((a:any)=>a.discipline_id===progressoAtivo.value.discipline_id&&a.class_id===progressoAtivo.value.class_id)
        if (fresh) progressoAtivo.value={...fresh}
      }
    }
  }catch{}
}
</script>

<style scoped>
.page{display:flex;flex-direction:column;gap:1.25rem;padding-bottom:2rem;max-width:80rem;margin:0 auto}
.fade-in{opacity:0;transform:translateY(10px);transition:opacity .35s ease var(--d,.0s),transform .35s ease var(--d,.0s)}
.fade-in.ready{opacity:1;transform:translateY(0)}
.page-header{display:flex;align-items:flex-start;justify-content:space-between;gap:1rem;flex-wrap:wrap}
.page-title{font-size:1.35rem;font-weight:800;color:#111827;margin:0 0 .2rem}
.page-sub{font-size:.8rem;color:#9ca3af;margin:0}
.back-btn{width:2rem;height:2rem;border-radius:.625rem;display:flex;align-items:center;justify-content:center;background:white;border:1px solid #e5e7eb;color:#6b7280;cursor:pointer;text-decoration:none;flex-shrink:0}
.back-btn:hover{background:#f9fafb}
.skel-line{display:inline-block;width:14rem;height:1.25rem;background:#f3f4f6;border-radius:.375rem;animation:shimmer 1.5s infinite}
.header-prog{display:flex;align-items:center;gap:.75rem;flex-shrink:0;flex-wrap:wrap}
.header-prog-info{text-align:right}
.header-prog-count{display:block;font-size:.875rem;font-weight:800;line-height:1}
.header-prog-bar{width:8rem;height:.5rem;background:#f3f4f6;border-radius:9999px;overflow:hidden}
.prog-fill{height:100%;border-radius:9999px;transition:width .6s ease}
/* Multi-selection banner */
.multi-banner{display:flex;align-items:center;gap:.75rem;padding:.75rem 1rem;background:#eff6ff;border:1.5px solid #bfdbfe;border-radius:.875rem;flex-wrap:wrap}
.multi-banner-icon{width:2rem;height:2rem;border-radius:.5rem;background:white;border:1px solid #bfdbfe;display:flex;align-items:center;justify-content:center;flex-shrink:0}
.multi-tag{display:inline-flex;align-items:center;gap:.25rem;padding:.2rem .5rem .2rem .625rem;background:white;border:1px solid #93c5fd;border-radius:9999px;font-size:.72rem;font-weight:700}
.multi-tag-disc{color:#1e40af}
.multi-tag-class{color:#3b82f6}
.multi-tag-x{width:1rem;height:1rem;border-radius:9999px;background:#dbeafe;border:none;cursor:pointer;display:flex;align-items:center;justify-content:center;color:#3b82f6;margin-left:.1rem;transition:background .13s}
.multi-tag-x:hover{background:#bfdbfe}
/* Upload destination badge */
.upload-dest-badge{display:inline-flex;align-items:center;gap:.3rem;font-size:.7rem;font-weight:700;color:#374151;background:#f3f4f6;border:1px solid #e5e7eb;border-radius:9999px;padding:.2rem .625rem;cursor:pointer;transition:all .13s}
.upload-dest-badge:hover{background:#e5e7eb}
.upload-dest-badge--multi{background:#eff6ff;border-color:#93c5fd;color:#1e40af}
.upload-dest-badge--multi:hover{background:#dbeafe}
/* CRUD destination badge */
.crud-dest-badge{font-size:.68rem;font-weight:600;color:#9ca3af;padding:.15rem .5rem;background:#f9fafb;border:1px solid #f3f4f6;border-radius:.5rem}
/* Context badge na lista */
.list-context-badge{font-size:.65rem;font-weight:600;color:#6b7280;padding:.1rem .4rem;background:#f3f4f6;border-radius:9999px}
/* Progress pills */
.prog-pill{display:flex;align-items:center;gap:.375rem;padding:.375rem .625rem;border-radius:.625rem;cursor:pointer;border:1.5px solid #f3f4f6;background:white;transition:all .13s;flex-shrink:0}
.prog-pill:hover{border-color:#e5e7eb}
.prog-pill--active{border-color:#bfdbfe;background:#eff6ff}
.prog-pill--done{border-color:#bbf7d0;background:#f0fdf4}
.prog-pill-disc{font-size:.65rem;font-weight:700;color:#374151;white-space:nowrap;max-width:4rem;overflow:hidden;text-overflow:ellipsis}
.prog-pill-class{font-size:.6rem;color:#9ca3af;white-space:nowrap;flex-shrink:0}
.prog-pill-bar{width:3rem;height:.25rem;background:#f3f4f6;border-radius:9999px;overflow:hidden;flex-shrink:0}
.prog-pill-fill{height:100%;border-radius:9999px;transition:width .5s ease}
.prog-pill-txt{font-size:.62rem;font-weight:700;color:#9ca3af;white-space:nowrap;flex-shrink:0}
/* States */
.loading-state{display:flex;align-items:center;gap:.75rem;justify-content:center;padding:4rem;color:#9ca3af;font-size:.875rem}
.empty-state{display:flex;flex-direction:column;align-items:center;gap:.5rem;padding:4rem 1rem;background:white;border:2px dashed #f3f4f6;border-radius:1rem}
.empty-state p{font-size:.8rem;color:#9ca3af;margin:0}
.locked-state{display:flex;flex-direction:column;align-items:center;gap:.5rem;padding:3.5rem 1rem;background:white;border:1px solid #f3f4f6;border-radius:1rem;text-align:center}
.locked-icon{width:3rem;height:3rem;border-radius:.875rem;background:#eff6ff;display:flex;align-items:center;justify-content:center}
.locked-title{font-size:.875rem;font-weight:700;color:#374151;margin:.5rem 0 0}
.locked-sub{font-size:.78rem;color:#9ca3af;margin:0}
.completion-banner{display:flex;align-items:center;justify-content:space-between;gap:1rem;padding:1rem 1.25rem;background:linear-gradient(135deg,#10b981,#059669);border-radius:1rem;flex-wrap:wrap}
.btn-completion{display:inline-flex;align-items:center;gap:.4rem;padding:.5rem 1rem;background:white;color:#059669;font-size:.78rem;font-weight:700;border-radius:.75rem;border:none;cursor:pointer}
.sent-banner{background:#059669;border-radius:1rem;padding:2rem;text-align:center;color:white;display:flex;flex-direction:column;align-items:center;gap:.5rem}
.main-grid{display:grid;grid-template-columns:1fr;gap:1rem}
@media(min-width:1024px){.main-grid{grid-template-columns:1fr 1fr;align-items:start}}
.left-col{display:flex;flex-direction:column;gap:.75rem}
.right-col{display:flex;flex-direction:column;gap:.75rem}
@media(min-width:1024px){.left-col{position:sticky;top:1.5rem;max-height:calc(100vh - 3rem);overflow-y:auto}}
.card{background:white;border:1px solid #f3f4f6;border-radius:1rem;overflow:hidden}
.card--editing{border-color:#bfdbfe;box-shadow:0 0 0 3px #eff6ff}
.card-header{display:flex;align-items:center;justify-content:space-between;padding:.875rem 1.25rem;border-bottom:1px solid #f9fafb}
.card-header--editing{background:#f0f9ff;border-bottom-color:#bfdbfe}
.card-title{display:flex;align-items:center;gap:.5rem;font-size:.8rem;font-weight:700;color:#111827}
.cancel-edit{display:inline-flex;align-items:center;gap:.3rem;font-size:.72rem;font-weight:600;color:#6b7280;background:none;border:none;cursor:pointer}
.cancel-edit:hover{color:#374151}
.drop-zone{border:2px dashed #e5e7eb;border-radius:.875rem;padding:1.5rem 1rem;display:flex;flex-direction:column;align-items:center;gap:.4rem;cursor:pointer;text-align:center;transition:all .15s}
.drop-zone:hover,.drop--drag{border-color:#60a5fa;background:#eff6ff}
.drop--ok{border-color:#34d399;background:#f0fdf4}
.drop--err{border-color:#f87171;background:#fef2f2}
.drop--loading{border-color:#60a5fa;background:#eff6ff;pointer-events:none}
.drop-label{font-size:.8rem;font-weight:600}
.drop-hint{font-size:.7rem;color:#9ca3af}
.drop-reset{font-size:.7rem;font-weight:600;color:#3b82f6;text-decoration:underline;background:none;border:none;cursor:pointer}
.field{display:flex;flex-direction:column;gap:.375rem}
.field-label{font-size:.68rem;font-weight:700;text-transform:uppercase;letter-spacing:.08em;color:#6b7280}
.field-label-row{display:flex;align-items:center;justify-content:space-between;gap:.5rem}
.req{color:#f87171}
.field-textarea{padding:.625rem .875rem;border:1px solid #e5e7eb;border-radius:.75rem;font-size:.8rem;outline:none;resize:vertical;line-height:1.6;transition:border-color .15s;width:100%}
.field-textarea:focus{border-color:#93c5fd;box-shadow:0 0 0 3px #eff6ff}
.field-input{flex:1;padding:.5rem .75rem;border:1px solid #e5e7eb;border-radius:.625rem;font-size:.8rem;outline:none;transition:border-color .15s}
.field-input:focus{border-color:#93c5fd}
.field-input--correct{border-color:#6ee7b7;background:#f0fdf4}
.field-hint{font-size:.68rem;color:#9ca3af}
.preview-box{padding:.75rem;background:#f9fafb;border:1px solid #f3f4f6;border-radius:.75rem}
.preview-label{font-size:.65rem;font-weight:700;text-transform:uppercase;letter-spacing:.08em;color:#9ca3af;display:flex;align-items:center;gap:.25rem;margin-bottom:.5rem}
.toolbar{display:flex;align-items:center;gap:.375rem;flex-shrink:0}
.toolbar-btn{display:inline-flex;align-items:center;gap:.3rem;padding:.25rem .625rem;font-size:.68rem;font-weight:600;color:#6b7280;background:#f3f4f6;border:none;border-radius:.5rem;cursor:pointer;transition:all .13s;white-space:nowrap}
.toolbar-btn:hover:not(.toolbar-btn--disabled){background:#e5e7eb;color:#374151}
.math-sym{font-size:.9rem}
.latex-help{background:#f8fafc;border:1px solid #e2e8f0;border-radius:.875rem;padding:.875rem}
.latex-help-header{display:flex;align-items:center;justify-content:space-between;font-size:.72rem;font-weight:700;color:#374151;margin-bottom:.625rem}
.latex-help-header button{background:none;border:none;cursor:pointer;color:#9ca3af}
.latex-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(120px,1fr));gap:.35rem}
.latex-ex{display:flex;flex-direction:column;gap:.2rem;padding:.4rem .5rem;background:white;border:1px solid #e5e7eb;border-radius:.5rem;cursor:pointer;text-align:left;transition:all .13s}
.latex-ex:hover{border-color:#93c5fd;background:#eff6ff}
.latex-ex code{font-size:.68rem;color:#2563eb;font-family:monospace}
.latex-ex span{font-size:.62rem;color:#9ca3af}
.images-strip{display:flex;gap:.5rem;flex-wrap:wrap;margin-top:.375rem}
.image-thumb{position:relative;width:4rem;height:4rem;border-radius:.5rem;overflow:hidden;border:1px solid #e5e7eb}
.image-thumb--pending{border-color:#fbbf24;border-style:dashed}
.image-thumb img{width:100%;height:100%;object-fit:cover}
.img-del{position:absolute;top:.15rem;right:.15rem;width:1.25rem;height:1.25rem;border-radius:9999px;background:rgba(0,0,0,.55);border:none;cursor:pointer;display:flex;align-items:center;justify-content:center;color:white}
.pending-badge{position:absolute;bottom:0;left:0;right:0;background:rgba(245,158,11,.85);color:white;font-size:.55rem;font-weight:700;text-align:center;padding:.1rem}
.opts-list{display:flex;flex-direction:column;gap:.5rem}
.opt-row{display:flex;align-items:center;gap:.5rem}
.opt-sel{width:2rem;height:2rem;border-radius:9999px;border:2px solid #e5e7eb;font-size:.72rem;font-weight:800;cursor:pointer;display:flex;align-items:center;justify-content:center;flex-shrink:0;background:white;color:#6b7280;transition:all .13s}
.opt-sel--on{border-color:#10b981;background:#10b981;color:white}
.opt-img-btn{width:1.75rem;height:1.75rem;border-radius:.5rem;border:1px dashed #e5e7eb;display:flex;align-items:center;justify-content:center;cursor:pointer;transition:all .13s;flex-shrink:0}
.opt-img-btn:hover:not(.opt-img-btn--disabled){border-color:#93c5fd;background:#eff6ff}
.error-box{display:flex;align-items:center;gap:.5rem;padding:.625rem .875rem;background:#fef2f2;border:1px solid #fecaca;border-radius:.75rem;font-size:.75rem;color:#dc2626;font-weight:500}
.btn-submit{width:100%;padding:.625rem;border-radius:.75rem;border:none;cursor:pointer;display:flex;align-items:center;justify-content:center;gap:.5rem;font-size:.8rem;font-weight:700;background:#111827;color:white;transition:all .13s}
.btn-submit:hover:not(.btn-submit--disabled){background:#1f2937}
.btn-submit--disabled{background:#e5e7eb;color:#9ca3af;cursor:not-allowed}
.btn-submit--edit{background:#2563eb}
.btn-submit--edit:hover:not(.btn-submit--disabled){background:#1d4ed8}
.btn-primary{display:inline-flex;align-items:center;gap:.4rem;padding:.6rem 1.1rem;background:#111827;color:white;font-size:.8rem;font-weight:700;border-radius:.75rem;border:none;cursor:pointer;text-decoration:none;transition:background .13s}
.btn-primary:hover{background:#1f2937}
.list-header{display:flex;align-items:center;justify-content:space-between;gap:.5rem;flex-wrap:wrap;padding-bottom:.375rem}
.list-title{font-size:.875rem;font-weight:700;color:#111827;display:flex;align-items:center;gap:.5rem;flex-wrap:wrap}
.list-actions{display:flex;align-items:center;gap:.5rem;flex-wrap:wrap}
.count-badge{font-size:.65rem;font-weight:700;padding:.1rem .4rem;border-radius:9999px;background:#f3f4f6;color:#6b7280}
.faltam-tag{font-size:.65rem;font-weight:700;padding:.15rem .5rem;border-radius:9999px;background:#fef3c7;color:#92400e}
.faltam-tag--over{background:#fee2e2;color:#dc2626}
.completa-tag{font-size:.65rem;font-weight:700;padding:.15rem .5rem;border-radius:9999px;background:#d1fae5;color:#065f46;display:flex;align-items:center;gap:.2rem}
.btn-danger-sm{display:inline-flex;align-items:center;gap:.25rem;padding:.3rem .625rem;font-size:.68rem;font-weight:700;color:#ef4444;background:#fef2f2;border:none;border-radius:.5rem;cursor:pointer}
.btn-danger-sm:hover{background:#fee2e2}
.btn-cancel-sm{display:inline-flex;align-items:center;gap:.25rem;padding:.3rem .625rem;font-size:.68rem;font-weight:700;color:#6b7280;background:#f3f4f6;border:none;border-radius:.5rem;cursor:pointer}
.empty-q{display:flex;flex-direction:column;align-items:center;gap:.5rem;padding:3rem 1rem;background:white;border:2px dashed #f3f4f6;border-radius:1rem;text-align:center}
.empty-q p{font-size:.8rem;color:#9ca3af;margin:0}
.q-list{display:flex;flex-direction:column;gap:.625rem}
.q-card{background:white;border:1px solid #f3f4f6;border-radius:1rem;padding:1rem;display:flex;flex-direction:column;gap:.625rem;transition:border-color .13s}
.q-card--editing{border-color:#bfdbfe;box-shadow:0 0 0 3px #eff6ff}
.q-card:hover{border-color:#e5e7eb}
.q-card-header{display:flex;align-items:center;gap:.5rem}
.q-num{width:1.5rem;height:1.5rem;border-radius:9999px;background:#f3f4f6;font-size:.68rem;font-weight:700;color:#6b7280;display:flex;align-items:center;justify-content:center;flex-shrink:0}
.q-num--editing{background:#dbeafe;color:#1e40af}
.img-tag{font-size:.62rem;font-weight:700;padding:.1rem .4rem;border-radius:9999px;background:#ede9fe;color:#5b21b6;display:inline-flex;align-items:center;gap:.2rem}
.source-tag{font-size:.62rem;font-weight:700;padding:.1rem .4rem;border-radius:9999px;background:#f3f4f6;color:#6b7280}
.q-actions{margin-left:auto;display:flex;gap:.2rem;opacity:0;transition:opacity .13s}
.q-card:hover .q-actions{opacity:1}
.q-action{width:1.75rem;height:1.75rem;border-radius:.5rem;background:none;border:none;cursor:pointer;color:#9ca3af;display:flex;align-items:center;justify-content:center;transition:all .13s}
.q-action:hover{color:#374151;background:#f3f4f6}
.q-action--on{color:#3b82f6;background:#eff6ff;opacity:1!important}
.q-action--del-on{color:#ef4444;background:#fef2f2;opacity:1!important}
.del-confirm{display:flex;align-items:center;gap:.5rem;padding:.5rem .625rem;background:#fef2f2;border:1px solid #fecaca;border-radius:.625rem;font-size:.72rem;color:#dc2626;font-weight:600}
.del-yes{font-size:.7rem;font-weight:700;color:#ef4444;background:none;border:none;cursor:pointer;text-decoration:underline}
.del-no{font-size:.7rem;font-weight:700;color:#6b7280;background:none;border:none;cursor:pointer}
.q-stem{font-size:.8rem;color:#374151;line-height:1.6}
.q-opts{display:flex;flex-direction:column;gap:.3rem}
.q-opt{display:flex;align-items:flex-start;gap:.5rem;padding:.35rem .625rem;border-radius:.5rem;background:#f9fafb;font-size:.75rem;color:#6b7280}
.q-opt--correct{background:#f0fdf4;border:1px solid #bbf7d0}
.opt-letter{font-weight:700;flex-shrink:0;width:.875rem}
.opt-letter--correct{color:#059669}
/* Modal selector */
.modal-overlay{position:fixed;inset:0;z-index:50;display:flex;align-items:center;justify-content:center;padding:1rem;background:rgba(0,0,0,.4);backdrop-filter:blur(4px)}
.modal-box{background:white;border-radius:1rem;padding:1.5rem;width:100%;max-width:26rem;display:flex;flex-direction:column;gap:.875rem}
.modal-box--selector{max-width:28rem}
.modal-icon-wrap{width:2.5rem;height:2.5rem;border-radius:.75rem;display:flex;align-items:center;justify-content:center;flex-shrink:0}
.modal-title{font-size:.9rem;font-weight:800;color:#111827;margin:0}
.modal-sub{font-size:.72rem;color:#9ca3af;margin:.1rem 0 0}
/* Tabs modo */
.selector-mode-tabs{display:flex;gap:.375rem;background:#f3f4f6;border-radius:.75rem;padding:.25rem}
.mode-tab{flex:1;display:flex;align-items:center;justify-content:center;gap:.375rem;padding:.5rem .75rem;font-size:.72rem;font-weight:700;border:none;border-radius:.5rem;cursor:pointer;color:#6b7280;background:transparent;transition:all .13s}
.mode-tab--on{background:white;color:#111827;box-shadow:0 1px 3px rgba(0,0,0,.1)}
.selector-hint{display:flex;align-items:flex-start;gap:.5rem;padding:.625rem .75rem;background:#eff6ff;border:1px solid #bfdbfe;border-radius:.625rem;font-size:.72rem;color:#1e40af}
/* Opcoes de turma */
.class-options{display:flex;flex-direction:column;gap:.375rem;max-height:16rem;overflow-y:auto}
.class-opt{display:flex;align-items:center;gap:.75rem;padding:.625rem .875rem;border:1.5px solid #e5e7eb;border-radius:.75rem;cursor:pointer;background:white;transition:all .13s}
.class-opt:hover{border-color:#93c5fd;background:#eff6ff}
.class-opt--active{border-color:#3b82f6!important;background:#eff6ff!important}
.class-opt-check-wrap{flex-shrink:0}
.check-box{width:1.125rem;height:1.125rem;border-radius:.3rem;border:2px solid #d1d5db;background:white;display:flex;align-items:center;justify-content:center;transition:all .13s}
.check-box--on{border-color:#3b82f6;background:#3b82f6}
.radio-dot{width:1rem;height:1rem;border-radius:9999px;border:2px solid #d1d5db;background:white;transition:all .13s}
.radio-dot--on{border-color:#3b82f6;background:#3b82f6}
.class-opt-avatar{width:2rem;height:2rem;border-radius:9999px;display:flex;align-items:center;justify-content:center;font-size:.72rem;font-weight:700;flex-shrink:0}
.opt-label{font-size:.8rem;font-weight:700;color:#111827}
.opt-sub{font-size:.7rem;color:#6b7280;margin-top:.15rem}
.opt-prog-mini{display:flex;flex-direction:column;align-items:flex-end;gap:.2rem;flex-shrink:0;min-width:3.5rem}
.opt-prog-bar{width:3rem;height:.25rem;background:#f3f4f6;border-radius:9999px;overflow:hidden}
.opt-prog-fill{height:100%;border-radius:9999px;transition:width .5s ease}
.opt-prog-text{font-size:.62rem;font-weight:700;color:#9ca3af;white-space:nowrap}
.modal-actions-row{display:flex;gap:.5rem;justify-content:flex-end;margin-top:.25rem}
.btn-confirm{display:inline-flex;align-items:center;gap:.375rem;padding:.5rem 1rem;background:#3b82f6;color:white;font-size:.78rem;font-weight:700;border:none;border-radius:.75rem;cursor:pointer;transition:background .13s}
.btn-confirm:hover:not(:disabled){background:#2563eb}
.btn-confirm:disabled{background:#bfdbfe;cursor:not-allowed}
/* Quota boxes */
.quota-reached-box{display:flex;align-items:center;gap:.5rem;padding:.625rem .875rem;background:#f0fdf4;border:1px solid #bbf7d0;border-radius:.75rem;font-size:.75rem;font-weight:600;color:#166534}
.quota-reached-box--warn{background:#fffbeb;border-color:#fde68a;color:#92400e}
.quota-reached-box--over{background:#fef2f2;border-color:#fecaca;color:#dc2626}
/* Toast */
.toast{position:fixed;bottom:1.5rem;right:1.5rem;z-index:60;display:flex;align-items:center;gap:.75rem;padding:.75rem 1.125rem;border-radius:.875rem;font-size:.8rem;font-weight:600;min-width:14rem;box-shadow:0 8px 24px rgba(0,0,0,.12)}
.toast-success{background:#111827;color:white}
.toast-error{background:#dc2626;color:white}
.toast-info{background:#2563eb;color:white}
/* Switches entre botão trocar */
.page-sub-row{display:flex;align-items:center;gap:.5rem;flex-wrap:wrap}
.btn-trocar{display:inline-flex;align-items:center;gap:.25rem;font-size:.65rem;font-weight:700;padding:.2rem .5rem;border-radius:.5rem;background:#f3f4f6;border:none;cursor:pointer;color:#6b7280;transition:all .13s;flex-shrink:0}
.btn-trocar:hover{background:#e5e7eb;color:#374151}
/* Animations */
@keyframes shimmer{0%,100%{opacity:1}50%{opacity:.45}}
.pop-enter-active{transition:all .25s cubic-bezier(.175,.885,.32,1.275)}
.pop-leave-active{transition:all .15s ease}
.pop-enter-from,.pop-leave-to{opacity:0;transform:scale(.9)}
.slide-down-enter-active,.slide-down-leave-active{transition:all .2s ease;overflow:hidden}
.slide-down-enter-from,.slide-down-leave-to{opacity:0;max-height:0;transform:translateY(-4px)}
.slide-down-enter-to,.slide-down-leave-from{max-height:24rem}
.list-item-enter-active{transition:all .22s ease}
.list-item-leave-active{transition:all .18s ease;position:absolute;width:100%}
.list-item-enter-from{opacity:0;transform:translateY(-6px)}
.list-item-leave-to{opacity:0;transform:translateX(12px)}
.list-item-move{transition:transform .25s ease}
.toast-enter-active{transition:all .3s cubic-bezier(.175,.885,.32,1.275)}
.toast-leave-active{transition:all .2s ease}
.toast-enter-from{opacity:0;transform:translateY(12px) scale(.95)}
.toast-leave-to{opacity:0;transform:translateY(6px)}
.question-content :deep(img){max-width:100%;border-radius:.5rem;margin:.25rem 0;display:block}
.question-content :deep(.katex){font-size:.9em}
.question-content :deep(.katex-display){margin:.5rem 0;overflow-x:auto}
</style>