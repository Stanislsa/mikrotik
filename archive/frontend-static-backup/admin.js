const $ = (selector) => document.querySelector(selector);
const workspace = $('#workspace');
const loginBox = $('#admin-login');
const message = $('#message');
const tableWrap = $('#table-wrap');
let view = 'users';
let isAdmin = false;
let csrfToken = null;

const labels = {
  users: 'Comptes', programs: 'Formations', levels: 'Niveaux', groups: 'Groupes',
  courses: 'Cours / TP', timetable: 'Horaires', exceptions: 'Exceptions',
  sessions: 'Sessions', events: 'Journal'
};
const columns = {
  users: ['matricule', 'first_name', 'last_name', 'user_type', 'status', 'group_id', 'roles'],
  programs: ['code', 'name', 'status'],
  levels: ['id', 'program_id', 'name', 'status'],
  groups: ['id', 'name', 'academic_year', 'level_id', 'status'],
  courses: ['code', 'name', 'session_type', 'status'],
  timetable: ['id', 'course', 'group', 'weekday', 'specific_date', 'start_time', 'end_time', 'timezone_name', 'status'],
  exceptions: ['id', 'matricule', 'group_id', 'action', 'valid_from', 'valid_until', 'reason', 'status', 'created_by'],
  sessions: ['id', 'matricule', 'started_at', 'ended_at', 'expires_at', 'status', 'decision', 'network_result', 'network_session_id', 'nas_identifier', 'client_ip', 'mac_address', 'close_reason'],
  events: ['id', 'event_type', 'result', 'reason', 'user_id', 'created_at']
};
const fields = {
  users: [['matricule','Matricule'],['password','Mot de passe (12 caractères minimum)','password'],['first_name','Prénom'],['last_name','Nom'],['user_type','Type','select:student,staff'],['group_id','ID groupe (facultatif)','number'],['role','Rôle','select:user,admin,schedule_manager']],
  programs: [['code','Code'],['name','Nom']],
  levels: [['program_id','ID formation','number'],['name','Nom']],
  groups: [['level_id','ID niveau','number'],['name','Nom du groupe'],['academic_year','Année académique']],
  courses: [['code','Code'],['name','Nom'],['session_type','Type','select:course,lab']],
  timetable: [['course_id','ID cours','number'],['group_id','ID groupe','number'],['weekday','Jour (lundi=0, vide pour date)','number'],['specific_date','Date ponctuelle','date'],['start_time','Début (HH:MM)'],['end_time','Fin (HH:MM)'],['valid_from','Valide à partir du','date'],['valid_until','Valide jusqu’au','date'],['timezone_name','Fuseau horaire']],
  exceptions: [['user_id','ID compte (ou groupe)','number'],['group_id','ID groupe (ou compte)','number'],['action','Action','select:allow,deny'],['valid_from','Début (heure locale)','datetime-local'],['valid_until','Fin (heure locale)','datetime-local'],['reason','Motif']],
  sessions: [], events: []
};
const optionalFields = {
  users: new Set(['group_id']), groups: new Set(['academic_year']),
  timetable: new Set(['weekday', 'specific_date', 'valid_from', 'valid_until']),
  exceptions: new Set(['user_id', 'group_id'])
};
const referenceSources = {
  'users.group_id': ['/api/admin/groups', (row) => `${row.id} — ${row.name}`],
  'levels.program_id': ['/api/admin/programs', (row) => `${row.code} — ${row.name}`],
  'groups.level_id': ['/api/admin/levels', (row) => `${row.id} — ${row.name}`],
  'timetable.course_id': ['/api/admin/courses', (row) => `${row.code} — ${row.name}`],
  'timetable.group_id': ['/api/admin/groups', (row) => `${row.id} — ${row.name}`],
  'exceptions.user_id': ['/api/admin/users', (row) => row.matricule],
  'exceptions.group_id': ['/api/admin/groups', (row) => `${row.id} — ${row.name}`]
};

async function api(path, options = {}) {
  const method = (options.method || 'GET').toUpperCase();
  if (!['GET', 'HEAD', 'OPTIONS'].includes(method) && path !== '/api/auth/login' && !csrfToken) {
    const csrfResponse = await fetch('/api/auth/csrf');
    const csrfData = await csrfResponse.json().catch(() => ({}));
    if (!csrfResponse.ok) throw new Error(csrfData.detail || 'Session expirée');
    csrfToken = csrfData.csrf_token;
  }
  const headers = {'Content-Type': 'application/json', ...(options.headers || {})};
  if (!['GET', 'HEAD', 'OPTIONS'].includes(method) && path !== '/api/auth/login') headers['X-CSRF-Token'] = csrfToken;
  const response = await fetch(path, {
    ...options,
    headers
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || 'La demande a échoué');
  return data;
}

function show(text, isError = false) {
  message.hidden = false;
  message.className = `notice ${isError ? 'error' : 'success'}`;
  message.textContent = text;
}

async function startWorkspace() {
  const me = await api('/api/auth/me');
  isAdmin = me.roles.includes('admin');
  if (!isAdmin && !me.roles.includes('schedule_manager')) {
    throw new Error('Ce compte ne dispose pas des droits d’administration.');
  }
  loginBox.hidden = true;
  workspace.hidden = false;
  $('#stats').hidden = !isAdmin;
  document.querySelectorAll('[data-view]').forEach((button) => {
    button.hidden = !isAdmin && !['groups', 'courses', 'timetable'].includes(button.dataset.view);
  });
  if (isAdmin) await loadDashboard();
  await setView(isAdmin ? 'users' : 'timetable');
}

$('#login').addEventListener('submit', async (event) => {
  event.preventDefault();
  try {
    await api('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify(Object.fromEntries(new FormData(event.currentTarget)))
    });
    csrfToken = null;
    await startWorkspace();
  } catch (error) {
    alert(error.message);
  }
});

$('#logout').addEventListener('click', async () => {
  try { await api('/api/auth/logout', {method: 'POST'}); } finally {
    csrfToken = null;
    workspace.hidden = true;
    loginBox.hidden = false;
  }
});
document.querySelectorAll('[data-view]').forEach((button) => button.addEventListener('click', () => setView(button.dataset.view)));
$('#refresh').addEventListener('click', loadView);
$('#search').addEventListener('input', () => { if (view === 'users') loadView(); });

async function loadDashboard() {
  try {
    const data = await api('/api/admin/dashboard');
    const stats = {
      Comptes_actifs: data.users_active,
      Comptes_désactivés: data.users_disabled,
      Sessions_actives: data.sessions_active,
      Sessions_en_attente: data.sessions_pending,
      Exceptions_actives: data.exceptions_active
    };
    $('#stats').replaceChildren(...Object.entries(stats).map(([label, value]) => {
      const card = document.createElement('div');
      card.className = 'stat';
      const number = document.createElement('b'); number.textContent = value;
      const caption = document.createElement('span'); caption.textContent = label.replaceAll('_', ' ');
      card.append(number, caption);
      return card;
    }));
  } catch (error) { show(error.message, true); }
}

async function setView(name) {
  view = name;
  $('#view-title').textContent = labels[name];
  $('#search').hidden = name !== 'users';
  $('#create-form').replaceChildren();
  await renderForm(name);
  await loadView();
}

async function loadView() {
  try {
    const query = view === 'users' ? `?q=${encodeURIComponent($('#search').value)}` : '';
    renderTable(await api(`/api/admin/${view}${query}`));
  } catch (error) { show(error.message, true); }
}

function actionButton(label, callback) {
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'secondary';
  button.textContent = label;
  button.addEventListener('click', callback);
  return button;
}

function renderTable(rows) {
  tableWrap.replaceChildren();
  if (!rows.length) { tableWrap.textContent = 'Aucun élément.'; return; }
  const table = document.createElement('table');
  const head = document.createElement('thead');
  const heading = document.createElement('tr');
  for (const column of columns[view]) {
    const cell = document.createElement('th'); cell.textContent = column; heading.append(cell);
  }
  if (['users', 'sessions', 'exceptions', 'timetable'].includes(view) || (isAdmin && ['programs', 'levels', 'groups', 'courses'].includes(view))) {
    const cell = document.createElement('th'); cell.textContent = 'Action'; heading.append(cell);
  }
  head.append(heading); table.append(head);
  const body = document.createElement('tbody');
  for (const row of rows) {
    const line = document.createElement('tr');
    for (const column of columns[view]) {
      const cell = document.createElement('td');
      const value = row[column];
      cell.textContent = Array.isArray(value) ? value.join(', ') : value == null ? '—' : String(value);
      if (view === 'timetable' && column === 'weekday') cell.textContent = value == null ? 'Ponctuel' : ['Lundi','Mardi','Mercredi','Jeudi','Vendredi','Samedi','Dimanche'][value] || String(value);
      line.append(cell);
    }
    if (view === 'users') {
      const cell = document.createElement('td');
      cell.append(actionButton('Réinitialiser le mot de passe', async () => {
        const password = prompt('Nouveau mot de passe (12 caractères minimum)');
        if (password === null) return;
        try {
          await api(`/api/admin/users/${row.id}/reset-password`, {method: 'POST', body: JSON.stringify({password})});
          show('Mot de passe modifié.');
        } catch (error) { show(error.message, true); }
      }));
      line.append(cell);
    }
    if (isAdmin && ['programs', 'levels', 'groups', 'courses'].includes(view)) {
      const cell = document.createElement('td');
      const archived = view === 'courses' ? row.status === 'archived' : row.status === 'disabled';
      cell.append(actionButton(archived ? 'Réactiver' : 'Désactiver', async () => {
        const status = archived ? 'active' : view === 'courses' ? 'archived' : 'disabled';
        try {
          await api(`/api/admin/${view}/${row.id}`, {method: 'PATCH', body: JSON.stringify({status})});
          show(`${labels[view]} mis à jour.`);
          await loadView();
          await loadDashboard();
        } catch (error) { show(error.message, true); }
      }));
      line.append(cell);
    }
    if (view === 'sessions') {
      const cell = document.createElement('td');
      if (['active', 'pending', 'revoke_pending'].includes(row.status)) {
        cell.append(actionButton('Révoquer', async () => {
          try {
            const result = await api(`/api/admin/sessions/${row.id}/revoke`, {method: 'POST'});
            show(result.network_confirmed ? 'Révocation confirmée.' : result.status === 'closed' ? 'Session locale fermée; aucune autorisation réseau confirmée.' : 'Réseau non confirmé; la session reste en suivi.', !result.network_confirmed && result.status !== 'closed');
            await loadView();
          } catch (error) { show(error.message, true); }
        }));
      }
      line.append(cell);
    }
    if (view === 'exceptions') {
      const cell = document.createElement('td');
      if (row.status === 'active') {
        cell.append(actionButton('Annuler', async () => {
          try {
            await api(`/api/admin/exceptions/${row.id}`, {method: 'PATCH', body: JSON.stringify({status: 'cancelled'})});
            show('Exception annulée.');
            await loadView();
          } catch (error) { show(error.message, true); }
        }));
      }
      line.append(cell);
    }
    if (view === 'timetable') {
      const cell = document.createElement('td');
      if (row.status === 'active') {
        cell.append(actionButton('Annuler', async () => {
          try {
            await api(`/api/admin/timetable/${row.id}`, {method: 'PATCH', body: JSON.stringify({status: 'cancelled'})});
            show('Créneau annulé.');
            await loadView();
          } catch (error) { show(error.message, true); }
        }));
      }
      line.append(cell);
    }
    body.append(line);
  }
  table.append(body); tableWrap.append(table);
}

async function renderForm(name) {
  const form = $('#create-form');
  const definition = fields[name] || [];
  $('#form-title').textContent = definition.length ? `Ajouter : ${labels[name]}` : 'Actions disponibles';
  if (!definition.length) { form.innerHTML = '<p class="muted">Aucune création depuis cette vue.</p>'; return; }
  form.className = 'form-grid';
  for (const [key, label, type = 'text'] of definition) {
    const field = document.createElement('div');
    const caption = document.createElement('label'); caption.textContent = label;
    let input;
    const reference = referenceSources[`${name}.${key}`];
    if (type.startsWith('select:') || reference) {
      input = document.createElement('select');
      const empty = document.createElement('option');
      empty.value = '';
      empty.textContent = optionalFields[name]?.has(key) ? '— Aucun —' : '— Choisir —';
      input.append(empty);
      if (reference) {
        const [path, labelFor] = reference;
        for (const row of await api(path)) {
          const choice = document.createElement('option');
          choice.value = row.id;
          choice.textContent = labelFor(row);
          input.append(choice);
        }
      } else {
        for (const option of type.slice(7).split(',')) {
          const choice = document.createElement('option'); choice.value = option; choice.textContent = option; input.append(choice);
        }
      }
    } else { input = document.createElement('input'); input.type = type; }
    input.name = key;
    input.required = !optionalFields[name]?.has(key);
    if (name === 'exceptions' && ['user_id','group_id'].includes(key)) {
      input.addEventListener('change', () => {
        if (input.value) form.elements[key === 'user_id' ? 'group_id' : 'user_id'].value = '';
      });
    }
    field.append(caption, input); form.append(field);
  }
  const submit = document.createElement('button'); submit.type = 'submit'; submit.textContent = 'Enregistrer'; form.append(submit);
  form.onsubmit = async (event) => {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(form));
    for (const [key, value] of Object.entries(data)) {
      if (value === '') delete data[key];
      else if (['weekday', 'group_id', 'user_id', 'level_id', 'program_id', 'course_id'].includes(key)) data[key] = Number(value);
      else if (['valid_from', 'valid_until'].includes(key) && name === 'exceptions') data[key] = new Date(value).toISOString();
    }
    try {
      await api(`/api/admin/${name}`, {method: 'POST', body: JSON.stringify(data)});
      show('Enregistrement effectué.');
      form.reset();
      await loadView();
      if (isAdmin) await loadDashboard();
    } catch (error) { show(error.message, true); }
  };
}

api('/api/auth/me').then(startWorkspace).catch(() => {});
