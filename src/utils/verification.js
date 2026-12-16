export const UNCONFIRMED_OEM_NOTE =
  'Unconfirmed OEM integration: inferred from visual or secondary evidence and not publicly confirmed by the manufacturer.';

export const UNCONFIRMED_REL_NOTE =
  'Unconfirmed relationship: inferred from visual or secondary evidence and not publicly confirmed by the companies.';

export function isUnconfirmed(entry) {
  return entry?.confirmed === false;
}
