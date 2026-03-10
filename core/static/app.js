const coreBase = '/api/v1';
const sensorBase = 'http://127.0.0.1:8999';
const consoleLog = document.getElementById('consoleLog');
const modeSelect = document.getElementById('scanMode');
const scanButton = document.getElementById('scanButton');
const scanButtonLabel = scanButton.querySelector('.scan-trigger-label');
const scanButtonMeta = scanButton.querySelector('.scan-trigger-meta');
const languageSelect = document.getElementById('languageSelect');
const watchdogStateChip = document.getElementById('watchdogStateChip');
const watchdogInterval = document.getElementById('watchdogInterval');
const watchdogLastRun = document.getElementById('watchdogLastRun');
const watchdogNextRun = document.getElementById('watchdogNextRun');
const watchdogHint = document.getElementById('watchdogHint');

const state = {
  dashboard: null,
  sensor: null,
  locale: 'pt-BR',
  coreUp: false,
  sensorUp: false,
  modeInitialized: false,
  actionPending: false,
};

const translations = {
  'pt-BR': {
    htmlLang: 'pt-BR',
    eyebrow: 'Q7 OPS // LOCAL NETWORK DEFENSE',
    titleCredit: 'Powered by Eric Barros',
    languageLabel: 'Idioma',
    languageSelectorAria: 'Seletor de idioma',
    metricsAriaLabel: 'Métricas principais',
    coreOnline: 'CORE ONLINE',
    coreOffline: 'CORE OFFLINE',
    sensorOnline: 'SENSOR ONLINE',
    sensorOffline: 'SENSOR OFFLINE',
    heroKicker: 'Rogue DHCP Monitoring',
    heroTitle: 'Varrer, validar e reagir antes do impacto operacional.',
    heroBody: 'Sondagem ativa com Scapy no host, classificação central no core e evidências persistidas localmente.',
    validationModeLabel: 'Modo de validação',
    interfaceLabel: 'Interface monitorada',
    lastRunLabel: 'Última execução',
    noHistory: 'Sem histórico',
    notScheduled: 'Não agendado',
    runbookKicker: 'Runbook local',
    scanModeLabel: 'Modo de execução',
    scanModeLive: 'Live Scan',
    scanModeWatchdog: 'Watchdog',
    scanButtonIdle: 'Iniciar checagem',
    scanButtonIdleMeta: 'Broadcast DHCPDISCOVER',
    scanButtonRunning: 'Executando varredura',
    scanButtonRunningMeta: 'Capturando ofertas DHCPOFFER',
    watchdogStart: 'Iniciar watchdog',
    watchdogStartMeta: 'Loop ativo a cada {interval}',
    watchdogStop: 'Parar watchdog',
    watchdogStopMeta: 'Interromper loop de varredura recorrente',
    watchdogStarting: 'Ativando watchdog',
    watchdogStartingMeta: 'Primeiro ciclo pode levar até {timeout}',
    watchdogStopping: 'Parando watchdog',
    watchdogStoppingMeta: 'Finalizando ciclo atual do sensor',
    scanHelp: 'O modo live depende de permissões elevadas no host e interface correta no arquivo de configuração.',
    watchdogStatusLabel: 'Watchdog',
    watchdogIntervalLabel: 'Intervalo',
    watchdogLastRunLabel: 'Último ciclo',
    watchdogNextRunLabel: 'Próximo ciclo',
    watchdogHintIdle: 'Watchdog inativo.',
    watchdogHintRunning: 'Loop recorrente ativo no sensor host-side.',
    watchdogHintError: 'Último erro: {error}',
    watchdogRunning: 'Ativo',
    watchdogStopped: 'Parado',
    secondsCompact: '{count}s',
    metricRuns: 'Execuções',
    metricRogues: 'Rogue events',
    metricTrusted: 'Respostas confiáveis',
    metricAnomalies: 'Anomalias técnicas',
    threatFeedKicker: 'Threat feed',
    recentEventsTitle: 'Eventos recentes',
    executionLedgerKicker: 'Execution ledger',
    recentRunsTitle: 'Execuções recentes',
    truthRegistryKicker: 'Truth registry',
    trustedListTitle: 'Whitelist DHCP',
    telemetryKicker: 'Telemetry',
    consoleTitle: 'Console operacional',
    trustedBadge: 'Confiável',
    trustedIp: 'IP',
    trustedMac: 'MAC',
    trustedServerId: 'Server ID',
    alertCount: '{count} alertas',
    noRecentIncidentsTitle: 'Nenhum incidente recente',
    noRecentIncidentsBody: 'As últimas execuções não produziram eventos rogue.',
    rogueDetected: 'Rogue DHCP detectado',
    reasonPrefix: 'Motivo: {reason}',
    noRunsTitle: 'Nenhuma execução registrada',
    noRunsBody: 'Acione uma checagem manual para popular o histórico.',
    interfaceRow: 'Interface',
    responsesRow: 'Respostas',
    rogueAnomalyRow: 'Rogue / Anomalias',
    scanModeLog: 'Disparando nova sondagem em modo {mode}.',
    scanCompleted: 'Scan concluído com status {status}.',
    dashboardLoadFailed: 'Falha ao carregar dashboard do core.',
    dashboardSynced: 'Painel sincronizado com o core local.',
    scanError: 'Erro ao executar scan: {message}',
    validationStrict: 'ESTRITO',
    validationLenient: 'LENIENTE',
    reason_server_not_in_trusted_list: 'servidor fora da lista confiável',
    reason_insufficient_identifiers: 'identificadores insuficientes',
    reason_insufficient_identifiers_for_strict_match: 'identificadores insuficientes para validação estrita',
    status_ok: 'OK',
    status_no_response: 'SEM RESPOSTA',
    status_error: 'ERRO',
    sensorStatus_forwarded: 'encaminhado',
    sensorStatus_spooled: 'armazenado em spool',
    sensorStatus_watchdog_running: 'watchdog ativo',
    mode_live: 'Live Scan',
    mode_watchdog: 'Watchdog',
    watchdogStartLog: 'Solicitando inicialização do watchdog.',
    watchdogStarted: 'Watchdog ativo no sensor.',
    watchdogStopLog: 'Solicitando parada do watchdog.',
    watchdogStoppedLog: 'Watchdog interrompido.',
  },
  'en-US': {
    htmlLang: 'en',
    eyebrow: 'Q7 OPS // LOCAL NETWORK DEFENSE',
    titleCredit: 'Powered by Eric Barros',
    languageLabel: 'Language',
    languageSelectorAria: 'Language selector',
    metricsAriaLabel: 'Primary metrics',
    coreOnline: 'CORE ONLINE',
    coreOffline: 'CORE OFFLINE',
    sensorOnline: 'SENSOR ONLINE',
    sensorOffline: 'SENSOR OFFLINE',
    heroKicker: 'Rogue DHCP Monitoring',
    heroTitle: 'Probe, validate, and react before operational impact.',
    heroBody: 'Active Scapy probing on the host, centralized classification in the core, and evidence persisted locally.',
    validationModeLabel: 'Validation mode',
    interfaceLabel: 'Monitored interface',
    lastRunLabel: 'Last run',
    noHistory: 'No history',
    notScheduled: 'Not scheduled',
    runbookKicker: 'Local runbook',
    scanModeLabel: 'Execution mode',
    scanModeLive: 'Live Scan',
    scanModeWatchdog: 'Watchdog',
    scanButtonIdle: 'Start scan',
    scanButtonIdleMeta: 'Broadcast DHCPDISCOVER',
    scanButtonRunning: 'Running scan',
    scanButtonRunningMeta: 'Capturing DHCPOFFER replies',
    watchdogStart: 'Start watchdog',
    watchdogStartMeta: 'Recurring loop every {interval}',
    watchdogStop: 'Stop watchdog',
    watchdogStopMeta: 'Stop the recurring scan loop',
    watchdogStarting: 'Starting watchdog',
    watchdogStartingMeta: 'First cycle may take up to {timeout}',
    watchdogStopping: 'Stopping watchdog',
    watchdogStoppingMeta: 'Finishing the active sensor cycle',
    scanHelp: 'Live mode requires elevated host permissions and the correct interface in the configuration file.',
    watchdogStatusLabel: 'Watchdog',
    watchdogIntervalLabel: 'Interval',
    watchdogLastRunLabel: 'Last cycle',
    watchdogNextRunLabel: 'Next cycle',
    watchdogHintIdle: 'Watchdog is idle.',
    watchdogHintRunning: 'Recurring loop active on the host-side sensor.',
    watchdogHintError: 'Last error: {error}',
    watchdogRunning: 'Running',
    watchdogStopped: 'Stopped',
    secondsCompact: '{count}s',
    metricRuns: 'Runs',
    metricRogues: 'Rogue events',
    metricTrusted: 'Trusted replies',
    metricAnomalies: 'Technical anomalies',
    threatFeedKicker: 'Threat feed',
    recentEventsTitle: 'Recent events',
    executionLedgerKicker: 'Execution ledger',
    recentRunsTitle: 'Recent runs',
    truthRegistryKicker: 'Truth registry',
    trustedListTitle: 'Trusted DHCP list',
    telemetryKicker: 'Telemetry',
    consoleTitle: 'Operational console',
    trustedBadge: 'Trusted',
    trustedIp: 'IP',
    trustedMac: 'MAC',
    trustedServerId: 'Server ID',
    alertCount: '{count} alerts',
    noRecentIncidentsTitle: 'No recent incidents',
    noRecentIncidentsBody: 'The latest runs produced no rogue events.',
    rogueDetected: 'Rogue DHCP detected',
    reasonPrefix: 'Reason: {reason}',
    noRunsTitle: 'No runs recorded',
    noRunsBody: 'Trigger a manual scan to populate the ledger.',
    interfaceRow: 'Interface',
    responsesRow: 'Replies',
    rogueAnomalyRow: 'Rogue / Anomalies',
    scanModeLog: 'Starting a new scan in {mode} mode.',
    scanCompleted: 'Scan finished with status {status}.',
    dashboardLoadFailed: 'Failed to load dashboard data from the core.',
    dashboardSynced: 'Dashboard synchronized with the local core.',
    scanError: 'Scan failed: {message}',
    validationStrict: 'STRICT',
    validationLenient: 'LENIENT',
    reason_server_not_in_trusted_list: 'server not present in the trusted list',
    reason_insufficient_identifiers: 'insufficient identifiers',
    reason_insufficient_identifiers_for_strict_match: 'insufficient identifiers for strict validation',
    status_ok: 'OK',
    status_no_response: 'NO RESPONSE',
    status_error: 'ERROR',
    sensorStatus_forwarded: 'forwarded',
    sensorStatus_spooled: 'spooled',
    sensorStatus_watchdog_running: 'watchdog running',
    mode_live: 'Live Scan',
    mode_watchdog: 'Watchdog',
    watchdogStartLog: 'Requesting watchdog startup.',
    watchdogStarted: 'Watchdog running on the sensor.',
    watchdogStopLog: 'Requesting watchdog shutdown.',
    watchdogStoppedLog: 'Watchdog stopped.',
  },
};

function t(key, replacements = {}) {
  const dictionary = translations[state.locale] || translations['pt-BR'];
  let value = dictionary[key] || translations['pt-BR'][key] || key;
  Object.entries(replacements).forEach(([token, replacement]) => {
    value = value.replace(`{${token}}`, replacement);
  });
  return value;
}

function translateReason(reason) {
  return t(`reason_${reason}`) !== `reason_${reason}` ? t(`reason_${reason}`) : reason;
}

function translateStatus(status) {
  return t(`status_${status}`) !== `status_${status}` ? t(`status_${status}`) : String(status).toUpperCase();
}

function translateSensorStatus(status) {
  return t(`sensorStatus_${status}`) !== `sensorStatus_${status}` ? t(`sensorStatus_${status}`) : status;
}

function getWatchdog() {
  return state.sensor?.watchdog || null;
}

function formatIntervalSeconds(value) {
  return Number.isFinite(value) ? t('secondsCompact', { count: value }) : '--';
}

function formatDate(value, fallbackKey = 'noHistory') {
  return value ? new Date(value).toLocaleString(state.locale) : t(fallbackKey);
}

function statusBadge(type, text) {
  return `<span class="badge badge-${type}">${text}</span>`;
}

function setText(id, value) {
  const element = document.getElementById(id);
  if (element) {
    element.textContent = value;
  }
}

function applyStaticTranslations() {
  document.documentElement.lang = translations[state.locale].htmlLang;
  document.querySelectorAll('[data-i18n]').forEach((element) => {
    element.textContent = t(element.dataset.i18n);
  });
  document.querySelectorAll('[data-i18n-aria-label]').forEach((element) => {
    element.setAttribute('aria-label', t(element.dataset.i18nAriaLabel));
  });
}

function updateStatusChips() {
  document.getElementById('coreStatus').textContent = state.coreUp ? t('coreOnline') : t('coreOffline');
  document.getElementById('sensorStatus').textContent = state.sensorUp ? t('sensorOnline') : t('sensorOffline');
}

function updateWatchdogPanel() {
  const watchdog = getWatchdog();
  const running = Boolean(watchdog?.running);
  watchdogStateChip.className = `badge ${running ? 'badge-success' : 'badge-warning'}`;
  watchdogStateChip.textContent = running ? t('watchdogRunning') : t('watchdogStopped');
  watchdogInterval.textContent = formatIntervalSeconds(watchdog?.interval_seconds);
  watchdogLastRun.textContent = formatDate(watchdog?.last_run_completed_at, 'noHistory');
  watchdogNextRun.textContent = running ? formatDate(watchdog?.next_run_at, 'notScheduled') : t('notScheduled');
  watchdogHint.textContent = watchdog?.last_error
    ? t('watchdogHintError', { error: watchdog.last_error })
    : running
      ? t('watchdogHintRunning')
      : t('watchdogHintIdle');
}

function syncModeSelection() {
  if (state.modeInitialized || !state.sensor?.default_mode) {
    return;
  }
  const canApply = Array.from(modeSelect.options).some((option) => option.value === state.sensor.default_mode);
  if (canApply) {
    modeSelect.value = state.sensor.default_mode;
  }
  state.modeInitialized = true;
}

function setActionBusy(isBusy) {
  state.actionPending = isBusy;
  scanButton.disabled = isBusy;
  modeSelect.disabled = isBusy;
  scanButton.setAttribute('aria-busy', String(isBusy));
  scanButton.classList.toggle('is-firing', isBusy);
  updatePrimaryAction();
}

function updatePrimaryAction() {
  const selectedMode = modeSelect.value;
  const watchdog = getWatchdog();
  const watchdogRunning = Boolean(watchdog?.running);
  const timeout = formatIntervalSeconds(state.sensor?.timeout_seconds || state.dashboard?.config_summary?.timeout_seconds || 0);

  if (state.actionPending) {
    if (selectedMode === 'watchdog') {
      scanButtonLabel.textContent = watchdogRunning ? t('watchdogStopping') : t('watchdogStarting');
      scanButtonMeta.textContent = watchdogRunning ? t('watchdogStoppingMeta') : t('watchdogStartingMeta', { timeout });
      return;
    }
    scanButtonLabel.textContent = t('scanButtonRunning');
    scanButtonMeta.textContent = t('scanButtonRunningMeta');
    return;
  }

  if (selectedMode === 'watchdog') {
    scanButtonLabel.textContent = watchdogRunning ? t('watchdogStop') : t('watchdogStart');
    scanButtonMeta.textContent = watchdogRunning
      ? t('watchdogStopMeta')
      : t('watchdogStartMeta', { interval: formatIntervalSeconds(watchdog?.interval_seconds) });
    return;
  }

  scanButtonLabel.textContent = t('scanButtonIdle');
  scanButtonMeta.textContent = t('scanButtonIdleMeta');
}

function setLocale(locale) {
  state.locale = translations[locale] ? locale : 'pt-BR';
  languageSelect.value = state.locale;
  window.localStorage.setItem('dhcp-sentinel-locale', state.locale);
  applyStaticTranslations();
  updateStatusChips();
  updateWatchdogPanel();
  updatePrimaryAction();
  if (state.dashboard) {
    applyDashboard(state.dashboard);
  } else {
    setText('lastRunAt', t('noHistory'));
    document.getElementById('eventCountChip').textContent = t('alertCount', { count: 0 });
  }
}

function logLine(message, tone = 'info') {
  const line = document.createElement('div');
  line.className = 'console-line';
  line.textContent = `[${new Date().toLocaleTimeString(state.locale)}] ${tone.toUpperCase()} :: ${message}`;
  consoleLog.prepend(line);
  if (consoleLog.children.length > 8) {
    consoleLog.lastElementChild.remove();
  }
}

function renderTrusted(servers) {
  const root = document.getElementById('trustedList');
  root.innerHTML = servers.map((server) => `
    <article class="trusted-card">
      <div class="row-split"><strong>${server.name}</strong>${statusBadge('success', t('trustedBadge'))}</div>
      <div class="trusted-meta"><span class="label">${t('trustedIp')}</span><span class="code">${server.ip || '-'}</span></div>
      <div class="trusted-meta"><span class="label">${t('trustedMac')}</span><span class="code">${server.mac || '-'}</span></div>
      <div class="trusted-meta"><span class="label">${t('trustedServerId')}</span><span class="code">${server.server_identifier || '-'}</span></div>
    </article>
  `).join('');
}

function renderEvents(events) {
  const root = document.getElementById('eventsList');
  document.getElementById('eventCountChip').textContent = t('alertCount', { count: events.length });
  root.innerHTML = events.length ? events.map((event) => {
    const server = event.payload.detected_server;
    return `
      <article class="timeline-item timeline-item-danger">
        <div class="row-split"><strong>${t('rogueDetected')}</strong>${statusBadge('danger', event.severity.toUpperCase())}</div>
        <span class="muted">${formatDate(event.timestamp)}</span>
        <span class="code">${server.ip || '-'} / ${server.mac || '-'}</span>
        <span class="muted">${t('reasonPrefix', { reason: translateReason(event.payload.reason) })}</span>
      </article>
    `;
  }).join('') : `<article class="timeline-item timeline-item-safe"><strong>${t('noRecentIncidentsTitle')}</strong><span class="muted">${t('noRecentIncidentsBody')}</span></article>`;
}

function renderRuns(runs) {
  const root = document.getElementById('runsList');
  root.innerHTML = runs.length ? runs.map((run) => `
    <article class="run-row">
      <div class="row-split">
        <strong>${formatDate(run.started_at)}</strong>
        ${statusBadge(run.suspect_count > 0 ? 'danger' : run.status === 'no_response' ? 'warning' : 'success', translateStatus(run.status))}
      </div>
      <div class="row-split"><span class="label">${t('interfaceRow')}</span><span class="code">${run.interface_name}</span></div>
      <div class="row-split"><span class="label">${t('responsesRow')}</span><span>${run.total_responses}</span></div>
      <div class="row-split"><span class="label">${t('rogueAnomalyRow')}</span><span>${run.suspect_count} / ${run.anomaly_count}</span></div>
    </article>
  `).join('') : `<article class="run-row"><strong>${t('noRunsTitle')}</strong><span class="muted">${t('noRunsBody')}</span></article>`;
}

function applyDashboard(data) {
  state.dashboard = data;
  setText('validationMode', data.config_summary.validation_mode === 'strict' ? t('validationStrict') : t('validationLenient'));
  setText('networkInterface', data.config_summary.interface);
  setText('lastRunAt', formatDate(data.latest_run?.started_at));
  setText('metricRuns', data.metrics.total_runs || 0);
  setText('metricRogues', data.metrics.total_suspects || 0);
  setText('metricTrusted', data.metrics.total_trusted || 0);
  setText('metricAnomalies', data.metrics.total_anomalies || 0);
  renderEvents(data.recent_events);
  renderRuns(data.recent_runs);
  renderTrusted(data.trusted_servers);
}

async function loadDashboard() {
  const [coreHealth, dashboard, sensorHealth] = await Promise.allSettled([
    fetch(`${coreBase}/health`).then((response) => response.json()),
    fetch(`${coreBase}/dashboard`).then((response) => response.json()),
    fetch(`${sensorBase}/health`).then((response) => response.json()),
  ]);

  state.coreUp = coreHealth.status === 'fulfilled' && coreHealth.value.status === 'ok';
  state.sensorUp = sensorHealth.status === 'fulfilled' && sensorHealth.value.status === 'ok';
  state.sensor = state.sensorUp ? sensorHealth.value : null;
  updateStatusChips();
  syncModeSelection();
  updateWatchdogPanel();
  updatePrimaryAction();

  if (dashboard.status === 'fulfilled') {
    applyDashboard(dashboard.value);
  } else {
    logLine(t('dashboardLoadFailed'), 'error');
  }
}

async function runSingleScan(mode) {
  logLine(t('scanModeLog', { mode: t(`mode_${mode}`) }));
  const response = await fetch(`${sensorBase}/scan`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ mode }),
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.detail || 'scan_failed');
  }
  logLine(t('scanCompleted', { status: translateSensorStatus(data.sensor_status) }), data.sensor_status === 'forwarded' ? 'info' : 'warn');
}

async function toggleWatchdog() {
  const running = Boolean(getWatchdog()?.running);
  logLine(running ? t('watchdogStopLog') : t('watchdogStartLog'));
  const response = await fetch(`${sensorBase}/watchdog/${running ? 'stop' : 'start'}`, {
    method: 'POST',
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.detail || 'watchdog_request_failed');
  }
  state.sensor = state.sensor ? { ...state.sensor, watchdog: data.watchdog } : { watchdog: data.watchdog };
  state.sensorUp = true;
  updateStatusChips();
  updateWatchdogPanel();
  updatePrimaryAction();
  logLine(running ? t('watchdogStoppedLog') : t('watchdogStarted'));
}

async function handlePrimaryAction() {
  const selectedMode = modeSelect.value;
  setActionBusy(true);
  try {
    if (selectedMode === 'watchdog') {
      await toggleWatchdog();
    } else {
      await runSingleScan(selectedMode);
    }
    await loadDashboard();
  } catch (error) {
    logLine(t('scanError', { message: error.message }), 'error');
  } finally {
    setActionBusy(false);
  }
}

scanButton.addEventListener('pointerdown', () => {
  scanButton.classList.add('is-pressed');
});

['pointerup', 'pointerleave', 'blur'].forEach((eventName) => {
  scanButton.addEventListener(eventName, () => {
    scanButton.classList.remove('is-pressed');
  });
});

languageSelect.addEventListener('change', (event) => {
  setLocale(event.target.value);
});

modeSelect.addEventListener('change', () => {
  state.modeInitialized = true;
  updatePrimaryAction();
});

scanButton.addEventListener('click', handlePrimaryAction);
setLocale(window.localStorage.getItem('dhcp-sentinel-locale') || (navigator.language.startsWith('en') ? 'en-US' : 'pt-BR'));
loadDashboard().then(() => logLine(t('dashboardSynced')));
window.setInterval(loadDashboard, 10000);
