// ISO 3166-1 alpha-2 <-> ISO 3166-1 numeric (world-atlas/countries-110m.json) + English names.
// Microstates absent from Natural Earth 110m polygons include `microCoords: [lat, lng]` for map indicators.

export const ISO_COUNTRIES = {
  AF: { num: '004', name: 'Afghanistan' },
  AL: { num: '008', name: 'Albania' },
  DZ: { num: '012', name: 'Algeria' },
  AD: { num: '020', name: 'Andorra', microCoords: [42.5063, 1.5218] },
  AO: { num: '024', name: 'Angola' },
  AR: { num: '032', name: 'Argentina' },
  AM: { num: '051', name: 'Armenia' },
  AU: { num: '036', name: 'Australia' },
  AT: { num: '040', name: 'Austria' },
  AZ: { num: '031', name: 'Azerbaijan' },
  BS: { num: '044', name: 'Bahamas' },
  BH: { num: '048', name: 'Bahrain', microCoords: [26.0667, 50.5577] },
  BD: { num: '050', name: 'Bangladesh' },
  BB: { num: '052', name: 'Barbados', microCoords: [13.1939, -59.5432] },
  BY: { num: '112', name: 'Belarus' },
  BE: { num: '056', name: 'Belgium' },
  BZ: { num: '084', name: 'Belize' },
  BJ: { num: '204', name: 'Benin' },
  BT: { num: '064', name: 'Bhutan' },
  BO: { num: '068', name: 'Bolivia' },
  BA: { num: '070', name: 'Bosnia and Herzegovina' },
  BW: { num: '072', name: 'Botswana' },
  BR: { num: '076', name: 'Brazil' },
  BN: { num: '096', name: 'Brunei' },
  BG: { num: '100', name: 'Bulgaria' },
  BF: { num: '854', name: 'Burkina Faso' },
  BI: { num: '108', name: 'Burundi' },
  KH: { num: '116', name: 'Cambodia' },
  CM: { num: '120', name: 'Cameroon' },
  CA: { num: '124', name: 'Canada' },
  CF: { num: '140', name: 'Central African Republic' },
  TD: { num: '148', name: 'Chad' },
  CL: { num: '152', name: 'Chile' },
  CN: { num: '156', name: 'China' },
  CO: { num: '170', name: 'Colombia' },
  CG: { num: '178', name: 'Republic of the Congo' },
  CD: { num: '180', name: 'DR Congo' },
  CR: { num: '188', name: 'Costa Rica' },
  CI: { num: '384', name: "Côte d'Ivoire" },
  HR: { num: '191', name: 'Croatia' },
  CU: { num: '192', name: 'Cuba' },
  CY: { num: '196', name: 'Cyprus' },
  CZ: { num: '203', name: 'Czechia' },
  DK: { num: '208', name: 'Denmark' },
  DJ: { num: '262', name: 'Djibouti' },
  DO: { num: '214', name: 'Dominican Republic' },
  EC: { num: '218', name: 'Ecuador' },
  EG: { num: '818', name: 'Egypt' },
  SV: { num: '222', name: 'El Salvador' },
  GQ: { num: '226', name: 'Equatorial Guinea' },
  ER: { num: '232', name: 'Eritrea' },
  EE: { num: '233', name: 'Estonia' },
  SZ: { num: '748', name: 'Eswatini' },
  ET: { num: '231', name: 'Ethiopia' },
  FJ: { num: '242', name: 'Fiji' },
  FI: { num: '246', name: 'Finland' },
  FR: { num: '250', name: 'France' },
  GA: { num: '266', name: 'Gabon' },
  GM: { num: '270', name: 'Gambia' },
  GE: { num: '268', name: 'Georgia' },
  DE: { num: '276', name: 'Germany' },
  GH: { num: '288', name: 'Ghana' },
  GR: { num: '300', name: 'Greece' },
  GL: { num: '304', name: 'Greenland' },
  GT: { num: '320', name: 'Guatemala' },
  GN: { num: '324', name: 'Guinea' },
  GW: { num: '624', name: 'Guinea-Bissau' },
  GY: { num: '328', name: 'Guyana' },
  HT: { num: '332', name: 'Haiti' },
  HN: { num: '340', name: 'Honduras' },
  HK: { num: '344', name: 'Hong Kong', microCoords: [22.3193, 114.1694] },
  HU: { num: '348', name: 'Hungary' },
  IS: { num: '352', name: 'Iceland' },
  IN: { num: '356', name: 'India' },
  ID: { num: '360', name: 'Indonesia' },
  IR: { num: '364', name: 'Iran' },
  IQ: { num: '368', name: 'Iraq' },
  IE: { num: '372', name: 'Ireland' },
  IL: { num: '376', name: 'Israel' },
  IT: { num: '380', name: 'Italy' },
  JM: { num: '388', name: 'Jamaica' },
  JP: { num: '392', name: 'Japan' },
  JO: { num: '400', name: 'Jordan' },
  KZ: { num: '398', name: 'Kazakhstan' },
  KE: { num: '404', name: 'Kenya' },
  KW: { num: '414', name: 'Kuwait' },
  KG: { num: '417', name: 'Kyrgyzstan' },
  LA: { num: '418', name: 'Laos' },
  LV: { num: '428', name: 'Latvia' },
  LB: { num: '422', name: 'Lebanon' },
  LS: { num: '426', name: 'Lesotho' },
  LR: { num: '430', name: 'Liberia' },
  LY: { num: '434', name: 'Libya' },
  LI: { num: '438', name: 'Liechtenstein', microCoords: [47.166, 9.5554] },
  LT: { num: '440', name: 'Lithuania' },
  LU: { num: '442', name: 'Luxembourg' },
  MO: { num: '446', name: 'Macao', microCoords: [22.1987, 113.5439] },
  MG: { num: '450', name: 'Madagascar' },
  MW: { num: '454', name: 'Malawi' },
  MY: { num: '458', name: 'Malaysia' },
  MV: { num: '462', name: 'Maldives', microCoords: [4.1755, 73.5093] },
  ML: { num: '466', name: 'Mali' },
  MT: { num: '470', name: 'Malta', microCoords: [35.9375, 14.3754] },
  MR: { num: '478', name: 'Mauritania' },
  MU: { num: '480', name: 'Mauritius', microCoords: [-20.3484, 57.5522] },
  MX: { num: '484', name: 'Mexico' },
  MD: { num: '498', name: 'Moldova' },
  MC: { num: '492', name: 'Monaco', microCoords: [43.7384, 7.4246] },
  MN: { num: '496', name: 'Mongolia' },
  ME: { num: '499', name: 'Montenegro' },
  MA: { num: '504', name: 'Morocco' },
  MZ: { num: '508', name: 'Mozambique' },
  MM: { num: '104', name: 'Myanmar' },
  NA: { num: '516', name: 'Namibia' },
  NP: { num: '524', name: 'Nepal' },
  NL: { num: '528', name: 'Netherlands' },
  NC: { num: '540', name: 'New Caledonia' },
  NZ: { num: '554', name: 'New Zealand' },
  NI: { num: '558', name: 'Nicaragua' },
  NE: { num: '562', name: 'Niger' },
  NG: { num: '566', name: 'Nigeria' },
  KP: { num: '408', name: 'North Korea' },
  MK: { num: '807', name: 'North Macedonia' },
  NO: { num: '578', name: 'Norway' },
  OM: { num: '512', name: 'Oman' },
  PK: { num: '586', name: 'Pakistan' },
  PS: { num: '275', name: 'Palestine' },
  PA: { num: '591', name: 'Panama' },
  PG: { num: '598', name: 'Papua New Guinea' },
  PY: { num: '600', name: 'Paraguay' },
  PE: { num: '604', name: 'Peru' },
  PH: { num: '608', name: 'Philippines' },
  PL: { num: '616', name: 'Poland' },
  PT: { num: '620', name: 'Portugal' },
  PR: { num: '630', name: 'Puerto Rico' },
  QA: { num: '634', name: 'Qatar' },
  RO: { num: '642', name: 'Romania' },
  RU: { num: '643', name: 'Russia' },
  RW: { num: '646', name: 'Rwanda' },
  SM: { num: '674', name: 'San Marino', microCoords: [43.9424, 12.4578] },
  SA: { num: '682', name: 'Saudi Arabia' },
  SN: { num: '686', name: 'Senegal' },
  RS: { num: '688', name: 'Serbia' },
  SL: { num: '694', name: 'Sierra Leone' },
  SG: { num: '702', name: 'Singapore', microCoords: [1.3521, 103.8198] },
  SK: { num: '703', name: 'Slovakia' },
  SI: { num: '705', name: 'Slovenia' },
  SB: { num: '090', name: 'Solomon Islands' },
  SO: { num: '706', name: 'Somalia' },
  ZA: { num: '710', name: 'South Africa' },
  KR: { num: '410', name: 'South Korea' },
  SS: { num: '728', name: 'South Sudan' },
  ES: { num: '724', name: 'Spain' },
  LK: { num: '144', name: 'Sri Lanka' },
  SD: { num: '729', name: 'Sudan' },
  SR: { num: '740', name: 'Suriname' },
  SE: { num: '752', name: 'Sweden' },
  CH: { num: '756', name: 'Switzerland' },
  SY: { num: '760', name: 'Syria' },
  TW: { num: '158', name: 'Taiwan' },
  TJ: { num: '762', name: 'Tajikistan' },
  TZ: { num: '834', name: 'Tanzania' },
  TH: { num: '764', name: 'Thailand' },
  TL: { num: '626', name: 'Timor-Leste' },
  TG: { num: '768', name: 'Togo' },
  TT: { num: '780', name: 'Trinidad and Tobago' },
  TN: { num: '788', name: 'Tunisia' },
  TR: { num: '792', name: 'Turkey' },
  TM: { num: '795', name: 'Turkmenistan' },
  UG: { num: '800', name: 'Uganda' },
  UA: { num: '804', name: 'Ukraine' },
  AE: { num: '784', name: 'United Arab Emirates' },
  GB: { num: '826', name: 'United Kingdom' },
  US: { num: '840', name: 'United States' },
  UY: { num: '858', name: 'Uruguay' },
  UZ: { num: '860', name: 'Uzbekistan' },
  VU: { num: '548', name: 'Vanuatu' },
  VE: { num: '862', name: 'Venezuela' },
  VN: { num: '704', name: 'Vietnam' },
  YE: { num: '887', name: 'Yemen' },
  ZM: { num: '894', name: 'Zambia' },
  ZW: { num: '716', name: 'Zimbabwe' }
};

export function alpha2ToNumeric(code) {
  const entry = ISO_COUNTRIES[(code || '').toUpperCase()];
  return entry ? entry.num : null;
}

export function getCountryName(code) {
  const upper = (code || '').toUpperCase();
  return ISO_COUNTRIES[upper]?.name || upper;
}

export function getMicrostateCoords(code) {
  const entry = ISO_COUNTRIES[(code || '').toUpperCase()];
  return entry?.microCoords || null;
}

const COUNTRY_NAME_TO_ALPHA2 = (() => {
  const map = new Map();
  for (const [code, entry] of Object.entries(ISO_COUNTRIES)) {
    map.set(entry.name.toLowerCase(), code);
  }
  map.set('usa', 'US');
  map.set('uk', 'GB');
  map.set('czech republic', 'CZ');
  map.set('south korea', 'KR');
  map.set('korea', 'KR');
  return map;
})();

export function getCountriesFromString(countryStr) {
  if (!countryStr || typeof countryStr !== 'string') return [];
  const seen = new Set();
  const result = [];
  for (const part of countryStr.split('/')) {
    const trimmed = part.trim();
    if (!trimmed) continue;
    const upper = trimmed.toUpperCase();
    const code = ISO_COUNTRIES[upper]
      ? upper
      : COUNTRY_NAME_TO_ALPHA2.get(trimmed.toLowerCase());
    if (!code || seen.has(code)) continue;
    seen.add(code);
    result.push({
      code,
      name: ISO_COUNTRIES[code].name,
      flagUrl: `https://cdn.jsdelivr.net/npm/flag-icons@7.3.2/flags/4x3/${code.toLowerCase()}.svg`
    });
  }
  return result;
}
