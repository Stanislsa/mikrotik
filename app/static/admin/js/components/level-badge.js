const LEVEL_COLORS = {
  L1: 'level-l1',
  L2: 'level-l2',
  L3: 'level-l3',
  L4: 'level-l4',
  L5: 'level-l5',
  M1: 'level-m1',
  M2: 'level-m2',
  D: 'level-doctorate',
};

function levelCode(value) {
  const normalized = String(value ?? '')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toUpperCase()
    .trim();
  const level = normalized.match(/\b(?:L|LICENCE)\s*([1-5])\b/) || normalized.match(/\b([1-5])(?:ER|ERE|E|EME)?\s*(?:ANNEE|AN)\b/);
  if (level) return `L${level[1]}`;
  const master = normalized.match(/\b(?:M|MASTER)\s*([1-2])\b/);
  if (master) return `M${master[1]}`;
  if (/\b(D|DOCTORAT|DOCTORAL)\b/.test(normalized)) return 'D';
  return null;
}

/** Badge coloré conservant le libellé du niveau fourni par le serveur. */
export class LevelBadge {
  constructor(level, detail = '') {
    this.level = String(level ?? '').trim();
    this.detail = String(detail ?? '').trim();
  }

  render() {
    const code = levelCode(this.level);
    const wrapper = document.createElement('span');
    wrapper.className = 'level-badge-cell';
    wrapper.dataset.level = code || 'OTHER';
    const badge = document.createElement('span');
    badge.className = `level-badge ${LEVEL_COLORS[code] || 'level-other'}`;
    badge.textContent = this.level || 'Niveau non précisé';
    wrapper.append(badge);
    if (this.detail) {
      const detail = document.createElement('span');
      detail.className = 'level-badge-detail';
      detail.textContent = this.detail;
      wrapper.append(detail);
    }
    return wrapper;
  }
}
