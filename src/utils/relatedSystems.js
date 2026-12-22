/**
 * Multi-signal, IDF-weighted similarity engine for Med Machina systems.
 *
 * Computes explainable "Related Systems" recommendations using structured
 * metadata already loaded on RobotDetail.vue:
 *   1. Rare architectural & tracking tags (IDF-weighted cosine similarity)
 *   2. Shared OEM subsystems (public/oem.json `used_in`) and OEM suppliers
 *      (public/relationships.json `type === "oem"` verified per robot)
 *   3. Shared clinical usages (IDF-weighted cosine similarity)
 *   4. Shared categories
 */

const IGNORED_TAGS = new Set(['Commercial', 'Retired']);

function normalizeList(val) {
  if (!val) return [];
  if (Array.isArray(val)) return val.filter(Boolean);
  if (typeof val === 'string') {
    return val.split(',').map(s => s.trim()).filter(Boolean);
  }
  return [];
}

function idf(df, n) {
  return Math.log((n + 1) / (df + 1)) + 0.5;
}

function weightedCosine(setA, setB, weightFn) {
  if (setA.size === 0 || setB.size === 0) return 0;
  let dot = 0;
  let normA = 0;
  let normB = 0;
  for (const x of setA) {
    const w = weightFn(x);
    normA += w * w;
    if (setB.has(x)) dot += w * w;
  }
  if (dot === 0) return 0;
  for (const y of setB) {
    const w = weightFn(y);
    normB += w * w;
  }
  return dot / (Math.sqrt(normA) * Math.sqrt(normB));
}

function buildContext({ robots = [], companies = [], oem = [], relationships = [] }) {
  const n = robots.length;
  const companiesById = new Map();
  const companyByRobotId = new Map();

  for (const c of companies) {
    companiesById.set(c.id, c);
    for (const rid of normalizeList(c.robots)) {
      companyByRobotId.set(rid, c);
    }
  }

  // Exact OEM subsystems per robot (from public/oem.json `used_in`)
  const oemById = new Map();
  const oemByRobot = new Map();
  const oemDf = new Map();

  for (const o of oem) {
    oemById.set(o.id, o);
    const usedIn = normalizeList(o.used_in);
    oemDf.set(o.id, usedIn.length);
    for (const rid of usedIn) {
      if (!oemByRobot.has(rid)) oemByRobot.set(rid, new Set());
      oemByRobot.get(rid).add(o.id);
    }
  }

  // OEM suppliers per target company from public/relationships.json
  const oemRelSuppliersByTarget = new Map();
  for (const rel of relationships) {
    if (rel.type === 'oem' && rel.confirmed !== false && rel.source && rel.target) {
      if (!oemRelSuppliersByTarget.has(rel.target)) {
        oemRelSuppliersByTarget.set(rel.target, new Set());
      }
      oemRelSuppliersByTarget.get(rel.target).add(rel.source);
    }
  }

  // Per-robot feature sets & document frequencies
  const tagsByRobot = new Map();
  const usagesByRobot = new Map();
  const catsByRobot = new Map();
  const oemSuppliersByRobot = new Map();

  const tagDf = new Map();
  const usageDf = new Map();
  const oemSupplierDf = new Map();

  for (const r of robots) {
    const tags = new Set(normalizeList(r.tags).filter(t => !IGNORED_TAGS.has(t)));
    const usages = new Set(normalizeList(r.usages));
    const cats = new Set(normalizeList(r.categories));
    tagsByRobot.set(r.id, tags);
    usagesByRobot.set(r.id, usages);
    catsByRobot.set(r.id, cats);

    for (const t of tags) tagDf.set(t, (tagDf.get(t) || 0) + 1);
    for (const u of usages) usageDf.set(u, (usageDf.get(u) || 0) + 1);

    // Derive verified OEM suppliers for this specific robot:
    // 1. Any supplier whose OEM subsystem lists this robot in `used_in`
    // 2. Any OEM relationship on this robot's company when either the company has
    //    only 1 robot OR the robot description explicitly links /company/<supplier>.
    const suppliers = new Set();
    const directOems = oemByRobot.get(r.id);
    if (directOems) {
      for (const oid of directOems) {
        const sup = oemById.get(oid)?.company_id;
        if (sup) suppliers.add(sup);
      }
    }
    const comp = companyByRobotId.get(r.id);
    if (comp) {
      const relSuppliers = oemRelSuppliersByTarget.get(comp.id);
      if (relSuppliers) {
        const singleRobotComp = normalizeList(comp.robots).length === 1;
        const desc = String(r.description || '');
        for (const supId of relSuppliers) {
          if (singleRobotComp || desc.includes(`/company/${supId})`)) {
            suppliers.add(supId);
          }
        }
      }
    }
    oemSuppliersByRobot.set(r.id, suppliers);
    for (const supId of suppliers) {
      oemSupplierDf.set(supId, (oemSupplierDf.get(supId) || 0) + 1);
    }
  }

  // Directional lineage edges indexed both ways: key `${a}|${b}` -> {dir, relation, note}
  const lineageEdges = new Map();
  for (const r of robots) {
    for (const e of normalizeList(r.lineage)) {
      if (!e || !e.robot_id) continue;
      lineageEdges.set(`${r.id}|${e.robot_id}`, { dir: 'out', relation: e.relation, note: e.note });
      lineageEdges.set(`${e.robot_id}|${r.id}`, { dir: 'in', relation: e.relation, note: e.note });
    }
  }

  return {
    n,
    lineageEdges,
    companiesById,
    companyByRobotId,
    oemById,
    oemByRobot,
    oemDf,
    tagsByRobot,
    usagesByRobot,
    catsByRobot,
    oemSuppliersByRobot,
    tagDf,
    usageDf,
    oemSupplierDf,
  };
}

/**
 * Compute ranked related systems for `targetId`.
 *
 * @param {string} targetId
 * @param {object} options
 * @param {Array} options.robots
 * @param {Array} options.companies
 * @param {Array} [options.oem=[]]
 * @param {Array} [options.relationships=[]]
 * @param {'all'|'clinical'|'architecture'} [options.mode='all']
 * @param {number} [options.limit=6]
 * @returns {Array<{robot: object, company: object|null, score: number, reasons: Array, isCrossSpecialty: boolean}>}
 */
export function getRelatedSystems(
  targetId,
  { robots = [], companies = [], oem = [], relationships = [], mode = 'all', limit = 6 } = {}
) {
  if (!targetId || !robots.length) return [];
  const target = robots.find(r => String(r.id) === String(targetId));
  if (!target) return [];

  const ctx = buildContext({ robots, companies, oem, relationships });
  const {
    n,
    lineageEdges,
    companiesById,
    companyByRobotId,
    oemById,
    oemByRobot,
    oemDf,
    tagsByRobot,
    usagesByRobot,
    catsByRobot,
    oemSuppliersByRobot,
    tagDf,
    usageDf,
    oemSupplierDf,
  } = ctx;

  const ta = tagsByRobot.get(target.id) || new Set();
  const ua = usagesByRobot.get(target.id) || new Set();
  const ca = catsByRobot.get(target.id) || new Set();
  const oa = oemByRobot.get(target.id) || new Set();
  const sa = oemSuppliersByRobot.get(target.id) || new Set();
  const compA = companyByRobotId.get(target.id) || null;

  const tagWeight = t => idf(tagDf.get(t) || 1, n);
  const usageWeight = u => idf(usageDf.get(u) || 1, n);

  // Threshold below which a shared tag counts as a distinctive architectural feature
  const RARE_TAG_MAX_DF = Math.max(10, Math.round(n * 0.12));

  const scored = [];

  for (const rb of robots) {
    if (rb.id === target.id) continue;

    const tb = tagsByRobot.get(rb.id) || new Set();
    const ub = usagesByRobot.get(rb.id) || new Set();
    const cb = catsByRobot.get(rb.id) || new Set();
    const ob = oemByRobot.get(rb.id) || new Set();
    const sb = oemSuppliersByRobot.get(rb.id) || new Set();
    const compB = companyByRobotId.get(rb.id) || null;
    const sameCompany = Boolean(compA && compB && compA.id === compB.id);

    const sharedTags = [...ta].filter(t => tb.has(t));
    const sharedUsages = [...ua].filter(u => ub.has(u));
    const sharedCats = [...ca].filter(c => cb.has(c));
    const sharedOems = [...oa].filter(o => ob.has(o));

    // Only count shared OEM suppliers not already covered by an exact shared OEM subsystem,
    // and skip if both robots explicitly use *different* known OEM subsystems from that same supplier
    // (e.g. KUKA KR QUANTEC HC on CyberKnife vs KUKA LBR Med on ARTHUR).
    const coveredSuppliers = new Set(
      sharedOems.map(oid => oemById.get(oid)?.company_id).filter(Boolean)
    );
    const directSuppliersA = new Set([...oa].map(oid => oemById.get(oid)?.company_id).filter(Boolean));
    const directSuppliersB = new Set([...ob].map(oid => oemById.get(oid)?.company_id).filter(Boolean));
    const sharedOemSuppliers = [...sa].filter(
      s => sb.has(s) && !coveredSuppliers.has(s) && !(directSuppliersA.has(s) && directSuppliersB.has(s))
    );

    const tagSim = weightedCosine(ta, tb, tagWeight);
    const usageSim = weightedCosine(ua, ub, usageWeight);
    const catSim = sharedCats.length > 0 ? 1 : 0;

    let oemScore = 0;
    for (const oid of sharedOems) {
      oemScore += idf(oemDf.get(oid) || 1, n) * 0.72;
    }
    for (const supId of sharedOemSuppliers) {
      oemScore += idf(oemSupplierDf.get(supId) || 1, n) * 0.32;
    }
    // Cap raw OEM score so multi-OEM pairings stay well-calibrated against tag/usage scores
    oemScore = Math.min(oemScore, 4.5);

    const archScore = tagSim * 3.8 + oemScore * 1.45;
    const clinicalScore = usageSim * 3.6 + catSim * 1.3;

    const hasRareSharedTag = sharedTags.some(t => (tagDf.get(t) || n) <= RARE_TAG_MAX_DF);
    const hasSharedOem = sharedOems.length > 0 || sharedOemSuppliers.length > 0;
    const hasDifferentSpecialty =
      (ua.size > 0 && ub.size > 0 && sharedUsages.length === 0) ||
      (ua.size === 0 && sharedCats.length === 0);

    const lineage = lineageEdges.get(`${target.id}|${rb.id}`) || null;

    let total = 0;
    if (mode === 'clinical') {
      if (sharedUsages.length === 0 && sharedCats.length === 0) continue;
      total = clinicalScore + tagSim * 1.0 + oemScore * 0.25 + (lineage ? 0.8 : 0);
    } else if (mode === 'architecture') {
      if (lineage) {
        total = archScore + 2.2;
      } else {
        if (sharedTags.length === 0 && !hasSharedOem) continue;
      // Avoid noisy matches that only share a single ubiquitous tag like "Single patient cart"
        if (!hasRareSharedTag && !hasSharedOem && tagSim < 0.35) continue;
        total = archScore;
      }
    } else {
      total = tagSim * 3.2 + oemScore * 1.35 + usageSim * 2.4 + catSim * 0.75 + (lineage ? 2.0 : 0);
    }

    if (sameCompany && !lineage) {
      total *= 0.85;
    }

    if (total < 0.75) continue;

    // Build explainable reason chips tailored to the active mode
    const rawReasons = [];

    if (lineage) {
      const OUT = { successor: 'Successor to', derived_from: 'Derived from', architectural_precedent: 'Precedent:' };
      const IN = { successor: 'Successor:', derived_from: 'Derived:', architectural_precedent: 'Precedent for' };
      const prefix = (lineage.dir === 'out' ? OUT : IN)[lineage.relation] || 'Lineage:';
      rawReasons.push({
        priority: 6.0,
        kind: 'lineage',
        label: `${prefix} ${rb.name}`,
        id: rb.id,
        relation: lineage.relation,
        note: lineage.note,
      });
    }

    for (const oid of sharedOems) {
      const o = oemById.get(oid);
      if (o) {
        rawReasons.push({
          priority: (mode === 'clinical' ? 1.5 : 4.5) + idf(oemDf.get(oid) || 1, n) * 0.3,
          kind: 'oem',
          label: `OEM: ${o.name}`,
          id: o.id,
        });
      }
    }

    for (const supId of sharedOemSuppliers) {
      const sup = companiesById.get(supId);
      if (sup) {
        rawReasons.push({
          priority: (mode === 'clinical' ? 1.2 : 3.9) + idf(oemSupplierDf.get(supId) || 1, n) * 0.25,
          kind: 'oem_supplier',
          label: `OEM: ${sup.name}`,
          id: sup.id,
        });
      }
    }

    for (const t of sharedTags) {
      const w = tagWeight(t);
      rawReasons.push({
        priority: (mode === 'clinical' ? 0.6 : 1.35) * w,
        kind: 'tag',
        label: t,
        queryKey: 'tag',
        queryVal: t,
      });
    }

    if (mode !== 'architecture') {
      for (const u of sharedUsages) {
        const w = usageWeight(u);
        rawReasons.push({
          priority: (mode === 'clinical' ? 2.2 : 1.25) * w,
          kind: 'usage',
          label: u,
          queryKey: 'usage',
          queryVal: u,
        });
      }
    }

    if (sameCompany) {
      rawReasons.push({
        priority: 0.9,
        kind: 'company',
        label: 'Same manufacturer',
        id: compB.id,
      });
    }

    if (rawReasons.length === 0 && sharedCats.length > 0) {
      rawReasons.push({
        priority: 0.5,
        kind: 'category',
        label: sharedCats[0],
        queryKey: 'category',
        queryVal: sharedCats[0],
      });
    }

    rawReasons.sort((a, b) => b.priority - a.priority);
    const reasons = rawReasons.slice(0, 3).map(({ priority, ...rest }) => rest);

    scored.push({
      robot: rb,
      company: compB,
      score: total,
      archScore,
      sameCompany,
      isLineage: Boolean(lineage),
      reasons,
      isCrossSpecialty: hasDifferentSpecialty && (hasRareSharedTag || hasSharedOem),
      strongCross: hasDifferentSpecialty && (hasSharedOem || (hasRareSharedTag && sharedTags.length >= 2 && archScore >= 1.85)),
    });
  }

  scored.sort((a, b) => b.score - a.score || a.robot.name.localeCompare(b.robot.name));

  // Diversity selection:
  // - Cap same-manufacturer matches to at most 1 slot.
  // - In 'all' mode, reserve up to 2 slots for strong cross-specialty
  //   architectural/OEM twins (e.g. ALAYA -> Yomi via Mechanical tracking,
  //   ALAYA -> Epione via Stäubli OEM) so crowded specialties don't hide them.
  const selected = [];
  const selectedIds = new Set();
  let sameCompCount = 0;

  const canAdd = item => {
    if (selectedIds.has(item.robot.id)) return false;
    if (item.sameCompany && !item.isLineage && sameCompCount >= 1) return false;
    return true;
  };

  const addItem = item => {
    selected.push(item);
    selectedIds.add(item.robot.id);
    if (item.sameCompany && !item.isLineage) sameCompCount += 1;
  };

  if (mode === 'all') {
    const crossCandidates = scored
      .filter(item => item.strongCross)
      .sort((a, b) => b.archScore - a.archScore || b.score - a.score);

    const reservedCrossSlots = Math.min(2, crossCandidates.length, Math.max(0, limit - 3));
    const primaryQuota = limit - reservedCrossSlots;

    for (const item of scored) {
      if (selected.length >= primaryQuota) break;
      if (canAdd(item)) addItem(item);
    }

    // Ensure at least `reservedCrossSlots` cross-specialty matches are represented,
    // preferring distinct primary reasons (e.g. Mechanical tracking + OEM: Stäubli)
    let crossCount = selected.filter(s => s.isCrossSpecialty).length;
    const usedCrossReasons = new Set(
      selected.filter(s => s.isCrossSpecialty).map(s => s.reasons[0]?.label).filter(Boolean)
    );
    for (const item of crossCandidates) {
      if (selected.length >= limit || crossCount >= reservedCrossSlots) break;
      const topReason = item.reasons[0]?.label;
      if (topReason && usedCrossReasons.has(topReason)) continue;
      if (canAdd(item)) {
        addItem(item);
        crossCount += 1;
        if (topReason) usedCrossReasons.add(topReason);
      }
    }
    for (const item of crossCandidates) {
      if (selected.length >= limit || crossCount >= reservedCrossSlots) break;
      if (canAdd(item)) {
        addItem(item);
        crossCount += 1;
      }
    }

    // Backfill remaining slots with top overall matches
    for (const item of scored) {
      if (selected.length >= limit) break;
      if (canAdd(item)) addItem(item);
    }
  } else {
    for (const item of scored) {
      if (selected.length >= limit) break;
      if (canAdd(item)) addItem(item);
    }
  }

  selected.sort((a, b) => b.score - a.score || a.robot.name.localeCompare(b.robot.name));

  return selected.map(({ robot, company, score, reasons, isCrossSpecialty }) => ({
    robot,
    company,
    score: Number(score.toFixed(2)),
    reasons,
    isCrossSpecialty,
  }));
}
