import { LoadedResourcePage, base, status, sessionTypes, weekdays, toDateTimeLocal } from '../academic/shared.js';
import { api } from '../../core/api.js';
import { LevelBadge } from '../../components/level-badge.js';

export class TimetablePage extends LoadedResourcePage {
  constructor(context) {
    const serializeSchedule = (v) => {
      const { schedule_kind: kind, ...values } = v;
      const oneOff = kind ? kind === 'once' : Boolean(values.specific_date);
      return { ...values, course_id: Number(values.course_id), group_id: Number(values.group_id), room_id: values.room_id ? Number(values.room_id) : null, weekday: oneOff ? null : Number(values.weekday), specific_date: oneOff ? values.specific_date || null : null, valid_from: values.valid_from || null, valid_until: values.valid_until || null };
    };
    const config = base('Emploi du temps', 'Créez et modifiez les créneaux récurrents ou ponctuels. Les chevauchements de groupe et de salle sont contrôlés.', 'Créneau', 'Ajouter un créneau', [{ key: 'course_code', label: 'Cours' }, { key: 'group_name', label: 'Groupe', render: (_value, row) => new LevelBadge(row.level_name, row.group_name).render() }, { key: 'schedule', label: 'Jour / date', format: (_v, r) => r.specific_date || weekdays[Number(r.weekday)]?.label || '—' }, { key: 'hours', label: 'Horaire', format: (_v, r) => `${r.start_time} – ${r.end_time}` }, { key: 'timezone_name', label: 'Fuseau horaire' }, { key: 'room_name', label: 'Salle' }, { key: 'status', label: 'Statut', type: 'status' }], [], (r) => [{ name: 'course_id', label: 'Cours', options: this.courseOptions || [], value: String(r.course_id), required: true }, { name: 'group_id', label: 'Groupe', options: this.groupOptions || [], value: String(r.group_id), required: true }, { name: 'schedule_kind', label: 'Type de créneau', options: [{ value: 'recurring', label: 'Récurrent chaque semaine' }, { value: 'once', label: 'Date ponctuelle' }], value: r.specific_date ? 'once' : 'recurring' }, { name: 'weekday', label: 'Jour', options: weekdays, value: r.weekday == null ? '0' : String(r.weekday) }, { name: 'specific_date', label: 'Date ponctuelle', type: 'date', value: r.specific_date || '' }, { name: 'room_id', label: 'Salle (facultatif)', options: this.roomOptions || [], value: r.room_id ? String(r.room_id) : '' }, { name: 'start_time', label: 'Début', type: 'time', value: r.start_time, required: true }, { name: 'end_time', label: 'Fin', type: 'time', value: r.end_time, required: true }, { name: 'valid_from', label: 'Valable à partir du', type: 'date', value: r.valid_from || '' }, { name: 'valid_until', label: 'Valable jusqu’au', type: 'date', value: r.valid_until || '' }, { name: 'timezone_name', label: 'Fuseau horaire', value: r.timezone_name, required: true }, { name: 'status', label: 'Statut', options: status, value: r.status }], serializeSchedule);
    config.actions = [{ label: () => 'Modifier', run: (row, page) => page.openForm(row) }, { label: (row) => row.status === 'active' ? 'Désactiver' : 'Activer', run: (row, page) => page.deactivate(row, row.status === 'active' ? 'disabled' : 'active') }];
    super(context, '/api/admin/timetable', config, async () => {
      const { courses, groups, rooms: roomList } = await api.request('/api/admin/timetable/options');
      this.courseOptions = courses.map((x) => ({ value: String(x.id), label: `${x.code} — ${x.name}` }));
      this.groupOptions = groups.map((x) => ({ value: String(x.id), label: `${x.program_name} · ${x.level_name} · ${x.name}` }));
      this.roomOptions = [{ value: '', label: 'Aucune salle' }, ...roomList.map((x) => ({ value: String(x.id), label: `${x.code} — ${x.name}` }))];
      config.editFields = (r) => {
        const courseOptions = [...this.courseOptions];
        const groupOptions = [...this.groupOptions];
        if (!courseOptions.some((option) => option.value === String(r.course_id))) courseOptions.push({ value: String(r.course_id), label: `${r.course_code} — ${r.course_name} (archivé)` });
        if (!groupOptions.some((option) => option.value === String(r.group_id))) groupOptions.push({ value: String(r.group_id), label: `${r.group_name} (archivé)` });
        const roomOptions = [...this.roomOptions];
        if (r.room_id && !roomOptions.some((option) => option.value === String(r.room_id))) roomOptions.push({ value: String(r.room_id), label: `${r.room_name || 'Salle archivée'} (actuellement affectée)` });
        return [
          { name: 'course_id', label: 'Cours', options: courseOptions, value: String(r.course_id), required: true },
          { name: 'group_id', label: 'Groupe', options: groupOptions, value: String(r.group_id), required: true },
          { name: 'schedule_kind', label: 'Type de créneau', options: [{ value: 'recurring', label: 'Récurrent chaque semaine' }, { value: 'once', label: 'Date ponctuelle' }], value: r.specific_date ? 'once' : 'recurring' },
          { name: 'weekday', label: 'Jour', options: weekdays, value: r.weekday == null ? '0' : String(r.weekday), required: true, visibleWhen: { field: 'schedule_kind', equals: 'recurring' } },
          { name: 'specific_date', label: 'Date ponctuelle', type: 'date', value: r.specific_date || '', required: true, visibleWhen: { field: 'schedule_kind', equals: 'once' } },
          { name: 'room_id', label: 'Salle (facultatif)', options: roomOptions, value: r.room_id ? String(r.room_id) : '' },
          { name: 'start_time', label: 'Début', type: 'time', value: r.start_time, required: true },
          { name: 'end_time', label: 'Fin', type: 'time', value: r.end_time, required: true },
          { name: 'valid_from', label: 'Valable à partir du', type: 'date', value: r.valid_from || '' },
          { name: 'valid_until', label: 'Valable jusqu’au', type: 'date', value: r.valid_until || '' },
          { name: 'timezone_name', label: 'Fuseau horaire', value: r.timezone_name, required: true },
          { name: 'status', label: 'Statut', options: status, value: r.status },
        ];
      };
      config.createFields = [{ name: 'course_id', label: 'Cours', options: this.courseOptions, required: true }, { name: 'group_id', label: 'Groupe', options: this.groupOptions, required: true }, { name: 'room_id', label: 'Salle (facultatif)', options: this.roomOptions }, { name: 'schedule_kind', label: 'Type de créneau', options: [{ value: 'recurring', label: 'Récurrent chaque semaine' }, { value: 'once', label: 'Date ponctuelle' }], value: 'recurring' }, { name: 'weekday', label: 'Jour', options: weekdays, value: '0', required: true, visibleWhen: { field: 'schedule_kind', equals: 'recurring' } }, { name: 'specific_date', label: 'Date ponctuelle', type: 'date', required: true, visibleWhen: { field: 'schedule_kind', equals: 'once' } }, { name: 'start_time', label: 'Début', type: 'time', required: true }, { name: 'end_time', label: 'Fin', type: 'time', required: true }, { name: 'valid_from', label: 'Valable à partir du', type: 'date' }, { name: 'valid_until', label: 'Valable jusqu’au', type: 'date' }, { name: 'timezone_name', label: 'Fuseau horaire', value: 'Indian/Antananarivo', required: true }];
    });
  }

  renderTable() {
    super.renderTable();
    if (!this.tableRegion) return;
    if (!this.calendarRegion) {
      this.calendarRegion = document.createElement('section');
      this.calendarRegion.className = 'panel timetable-calendar';
      this.tableRegion.parentElement.insertBefore(this.calendarRegion, this.tableRegion);
    }
    this.renderCalendar();
    this.collapseDetailedList();
  }

  visibleRows() {
    if (!this.query) return this.rows;
    const query = this.query.toLocaleLowerCase('fr');
    return this.rows.filter((row) => this.config.searchKeys.some((key) => String(row[key] ?? '').toLocaleLowerCase('fr').includes(query)));
  }

  renderCalendar() {
    if (!this.weekStart) this.weekStart = TimetablePage.startOfWeek(TimetablePage.todayInZone('Indian/Antananarivo'));
    const heading = document.createElement('div');
    heading.className = 'timetable-calendar-heading';
    const title = document.createElement('div');
    title.className = 'timetable-calendar-title';
    const titleText = document.createElement('strong');
    titleText.textContent = 'Calendrier hebdomadaire';
    const range = document.createElement('span');
    range.textContent = TimetablePage.formatWeek(this.weekStart);
    title.append(titleText, range);

    const controls = document.createElement('div');
    controls.className = 'timetable-calendar-controls';
    const previous = this.calendarButton('‹ Semaine précédente', 'button-secondary');
    previous.addEventListener('click', () => { this.weekStart = TimetablePage.addDays(this.weekStart, -7); this.renderCalendar(); });
    const today = this.calendarButton('Aujourd’hui', 'button-secondary');
    today.addEventListener('click', () => { this.weekStart = TimetablePage.startOfWeek(TimetablePage.todayInZone('Indian/Antananarivo')); this.renderCalendar(); });
    const next = this.calendarButton('Semaine suivante ›', 'button-secondary');
    next.addEventListener('click', () => { this.weekStart = TimetablePage.addDays(this.weekStart, 7); this.renderCalendar(); });
    controls.append(previous, today, next);
    heading.append(title, controls);

    const grid = document.createElement('div');
    grid.className = 'timetable-week-grid';
    for (let dayOffset = 0; dayOffset < 7; dayOffset += 1) {
      const date = TimetablePage.addDays(this.weekStart, dayOffset);
      const dayColumn = document.createElement('section');
      dayColumn.className = 'timetable-day';
      dayColumn.setAttribute('aria-label', TimetablePage.formatDay(date));
      const dayHeader = document.createElement('header');
      dayHeader.className = 'timetable-day-heading';
      dayHeader.textContent = TimetablePage.formatDay(date);
      const events = document.createElement('div');
      events.className = 'timetable-day-events';
      const dateWeekday = TimetablePage.weekday(date);
      const dateRows = this.visibleRows().filter((row) => TimetablePage.entryMatchesDate(row, date, dateWeekday));
      dateRows.sort((a, b) => String(a.start_time).localeCompare(String(b.start_time)));
      if (!dateRows.length) {
        const empty = document.createElement('span');
        empty.className = 'timetable-day-empty';
        empty.textContent = 'Aucun cours';
        events.append(empty);
      } else {
        for (const row of dateRows) events.append(this.renderEvent(row));
      }
      dayColumn.append(dayHeader, events);
      grid.append(dayColumn);
    }
    const note = document.createElement('p');
    note.className = 'timetable-calendar-note';
    note.textContent = 'Les créneaux récurrents et ponctuels sont affichés selon leurs dates de validité et leur fuseau horaire.';
    this.calendarRegion.replaceChildren(heading, grid, note);
  }

  renderEvent(row) {
    const event = document.createElement('article');
    event.className = `timetable-event${row.status !== 'active' ? ' is-disabled' : ''}`;
    const level = new LevelBadge(row.level_name, row.group_name).render();
    event.dataset.level = level.dataset.level;
    const time = document.createElement('time');
    time.textContent = `${row.start_time} – ${row.end_time}`;
    const title = document.createElement('strong');
    title.className = 'timetable-event-course';
    title.textContent = `${row.course_code} · ${row.course_name}`;
    const room = document.createElement('span');
    room.className = 'timetable-event-room';
    room.textContent = row.room_name || 'Salle non précisée';
    event.append(time, level, title, room);
    if (row.status !== 'active') {
      const state = document.createElement('span');
      state.className = 'timetable-event-state';
      state.textContent = 'Désactivé';
      event.append(state);
    }
    return event;
  }

  calendarButton(label, className) {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = className;
    button.textContent = label;
    return button;
  }

  collapseDetailedList() {
    const content = [...this.tableRegion.childNodes];
    const details = document.createElement('details');
    details.className = 'timetable-detailed-list';
    const summary = document.createElement('summary');
    summary.textContent = `Liste détaillée des créneaux et actions (${this.visibleRows().length})`;
    details.append(summary, ...content);
    this.tableRegion.replaceChildren(details);
  }

  static dateObject(date) { return new Date(`${date}T12:00:00Z`); }

  static dateKey(date) {
    return `${date.getUTCFullYear()}-${String(date.getUTCMonth() + 1).padStart(2, '0')}-${String(date.getUTCDate()).padStart(2, '0')}`;
  }

  static todayInZone(timeZone) {
    const parts = new Intl.DateTimeFormat('en-CA', { timeZone, year: 'numeric', month: '2-digit', day: '2-digit' }).formatToParts(new Date());
    const values = Object.fromEntries(parts.map((part) => [part.type, part.value]));
    return `${values.year}-${values.month}-${values.day}`;
  }

  static startOfWeek(date) {
    const value = TimetablePage.dateObject(date);
    value.setUTCDate(value.getUTCDate() - ((value.getUTCDay() + 6) % 7));
    return TimetablePage.dateKey(value);
  }

  static addDays(date, count) {
    const value = TimetablePage.dateObject(date);
    value.setUTCDate(value.getUTCDate() + count);
    return TimetablePage.dateKey(value);
  }

  static weekday(date) { return (TimetablePage.dateObject(date).getUTCDay() + 6) % 7; }

  static entryMatchesDate(entry, date, weekday) {
    const scheduled = entry.specific_date ? entry.specific_date === date : entry.weekday != null && Number(entry.weekday) === weekday;
    return scheduled && (!entry.valid_from || date >= entry.valid_from) && (!entry.valid_until || date <= entry.valid_until);
  }

  static formatDay(date) {
    const value = TimetablePage.dateObject(date).toLocaleDateString('fr-FR', { weekday: 'long', day: 'numeric', month: 'short', timeZone: 'UTC' });
    return value.charAt(0).toLocaleUpperCase('fr-FR') + value.slice(1);
  }

  static formatWeek(start) {
    const end = TimetablePage.addDays(start, 6);
    const formatter = new Intl.DateTimeFormat('fr-FR', { day: 'numeric', month: 'long', timeZone: 'UTC' });
    return `Du ${formatter.format(TimetablePage.dateObject(start))} au ${formatter.format(TimetablePage.dateObject(end))}`;
  }
}
