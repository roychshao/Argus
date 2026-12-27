/**
 * Argus Theme Configuration
 * 
 * All theme color definitions centralized here.
 * Each theme is a ThemeConfig object with all CSS variable values.
 * 
 * Usage:
 * 1. Apply theme: applyTheme('ivory-coffee')
 * 2. Switch theme: applyTheme('dark')
 * 3. Get current theme: getCurrentTheme()
 */

export interface ThemeConfig {
  // ---- Fields & Lines ----
  canvas: string;
  canvasRgb: string;
  surface: string;
  surfaceRgb: string;
  surfaceMuted: string;
  surfaceMutedRgb: string;
  surfaceSubtle: string;          // NEW: extra subtle surface for depth
  surfaceSubtleRgb: string;
  border: string;
  borderRgb: string;
  borderSubtle: string;           // NEW: subtle border variant
  borderSubtleRgb: string;

  // ---- Text ----
  ink: string;
  inkRgb: string;
  inkSoft: string;
  inkSoftRgb: string;
  inkMuted: string;               // NEW: even more muted text
  inkMutedRgb: string;
  inkInverse: string;             // NEW: inverse text for dark-on-light

  // ---- Sidebar ----
  sidebar: string;
  sidebarRgb: string;
  sidebarSurface: string;
  sidebarSurfaceRgb: string;
  sidebarText: string;
  sidebarTextRgb: string;
  sidebarMuted: string;           // NEW: muted sidebar text
  sidebarHover: string;           // NEW: sidebar hover state

  // ---- Accent (primary brand color) ----
  accent: string;
  accentRgb: string;
  accentHover: string;
  accentHoverRgb: string;
  accentSoft: string;
  accentSoftRgb: string;
  accentStrong: string;           // NEW: stronger accent for emphasis
  accentVibrant: string;          // NEW: vibrant accent for highlights

  // ---- Status Colors (semantic) ----
  success: string;
  successRgb: string;
  successSoft: string;
  successSoftRgb: string;
  successStrong?: string;          // NEW: stronger success variant
  
  error: string;
  errorRgb: string;
  errorSoft: string;
  errorSoftRgb: string;
  errorStrong?: string;            // NEW: stronger error variant
  
  running: string;
  runningRgb: string;
  runningSoft: string;
  runningSoftRgb: string;
  runningStrong?: string;          // NEW: stronger running variant
  
  warning: string;
  warningRgb: string;
  warningSoft?: string;            // NEW: warning background
  warningSoftRgb?: string;
  warningStrong?: string;          // NEW: stronger warning variant

  // ---- Info & Neutral ----
  info: string;
  infoRgb: string;
  infoSoft?: string;               // NEW: info background
  infoSoftRgb?: string;
  
  neutral: string;
  neutralRgb: string;
  neutralSoft?: string;            // NEW: neutral background
  neutralSoftRgb?: string;
  
  mutedPurple: string;
  mutedPurpleRgb: string;
  
  // ---- Additional semantic colors ----
  cyan?: string;                   // NEW: cyan for special highlights
  cyanRgb?: string;
  orange?: string;                 // NEW: orange for warnings/active
  orangeRgb?: string;
  pink: string;                   // NEW: pink for special states
  pinkRgb: string;
  teal: string;                   // NEW: teal for accents
  tealRgb: string;

  // Metadata
  name: string;
  description: string;

  // ---- Optional v2-style UI-component fields (only the light themes carry these) ----
  pending?: string;
  pendingRgb?: string;
  buttonPrimary?: string;
  buttonPrimaryRgb?: string;
  buttonSecondary?: string;
  buttonSecondaryRgb?: string;
  cardBg?: string;
  cardBgRgb?: string;
  cardBorder?: string;
  cardBorderRgb?: string;
  inputBg?: string;
  inputBgRgb?: string;
  inputBorder?: string;
  inputBorderRgb?: string;
}

// ============================================================
// Theme: Gruvbox Dark (beige accent)
// ============================================================
const gruvboxDark: ThemeConfig = {
  name: 'gruvbox-dark',
  description: 'Gruvbox dark with gray background, warm and colorful but not too bright',

  // Backgrounds - layered depth
  canvas: '#282828',
  canvasRgb: '40 40 40',
  surface: '#3c3836',
  surfaceRgb: '60 56 54',
  surfaceMuted: '#32302f',
  surfaceMutedRgb: '50 48 47',
  surfaceSubtle: '#3a3a3a',
  surfaceSubtleRgb: '58 58 58',
  
  // Borders - subtle hierarchy
  border: '#504945',
  borderRgb: '80 73 69',
  borderSubtle: '#3c3836',
  borderSubtleRgb: '60 56 54',

  // Text - clear hierarchy
  ink: '#ebdbb2',
  inkRgb: '235 219 178',
  inkSoft: '#a89984',
  inkSoftRgb: '168 153 132',
  inkMuted: '#7c6f64',
  inkMutedRgb: '124 111 100',
  inkInverse: '#282828',

  // Sidebar - distinct from main
  sidebar: '#1d2021',
  sidebarRgb: '29 32 33',
  sidebarSurface: '#3c3836',
  sidebarSurfaceRgb: '60 56 54',
  sidebarText: '#ebdbb2',
  sidebarTextRgb: '235 219 178',
  sidebarMuted: '#a89984',
  sidebarHover: '#3c3836',

  // Accent - cream/beige (primary brand) — beige chosen over orange for eye comfort
  accent: '#ebdbb2',
  accentRgb: '235 219 178',
  accentHover: '#d65d0e',
  accentHoverRgb: '214 93 14',
  accentSoft: '#504945',
  accentSoftRgb: '80 73 69',
  accentStrong: '#ff9000',
  accentVibrant: '#ff6600',

  // Success - bright green (semantic: completed, good)
  success: '#b8bb26',
  successRgb: '184 187 38',
  successSoft: '#3c3836',
  successSoftRgb: '60 56 54',
  successStrong: '#98971a',

  // Error - red (semantic: failed, error)
  error: '#fb4934',
  errorRgb: '251 73 52',
  errorSoft: '#3c3836',
  errorSoftRgb: '60 56 54',
  errorStrong: '#cc241d',

  // Running - yellow (semantic: in progress, active)
  running: '#fabd2f',
  runningRgb: '250 189 47',
  runningSoft: '#3c3836',
  runningSoftRgb: '60 56 54',
  runningStrong: '#d79921',

  // Warning - dark yellow/orange (semantic: caution)
  warning: '#d79921',
  warningRgb: '215 153 33',
  warningSoft: '#3c3836',
  warningSoftRgb: '60 56 54',
  warningStrong: '#b57614',

  // Info - blue (semantic: information, neutral)
  info: '#83a598',
  infoRgb: '131 165 152',
  infoSoft: '#3c3836',
  infoSoftRgb: '60 56 54',

  // Neutral - gray (semantic: disabled, inactive)
  neutral: '#7c6f64',
  neutralRgb: '124 111 100',
  neutralSoft: '#3c3836',
  neutralSoftRgb: '60 56 54',

  mutedPurple: '#d3869b',
  mutedPurpleRgb: '211 134 155',

  // Additional semantic colors
  cyan: '#8ec07c',
  cyanRgb: '142 192 124',
  orange: '#fe8019',
  orangeRgb: '254 128 25',
  pink: '#d3869b',
  pinkRgb: '211 134 155',
  teal: '#83a598',
  tealRgb: '131 165 152',
};

// ============================================================
// Theme: Tokyo Night
// ============================================================
const tokyoNight: ThemeConfig = {
  name: 'tokyo-night',
  description: 'Deep blue-black backgrounds with vibrant neon accents, inspired by Tokyo city lights',

  // Backgrounds - layered depth
  canvas: '#1a1b26',
  canvasRgb: '26 27 38',
  surface: '#24283b',
  surfaceRgb: '36 40 59',
  surfaceMuted: '#1f2335',
  surfaceMutedRgb: '31 35 53',
  surfaceSubtle: '#16161e',
  surfaceSubtleRgb: '22 22 30',
  
  // Borders - subtle hierarchy
  border: '#414868',
  borderRgb: '65 72 104',
  borderSubtle: '#24283b',
  borderSubtleRgb: '36 40 59',

  // Text - clear hierarchy
  ink: '#c0caf5',
  inkRgb: '192 202 245',
  inkSoft: '#a9b1d6',
  inkSoftRgb: '169 177 214',
  inkMuted: '#565f89',
  inkMutedRgb: '86 95 137',
  inkInverse: '#1a1b26',

  // Sidebar - distinct from main
  sidebar: '#16161e',
  sidebarRgb: '22 22 30',
  sidebarSurface: '#24283b',
  sidebarSurfaceRgb: '36 40 59',
  sidebarText: '#c0caf5',
  sidebarTextRgb: '192 202 245',
  sidebarMuted: '#a9b1d6',
  sidebarHover: '#24283b',

  // Accent - vibrant blue (primary brand)
  accent: '#7aa2f7',
  accentRgb: '122 162 247',
  accentHover: '#5d8ad8',
  accentHoverRgb: '93 138 216',
  accentSoft: '#2d3f6b',
  accentSoftRgb: '45 63 107',
  accentStrong: '#5c7fda',
  accentVibrant: '#89a8ff',

  // Success - bright green (semantic: completed, good)
  success: '#9ece6a',
  successRgb: '158 206 106',
  successSoft: '#283530',
  successSoftRgb: '40 53 48',
  successStrong: '#7fb356',

  // Error - red/pink (semantic: failed, error)
  error: '#f7768e',
  errorRgb: '247 118 142',
  errorSoft: '#3d2b35',
  errorSoftRgb: '61 43 53',
  errorStrong: '#d95670',

  // Running - yellow/orange (semantic: in progress, active)
  running: '#e0af68',
  runningRgb: '224 175 104',
  runningSoft: '#3a3428',
  runningSoftRgb: '58 52 40',
  runningStrong: '#c49548',

  // Warning - orange (semantic: caution)
  warning: '#ff9e64',
  warningRgb: '255 158 100',
  warningSoft: '#3a3428',
  warningSoftRgb: '58 52 40',
  warningStrong: '#e6864e',

  // Info - cyan (semantic: information, neutral)
  info: '#7dcfff',
  infoRgb: '125 207 255',
  infoSoft: '#1f2335',
  infoSoftRgb: '31 35 53',

  // Neutral - gray (semantic: disabled, inactive)
  neutral: '#565f89',
  neutralRgb: '86 95 137',
  neutralSoft: '#24283b',
  neutralSoftRgb: '36 40 59',

  mutedPurple: '#bb9af7',
  mutedPurpleRgb: '187 154 247',

  // Additional semantic colors
  cyan: '#7dcfff',
  cyanRgb: '125 207 255',
  orange: '#ff9e64',
  orangeRgb: '255 158 100',
  pink: '#f7768e',
  pinkRgb: '247 118 142',
  teal: '#73daca',
  tealRgb: '115 218 202',
};

// ============================================================
// Theme: Nord
// ============================================================
const nord: ThemeConfig = {
  name: 'nord',
  description: 'Arctic, north-bluish color palette optimized for readability and long-term use',

  // Backgrounds - layered depth
  canvas: '#2e3440',
  canvasRgb: '46 52 64',
  surface: '#3b4252',
  surfaceRgb: '59 66 82',
  surfaceMuted: '#434c5e',
  surfaceMutedRgb: '67 76 94',
  surfaceSubtle: '#3a414e',
  surfaceSubtleRgb: '58 65 78',
  
  // Borders - subtle hierarchy
  border: '#4c566a',
  borderRgb: '76 86 106',
  borderSubtle: '#3b4252',
  borderSubtleRgb: '59 66 82',

  // Text - clear hierarchy
  ink: '#eceff4',
  inkRgb: '236 239 244',
  inkSoft: '#d8dee9',
  inkSoftRgb: '216 222 233',
  inkMuted: '#8fbcbb',
  inkMutedRgb: '143 188 187',
  inkInverse: '#2e3440',

  // Sidebar - distinct from main
  sidebar: '#2e3440',
  sidebarRgb: '46 52 64',
  sidebarSurface: '#3b4252',
  sidebarSurfaceRgb: '59 66 82',
  sidebarText: '#eceff4',
  sidebarTextRgb: '236 239 244',
  sidebarMuted: '#d8dee9',
  sidebarHover: '#434c5e',

  // Accent - frost blue (primary brand)
  accent: '#88c0d0',
  accentRgb: '136 192 208',
  accentHover: '#81a1c1',
  accentHoverRgb: '129 161 193',
  accentSoft: '#434c5e',
  accentSoftRgb: '67 76 94',
  accentStrong: '#5e81ac',
  accentVibrant: '#8fbcbb',

  // Success - aurora green (semantic: completed, good)
  success: '#a3be8c',
  successRgb: '163 190 140',
  successSoft: '#3a4538',
  successSoftRgb: '58 69 56',
  successStrong: '#8ba674',

  // Error - aurora red (semantic: failed, error)
  error: '#bf616a',
  errorRgb: '191 97 106',
  errorSoft: '#4a3538',
  errorSoftRgb: '74 53 56',
  errorStrong: '#a54e56',

  // Running - aurora yellow (semantic: in progress, active)
  running: '#ebcb8b',
  runningRgb: '235 203 139',
  runningSoft: '#4a4438',
  runningSoftRgb: '74 68 56',
  runningStrong: '#c9a96f',

  // Warning - aurora orange (semantic: caution)
  warning: '#d08770',
  warningRgb: '208 135 112',
  warningSoft: '#4a4438',
  warningSoftRgb: '74 68 56',
  warningStrong: '#b8735f',

  // Info - frost cyan (semantic: information, neutral)
  info: '#8fbcbb',
  infoRgb: '143 188 187',
  infoSoft: '#434c5e',
  infoSoftRgb: '67 76 94',

  // Neutral - polar night (semantic: disabled, inactive)
  neutral: '#616e88',
  neutralRgb: '97 110 136',
  neutralSoft: '#3b4252',
  neutralSoftRgb: '59 66 82',

  mutedPurple: '#b48ead',
  mutedPurpleRgb: '180 142 173',

  // Additional semantic colors
  cyan: '#88c0d0',
  cyanRgb: '136 192 208',
  orange: '#d08770',
  orangeRgb: '208 135 112',
  pink: '#bf616a',
  pinkRgb: '191 97 106',
  teal: '#8fbcbb',
  tealRgb: '143 188 187',
};

// ============================================================
// Theme: Everforest (Dark Medium)
// ============================================================
const everforest: ThemeConfig = {
  name: 'everforest',
  description: 'Green-oriented dark theme with comfortable contrast and natural colors',

  // Backgrounds - layered depth
  canvas: '#2d353b',
  canvasRgb: '45 53 59',
  surface: '#343f44',
  surfaceRgb: '52 63 68',
  surfaceMuted: '#3d484d',
  surfaceMutedRgb: '61 72 77',
  surfaceSubtle: '#2b3339',
  surfaceSubtleRgb: '43 51 57',
  
  // Borders - subtle hierarchy
  border: '#475258',
  borderRgb: '71 82 88',
  borderSubtle: '#343f44',
  borderSubtleRgb: '52 63 68',

  // Text - clear hierarchy
  ink: '#d3c6aa',
  inkRgb: '211 198 170',
  inkSoft: '#9da9a0',
  inkSoftRgb: '157 169 160',
  inkMuted: '#859289',
  inkMutedRgb: '133 146 137',
  inkInverse: '#2d353b',

  // Sidebar - distinct from main
  sidebar: '#2b3339',
  sidebarRgb: '43 51 57',
  sidebarSurface: '#343f44',
  sidebarSurfaceRgb: '52 63 68',
  sidebarText: '#d3c6aa',
  sidebarTextRgb: '211 198 170',
  sidebarMuted: '#9da9a0',
  sidebarHover: '#3d484d',

  // Accent - green (primary brand)
  accent: '#a7c080',
  accentRgb: '167 192 128',
  accentHover: '#8da16b',
  accentHoverRgb: '141 161 107',
  accentSoft: '#3f4a3e',
  accentSoftRgb: '63 74 62',
  accentStrong: '#87a060',
  accentVibrant: '#c1d28f',

  // Success - bright green (semantic: completed, good)
  success: '#a7c080',
  successRgb: '167 192 128',
  successSoft: '#3f4a3e',
  successSoftRgb: '63 74 62',
  successStrong: '#87a060',

  // Error - red (semantic: failed, error)
  error: '#e67e80',
  errorRgb: '230 126 128',
  errorSoft: '#4e3e43',
  errorSoftRgb: '78 62 67',
  errorStrong: '#d96468',

  // Running - yellow (semantic: in progress, active)
  running: '#dbbc7f',
  runningRgb: '219 188 127',
  runningSoft: '#4a4940',
  runningSoftRgb: '74 73 64',
  runningStrong: '#c4a567',

  // Warning - orange (semantic: caution)
  warning: '#e69875',
  warningRgb: '230 152 117',
  warningSoft: '#4a4940',
  warningSoftRgb: '74 73 64',
  warningStrong: '#d98360',

  // Info - blue (semantic: information, neutral)
  info: '#7fbbb3',
  infoRgb: '127 187 179',
  infoSoft: '#3d484d',
  infoSoftRgb: '61 72 77',

  // Neutral - gray (semantic: disabled, inactive)
  neutral: '#7a8478',
  neutralRgb: '122 132 120',
  neutralSoft: '#343f44',
  neutralSoftRgb: '52 63 68',

  mutedPurple: '#d699b6',
  mutedPurpleRgb: '214 153 182',

  // Additional semantic colors
  cyan: '#83c092',
  cyanRgb: '131 192 146',
  orange: '#e69875',
  orangeRgb: '230 152 117',
  pink: '#d699b6',
  pinkRgb: '214 153 182',
  teal: '#7fbbb3',
  tealRgb: '127 187 179',
};

// ============================================================
// Theme: Kanagawa (Wave)
// ============================================================
const kanagawa: ThemeConfig = {
  name: 'kanagawa',
  description: 'Dark theme inspired by the great wave off Kanagawa, with deep blue backgrounds',

  // Backgrounds - layered depth
  canvas: '#1f1f28',
  canvasRgb: '31 31 40',
  surface: '#2a2a37',
  surfaceRgb: '42 42 55',
  surfaceMuted: '#22222e',
  surfaceMutedRgb: '34 34 46',
  surfaceSubtle: '#16161d',
  surfaceSubtleRgb: '22 22 29',
  
  // Borders - subtle hierarchy
  border: '#54546d',
  borderRgb: '84 84 109',
  borderSubtle: '#2a2a37',
  borderSubtleRgb: '42 42 55',

  // Text - clear hierarchy
  ink: '#dcd7ba',
  inkRgb: '220 215 186',
  inkSoft: '#c8c093',
  inkSoftRgb: '200 192 147',
  inkMuted: '#727169',
  inkMutedRgb: '114 113 105',
  inkInverse: '#1f1f28',

  // Sidebar - distinct from main
  sidebar: '#16161d',
  sidebarRgb: '22 22 29',
  sidebarSurface: '#2a2a37',
  sidebarSurfaceRgb: '42 42 55',
  sidebarText: '#dcd7ba',
  sidebarTextRgb: '220 215 186',
  sidebarMuted: '#c8c093',
  sidebarHover: '#22222e',

  // Accent - blue (primary brand)
  accent: '#7e9cd8',
  accentRgb: '126 156 216',
  accentHover: '#6b8bc4',
  accentHoverRgb: '107 139 196',
  accentSoft: '#2d3f5a',
  accentSoftRgb: '45 63 90',
  accentStrong: '#5c7fda',
  accentVibrant: '#938aa9',

  // Success - green (semantic: completed, good)
  success: '#98bb6c',
  successRgb: '152 187 108',
  successSoft: '#3a4a38',
  successSoftRgb: '58 74 56',
  successStrong: '#7fa05a',

  // Error - red (semantic: failed, error)
  error: '#c34043',
  errorRgb: '195 64 67',
  errorSoft: '#4a3538',
  errorSoftRgb: '74 53 56',
  errorStrong: '#a83538',

  // Running - orange (semantic: in progress, active)
  running: '#ffa066',
  runningRgb: '255 160 102',
  runningSoft: '#4a4038',
  runningSoftRgb: '74 64 56',
  runningStrong: '#e68a4d',

  // Warning - yellow-orange (semantic: caution)
  warning: '#ffa066',
  warningRgb: '255 160 102',
  warningSoft: '#4a4038',
  warningSoftRgb: '74 64 56',
  warningStrong: '#e68a4d',

  // Info - blue (semantic: information, neutral)
  info: '#7fb4ca',
  infoRgb: '127 180 202',
  infoSoft: '#22222e',
  infoSoftRgb: '34 34 46',

  // Neutral - gray (semantic: disabled, inactive)
  neutral: '#727169',
  neutralRgb: '114 113 105',
  neutralSoft: '#2a2a37',
  neutralSoftRgb: '42 42 55',

  mutedPurple: '#957fb8',
  mutedPurpleRgb: '149 127 184',

  // Additional semantic colors
  cyan: '#7fb4ca',
  cyanRgb: '127 180 202',
  orange: '#ffa066',
  orangeRgb: '255 160 102',
  pink: '#d27e99',
  pinkRgb: '210 126 153',
  teal: '#7aa89c',
  tealRgb: '122 168 156',
};

// ============================================================
// Theme: Gruvbox Light (white background)
// ============================================================
const gruvboxLight: ThemeConfig = {
  name: 'gruvbox-light',
  description: 'Gruvbox light with cream background, warm and comfortable colors',
  
  // Background (white background)
  canvas: '#f9f5d7',
  canvasRgb: '249 245 215',
  surface: '#fbf1c7',
  surfaceRgb: '251 241 199',
  surfaceMuted: '#f2e5bc',
  surfaceMutedRgb: '242 229 188',
  surfaceSubtle: '#ebdbb2',
  surfaceSubtleRgb: '235 219 178',
  
  border: '#d5c4a1',
  borderRgb: '213 196 161',
  borderSubtle: '#ebdbb2',
  borderSubtleRgb: '235 219 178',
  
  // Text (dark)
  ink: '#282828',
  inkRgb: '40 40 40',
  inkSoft: '#3c3836',
  inkSoftRgb: '60 56 54',
  inkMuted: '#7c6f64',
  inkMutedRgb: '124 111 100',
  inkInverse: '#f9f5d7',
  
  // Sidebar (beige)
  sidebar: '#ebdbb2',
  sidebarRgb: '235 219 178',
  sidebarSurface: '#f2e5bc',
  sidebarSurfaceRgb: '242 229 188',
  sidebarText: '#282828',
  sidebarTextRgb: '40 40 40',
  sidebarMuted: '#7c6f64',
  sidebarHover: '#d5c4a1',
  
  // Accent (tea-brown green)
  accent: '#689d6a',
  accentRgb: '104 157 106',
  accentHover: '#557e55',
  accentHoverRgb: '85 126 85',
  accentSoft: '#f2e5bc',
  accentSoftRgb: '242 229 188',
  accentStrong: '#458588',
  accentVibrant: '#b8bb26',
  
  // Status
  success: '#98971a',
  successRgb: '152 151 26',
  error: '#cc241d',
  errorRgb: '204 36 29',
  running: '#458588',
  runningRgb: '69 133 136',
  warning: '#d79921',
  warningRgb: '215 153 33',
  pending: '#b16286',
  pendingRgb: '177 98 134',
  
  // UI components
  buttonPrimary: '#689d6a',
  buttonPrimaryRgb: '104 157 106',
  buttonSecondary: '#fbf1c7',
  buttonSecondaryRgb: '251 241 199',
  cardBg: '#fbf1c7',
  cardBgRgb: '251 241 199',
  cardBorder: '#d5c4a1',
  cardBorderRgb: '213 196 161',
  inputBg: '#f9f5d7',
  inputBgRgb: '249 245 215',
  inputBorder: '#d5c4a1',
  inputBorderRgb: '213 196 161',
  
  // Extras
  pink: '#b16286',
  pinkRgb: '177 98 134',
  teal: '#689d6a',
  tealRgb: '104 157 106',

  // ---- runtime-consumed fields (v2 themes/gruvbox-light.ts authoritative light values) ----
  successSoft: '#fbf1c7',
  successSoftRgb: '251 241 199',
  errorSoft: '#fbf1c7',
  errorSoftRgb: '251 241 199',
  runningSoft: '#fbf1c7',
  runningSoftRgb: '251 241 199',
  info: '#458588',
  infoRgb: '69 133 136',
  neutral: '#7c6f64',
  neutralRgb: '124 111 100',
  mutedPurple: '#b16286',
  mutedPurpleRgb: '177 98 134',
};

// ============================================================
// Theme: Solarized Light (white background)
// ============================================================
const solarizedLight: ThemeConfig = {
  name: 'solarized-light',
  description: 'Solarized light theme with precise cyan and olive accents on a warm white background',
  
  // Background (white background)
  canvas: '#fdf6e3',
  canvasRgb: '253 246 227',
  surface: '#eee8d5',
  surfaceRgb: '238 232 213',
  surfaceMuted: '#e8dfc4',
  surfaceMutedRgb: '232 223 196',
  surfaceSubtle: '#d6cdb0',
  surfaceSubtleRgb: '214 205 176',
  
  border: '#93a1a1',
  borderRgb: '147 161 161',
  borderSubtle: '#eee8d5',
  borderSubtleRgb: '238 232 213',
  
  // Text (dark)
  ink: '#657b83',
  inkRgb: '101 123 131',
  inkSoft: '#586e75',
  inkSoftRgb: '88 110 117',
  inkMuted: '#839496',
  inkMutedRgb: '131 148 150',
  inkInverse: '#fdf6e3',
  
  // Sidebar (white background)
  sidebar: '#eee8d5',
  sidebarRgb: '238 232 213',
  sidebarSurface: '#e8dfc4',
  sidebarSurfaceRgb: '232 223 196',
  sidebarText: '#657b83',
  sidebarTextRgb: '101 123 131',
  sidebarMuted: '#839496',
  sidebarHover: '#d6cdb0',
  
  // Accent (blue)
  accent: '#268bd2',
  accentRgb: '38 139 210',
  accentHover: '#2076b8',
  accentHoverRgb: '32 118 184',
  accentSoft: '#eee8d5',
  accentSoftRgb: '238 232 213',
  accentStrong: '#2aa198',
  accentVibrant: '#268bd2',
  
  // Status
  success: '#859900',
  successRgb: '133 153 0',
  error: '#dc322f',
  errorRgb: '220 50 47',
  running: '#268bd2',
  runningRgb: '38 139 210',
  warning: '#b58900',
  warningRgb: '181 137 0',
  pending: '#6c71c4',
  pendingRgb: '108 113 196',
  
  // UI components
  buttonPrimary: '#268bd2',
  buttonPrimaryRgb: '38 139 210',
  buttonSecondary: '#eee8d5',
  buttonSecondaryRgb: '238 232 213',
  cardBg: '#eee8d5',
  cardBgRgb: '238 232 213',
  cardBorder: '#93a1a1',
  cardBorderRgb: '147 161 161',
  inputBg: '#fdf6e3',
  inputBgRgb: '253 246 227',
  inputBorder: '#93a1a1',
  inputBorderRgb: '147 161 161',
  
  // Extras
  pink: '#d33682',
  pinkRgb: '211 54 130',
  teal: '#2aa198',
  tealRgb: '42 161 152',

  // ---- runtime-consumed fields (v2 themes/solarized-light.ts authoritative light values) ----
  successSoft: '#eee8d5',
  successSoftRgb: '238 232 213',
  errorSoft: '#eee8d5',
  errorSoftRgb: '238 232 213',
  runningSoft: '#eee8d5',
  runningSoftRgb: '238 232 213',
  info: '#2aa198',
  infoRgb: '42 161 152',
  neutral: '#839496',
  neutralRgb: '131 148 150',
  mutedPurple: '#6c71c4',
  mutedPurpleRgb: '108 113 196',
};

// ============================================================
// Theme: Solarized Osaka
// ============================================================
const solarizedOsaka: ThemeConfig = {
  name: 'solarized-osaka',
  description: 'Dark variant of Solarized with teal and olive accents, precise and crafted',

  // Backgrounds - layered depth
  canvas: '#00141a',
  canvasRgb: '0 20 26',
  surface: '#00212b',
  surfaceRgb: '0 33 43',
  surfaceMuted: '#002831',
  surfaceMutedRgb: '0 40 49',
  surfaceSubtle: '#001a21',
  surfaceSubtleRgb: '0 26 33',
  
  // Borders - subtle hierarchy
  border: '#0d4b5e',
  borderRgb: '13 75 94',
  borderSubtle: '#00212b',
  borderSubtleRgb: '0 33 43',

  // Text - clear hierarchy
  ink: '#ebcb8b',
  inkRgb: '235 203 139',
  inkSoft: '#95a7b3',
  inkSoftRgb: '149 167 179',
  inkMuted: '#657b83',
  inkMutedRgb: '101 123 131',
  inkInverse: '#00141a',

  // Sidebar - distinct from main
  sidebar: '#00141a',
  sidebarRgb: '0 20 26',
  sidebarSurface: '#00212b',
  sidebarSurfaceRgb: '0 33 43',
  sidebarText: '#ebcb8b',
  sidebarTextRgb: '235 203 139',
  sidebarMuted: '#95a7b3',
  sidebarHover: '#002831',

  // Accent - teal (primary brand)
  accent: '#2aa298',
  accentRgb: '42 162 152',
  accentHover: '#23857d',
  accentHoverRgb: '35 133 125',
  accentSoft: '#1a4a47',
  accentSoftRgb: '26 74 71',
  accentStrong: '#1f7a72',
  accentVibrant: '#35b8ad',

  // Success - green (semantic: completed, good)
  success: '#859900',
  successRgb: '133 153 0',
  successSoft: '#2d3a1f',
  successSoftRgb: '45 58 31',
  successStrong: '#6b7a00',

  // Error - red (semantic: failed, error)
  error: '#dc322f',
  errorRgb: '220 50 47',
  errorSoft: '#4a2828',
  errorSoftRgb: '74 40 40',
  errorStrong: '#c12a27',

  // Running - yellow (semantic: in progress, active)
  running: '#b58900',
  runningRgb: '181 137 0',
  runningSoft: '#4a3d1f',
  runningSoftRgb: '74 61 31',
  runningStrong: '#997400',

  // Warning - orange (semantic: caution)
  warning: '#cb4b16',
  warningRgb: '203 75 22',
  warningSoft: '#4a3028',
  warningSoftRgb: '74 48 40',
  warningStrong: '#ad3f12',

  // Info - blue (semantic: information, neutral)
  info: '#268bd2',
  infoRgb: '38 139 210',
  infoSoft: '#002831',
  infoSoftRgb: '0 40 49',

  // Neutral - gray (semantic: disabled, inactive)
  neutral: '#657b83',
  neutralRgb: '101 123 131',
  neutralSoft: '#00212b',
  neutralSoftRgb: '0 33 43',

  mutedPurple: '#6c71c4',
  mutedPurpleRgb: '108 113 196',

  // Additional semantic colors
  cyan: '#2aa198',
  cyanRgb: '42 161 152',
  orange: '#cb4b16',
  orangeRgb: '203 75 22',
  pink: '#d33682',
  pinkRgb: '211 54 130',
  teal: '#2aa198',
  tealRgb: '42 161 152',
};

// ============================================================
// Theme: Monokai Pro
// ============================================================
const monokaiPro: ThemeConfig = {
  name: 'monokai-pro',
  description: 'Modern Monokai with refined contrast and vibrant syntax colors',

  // Backgrounds - layered depth
  canvas: '#2d2a2e',
  canvasRgb: '45 42 46',
  surface: '#403e41',
  surfaceRgb: '64 62 65',
  surfaceMuted: '#363437',
  surfaceMutedRgb: '54 52 55',
  surfaceSubtle: '#221f22',
  surfaceSubtleRgb: '34 31 34',
  
  // Borders - subtle hierarchy
  border: '#575b60',
  borderRgb: '87 91 96',
  borderSubtle: '#403e41',
  borderSubtleRgb: '64 62 65',

  // Text - clear hierarchy
  ink: '#fcfcfa',
  inkRgb: '252 252 250',
  inkSoft: '#939293',
  inkSoftRgb: '147 146 147',
  inkMuted: '#727072',
  inkMutedRgb: '114 112 114',
  inkInverse: '#2d2a2e',

  // Sidebar - distinct from main
  sidebar: '#221f22',
  sidebarRgb: '34 31 34',
  sidebarSurface: '#403e41',
  sidebarSurfaceRgb: '64 62 65',
  sidebarText: '#fcfcfa',
  sidebarTextRgb: '252 252 250',
  sidebarMuted: '#939293',
  sidebarHover: '#363437',

  // Accent - yellow (primary brand)
  accent: '#ffd866',
  accentRgb: '255 216 102',
  accentHover: '#ebc65a',
  accentHoverRgb: '235 198 90',
  accentSoft: '#4a4548',
  accentSoftRgb: '74 69 72',
  accentStrong: '#e6c35a',
  accentVibrant: '#ffe88a',

  // Success - green (semantic: completed, good)
  success: '#a9dc76',
  successRgb: '169 220 118',
  successSoft: '#3d4a38',
  successSoftRgb: '61 74 56',
  successStrong: '#8fc95e',

  // Error - pink (semantic: failed, error)
  error: '#ff6188',
  errorRgb: '255 97 136',
  errorSoft: '#4a3540',
  errorSoftRgb: '74 53 64',
  errorStrong: '#e64a70',

  // Running - orange (semantic: in progress, active)
  running: '#fc9867',
  runningRgb: '252 152 103',
  runningSoft: '#4a4538',
  runningSoftRgb: '74 69 56',
  runningStrong: '#e68352',

  // Warning - orange (semantic: caution)
  warning: '#fc9867',
  warningRgb: '252 152 103',
  warningSoft: '#4a4538',
  warningSoftRgb: '74 69 56',
  warningStrong: '#e68352',

  // Info - cyan (semantic: information, neutral)
  info: '#78dce8',
  infoRgb: '120 220 232',
  infoSoft: '#363437',
  infoSoftRgb: '54 52 55',

  // Neutral - gray (semantic: disabled, inactive)
  neutral: '#727072',
  neutralRgb: '114 112 114',
  neutralSoft: '#403e41',
  neutralSoftRgb: '64 62 65',

  mutedPurple: '#ab9df2',
  mutedPurpleRgb: '171 157 242',

  // Additional semantic colors
  cyan: '#78dce8',
  cyanRgb: '120 220 232',
  orange: '#fc9867',
  orangeRgb: '252 152 103',
  pink: '#ff6188',
  pinkRgb: '255 97 136',
  teal: '#78dce8',
  tealRgb: '120 220 232',
};

// ============================================================
// Theme: Dracula
// ============================================================
const dracula: ThemeConfig = {
  name: 'dracula',
  description: 'Dark theme with vibrant colors optimized for readability',

  // Backgrounds - layered depth
  canvas: '#282a36',
  canvasRgb: '40 42 54',
  surface: '#343746',
  surfaceRgb: '52 55 70',
  surfaceMuted: '#2d2f3c',
  surfaceMutedRgb: '45 47 60',
  surfaceSubtle: '#21222c',
  surfaceSubtleRgb: '33 34 44',
  
  // Borders - subtle hierarchy
  border: '#44475a',
  borderRgb: '68 71 90',
  borderSubtle: '#343746',
  borderSubtleRgb: '52 55 70',

  // Text - clear hierarchy
  ink: '#f8f8f2',
  inkRgb: '248 248 242',
  inkSoft: '#6272a4',
  inkSoftRgb: '98 114 164',
  inkMuted: '#44475a',
  inkMutedRgb: '68 71 90',
  inkInverse: '#282a36',

  // Sidebar - distinct from main
  sidebar: '#21222c',
  sidebarRgb: '33 34 44',
  sidebarSurface: '#343746',
  sidebarSurfaceRgb: '52 55 70',
  sidebarText: '#f8f8f2',
  sidebarTextRgb: '248 248 242',
  sidebarMuted: '#6272a4',
  sidebarHover: '#2d2f3c',

  // Accent - purple (primary brand)
  accent: '#bd93f9',
  accentRgb: '189 147 249',
  accentHover: '#a678e8',
  accentHoverRgb: '166 120 232',
  accentSoft: '#3d3654',
  accentSoftRgb: '61 54 84',
  accentStrong: '#9867f0',
  accentVibrant: '#d6bcff',

  // Success - green (semantic: completed, good)
  success: '#50fa7b',
  successRgb: '80 250 123',
  successSoft: '#2d4a38',
  successSoftRgb: '45 74 56',
  successStrong: '#3ae666',

  // Error - red (semantic: failed, error)
  error: '#ff5555',
  errorRgb: '255 85 85',
  errorSoft: '#4a3540',
  errorSoftRgb: '74 53 64',
  errorStrong: '#e63e3e',

  // Running - yellow (semantic: in progress, active)
  running: '#f1fa8c',
  runningRgb: '241 250 140',
  runningSoft: '#4a4a38',
  runningSoftRgb: '74 74 56',
  runningStrong: '#e6f07a',

  // Warning - orange (semantic: caution)
  warning: '#ffb86c',
  warningRgb: '255 184 108',
  warningSoft: '#4a4438',
  warningSoftRgb: '74 68 56',
  warningStrong: '#e6a35e',

  // Info - cyan (semantic: information, neutral)
  info: '#8be9fd',
  infoRgb: '139 233 253',
  infoSoft: '#2d2f3c',
  infoSoftRgb: '45 47 60',

  // Neutral - gray (semantic: disabled, inactive)
  neutral: '#6272a4',
  neutralRgb: '98 114 164',
  neutralSoft: '#343746',
  neutralSoftRgb: '52 55 70',

  mutedPurple: '#ff79c6',
  mutedPurpleRgb: '255 121 198',

  // Additional semantic colors
  cyan: '#8be9fd',
  cyanRgb: '139 233 253',
  orange: '#ffb86c',
  orangeRgb: '255 184 108',
  pink: '#ff79c6',
  pinkRgb: '255 121 198',
  teal: '#8be9fd',
  tealRgb: '139 233 253',
};

// ============================================================
// Theme: One Dark
// ============================================================
const oneDark: ThemeConfig = {
  name: 'one-dark',
  description: 'Atom One Dark theme with balanced contrast and subtle colors',

  // Backgrounds - layered depth
  canvas: '#282c34',
  canvasRgb: '40 44 52',
  surface: '#323842',
  surfaceRgb: '50 56 66',
  surfaceMuted: '#2c313c',
  surfaceMutedRgb: '44 49 60',
  surfaceSubtle: '#21252b',
  surfaceSubtleRgb: '33 37 43',
  
  // Borders - subtle hierarchy
  border: '#3e4451',
  borderRgb: '62 68 81',
  borderSubtle: '#323842',
  borderSubtleRgb: '50 56 66',

  // Text - clear hierarchy
  ink: '#abb2bf',
  inkRgb: '171 178 191',
  inkSoft: '#5c6370',
  inkSoftRgb: '92 99 112',
  inkMuted: '#4b5263',
  inkMutedRgb: '75 82 99',
  inkInverse: '#282c34',

  // Sidebar - distinct from main
  sidebar: '#21252b',
  sidebarRgb: '33 37 43',
  sidebarSurface: '#323842',
  sidebarSurfaceRgb: '50 56 66',
  sidebarText: '#abb2bf',
  sidebarTextRgb: '171 178 191',
  sidebarMuted: '#5c6370',
  sidebarHover: '#2c313c',

  // Accent - blue (primary brand)
  accent: '#61afef',
  accentRgb: '97 175 239',
  accentHover: '#4a9fdf',
  accentHoverRgb: '74 159 223',
  accentSoft: '#3d4a5c',
  accentSoftRgb: '61 74 92',
  accentStrong: '#3a8fd9',
  accentVibrant: '#78bfff',

  // Success - green (semantic: completed, good)
  success: '#98c379',
  successRgb: '152 195 121',
  successSoft: '#3a4a3d',
  successSoftRgb: '58 74 61',
  successStrong: '#7fb362',

  // Error - red (semantic: failed, error)
  error: '#e06c75',
  errorRgb: '224 108 117',
  errorSoft: '#4a3d42',
  errorSoftRgb: '74 61 66',
  errorStrong: '#d94f5c',

  // Running - yellow (semantic: in progress, active)
  running: '#e5c07b',
  runningRgb: '229 192 123',
  runningSoft: '#4a4438',
  runningSoftRgb: '74 68 56',
  runningStrong: '#d4af5f',

  // Warning - orange (semantic: caution)
  warning: '#d19a66',
  warningRgb: '209 154 102',
  warningSoft: '#4a4038',
  warningSoftRgb: '74 64 56',
  warningStrong: '#c78a4f',

  // Info - cyan (semantic: information, neutral)
  info: '#56b6c2',
  infoRgb: '86 182 194',
  infoSoft: '#2c313c',
  infoSoftRgb: '44 49 60',

  // Neutral - gray (semantic: disabled, inactive)
  neutral: '#5c6370',
  neutralRgb: '92 99 112',
  neutralSoft: '#323842',
  neutralSoftRgb: '50 56 66',

  mutedPurple: '#c678dd',
  mutedPurpleRgb: '198 120 221',

  // Additional semantic colors
  cyan: '#56b6c2',
  cyanRgb: '86 182 194',
  orange: '#d19a66',
  orangeRgb: '209 154 102',
  pink: '#c678dd',
  pinkRgb: '198 120 221',
  teal: '#56b6c2',
  tealRgb: '86 182 194',
};


// ============================================================
// Ivory Coffee — pure white canvas with coffee-brown and
// light-beige accents (default theme). Built on gruvbox-light
// tokens with the ivory/coffee palette overrides.
// ============================================================
const ivoryCoffee: ThemeConfig = {
  ...gruvboxLight,
  name: 'ivory-coffee',
  description: 'Pure white canvas with coffee-brown and light-beige accents',

  canvas: '#ffffff',
  canvasRgb: '255 255 255',
  surface: '#f7f1e3',
  surfaceRgb: '247 241 227',
  surfaceMuted: '#efe6d5',
  surfaceMutedRgb: '239 230 213',
  border: '#e6dcc8',
  borderRgb: '230 220 200',
  ink: '#3e2f23',
  inkRgb: '62 47 35',
  inkSoft: '#5c4f40',
  inkSoftRgb: '92 79 64',
  inkMuted: '#7a6a58',
  inkMutedRgb: '122 106 88',
  accent: '#6f4e37',
  accentRgb: '111 78 55',
  accentHover: '#5d4130',
  accentHoverRgb: '93 65 48',
  accentSoft: '#f0e6d8',
  accentSoftRgb: '240 230 216',
  sidebar: '#f3ecdf',
  sidebarRgb: '243 236 223',
  sidebarSurface: '#efe6d5',
  sidebarSurfaceRgb: '239 230 213',
  sidebarText: '#3e2f23',
  sidebarTextRgb: '62 47 35',
  sidebarMuted: '#7a6a58',
  sidebarHover: '#e6dcc8',
};

const sageLight: ThemeConfig = {
  ...ivoryCoffee,
  name: 'sage-light',
  description: 'White canvas with a calm sage-green accent',
  canvas: '#ffffff', canvasRgb: '255 255 255',
  surface: '#f4f7f1', surfaceRgb: '244 247 241',
  surfaceMuted: '#e9efe4', surfaceMutedRgb: '233 239 228',
  border: '#d4ddcc', borderRgb: '212 221 204',
  ink: '#2f3a2c', inkRgb: '47 58 44',
  inkSoft: '#4a5746', inkSoftRgb: '74 87 70',
  inkMuted: '#6a7564', inkMutedRgb: '106 117 100',
  accent: '#5f7a5a', accentRgb: '95 122 90',
  accentHover: '#4e664a', accentHoverRgb: '78 102 74',
  accentSoft: '#e6ede2', accentSoftRgb: '230 237 226',
  sidebar: '#eef3ea', sidebarRgb: '238 243 234',
  sidebarSurface: '#e2eadf', sidebarSurfaceRgb: '226 234 223',
  sidebarText: '#2f3a2c', sidebarTextRgb: '47 58 44',
  sidebarMuted: '#6a7564',
  sidebarHover: '#d8e2d2',
};

const oceanLight: ThemeConfig = {
  ...ivoryCoffee,
  name: 'ocean-light',
  description: 'White canvas with a cool teal-blue accent',
  canvas: '#ffffff', canvasRgb: '255 255 255',
  surface: '#f2f7fa', surfaceRgb: '242 247 250',
  surfaceMuted: '#e4eef4', surfaceMutedRgb: '228 238 244',
  border: '#c9dce6', borderRgb: '201 220 230',
  ink: '#22333f', inkRgb: '34 51 63',
  inkSoft: '#3d5261', inkSoftRgb: '61 82 97',
  inkMuted: '#5d7280', inkMutedRgb: '93 114 128',
  accent: '#2f6f8f', accentRgb: '47 111 143',
  accentHover: '#265a75', accentHoverRgb: '38 90 117',
  accentSoft: '#e0edf3', accentSoftRgb: '224 237 243',
  sidebar: '#eaf2f7', sidebarRgb: '234 242 247',
  sidebarSurface: '#dceaf1', sidebarSurfaceRgb: '220 234 241',
  sidebarText: '#22333f', sidebarTextRgb: '34 51 63',
  sidebarMuted: '#5d7280',
  sidebarHover: '#cfe0ea',
};

const roseLight: ThemeConfig = {
  ...ivoryCoffee,
  name: 'rose-light',
  description: 'White canvas with a soft rose accent',
  canvas: '#ffffff', canvasRgb: '255 255 255',
  surface: '#fbf4f5', surfaceRgb: '251 244 245',
  surfaceMuted: '#f4e7ea', surfaceMutedRgb: '244 231 234',
  border: '#e6ccd2', borderRgb: '230 204 210',
  ink: '#3f2a30', inkRgb: '63 42 48',
  inkSoft: '#5c424a', inkSoftRgb: '92 66 74',
  inkMuted: '#7a5f68', inkMutedRgb: '122 95 104',
  accent: '#b05a6a', accentRgb: '176 90 106',
  accentHover: '#954856', accentHoverRgb: '149 72 86',
  accentSoft: '#f6e4e8', accentSoftRgb: '246 228 232',
  sidebar: '#f9eef0', sidebarRgb: '249 238 240',
  sidebarSurface: '#f3e0e4', sidebarSurfaceRgb: '243 224 228',
  sidebarText: '#3f2a30', sidebarTextRgb: '63 42 48',
  sidebarMuted: '#7a5f68',
  sidebarHover: '#ecd2d8',
};

// ============================================================
// Theme Registry
// ============================================================
export const themes: Record<string, ThemeConfig> = {
  'ivory-coffee': ivoryCoffee,
  'sage-light': sageLight,
  'ocean-light': oceanLight,
  'rose-light': roseLight,
  'gruvbox-dark': gruvboxDark,
  'tokyo-night': tokyoNight,
  'nord': nord,
  'everforest': everforest,
  'kanagawa': kanagawa,
  'solarized-osaka': solarizedOsaka,
  'monokai-pro': monokaiPro,
  'dracula': dracula,
  'one-dark': oneDark,
  'gruvbox-light': gruvboxLight,
  'solarized-light': solarizedLight,
};

// ============================================================
// Theme Application
// ============================================================

/**
 * Apply theme configuration to CSS variables
 */
function applyThemeToCSS(theme: ThemeConfig): void {
  const root = document.documentElement;
  
  // Fields & Lines
  root.style.setProperty('--color-canvas', theme.canvas);
  root.style.setProperty('--color-canvas-rgb', theme.canvasRgb);
  root.style.setProperty('--color-surface', theme.surface);
  root.style.setProperty('--color-surface-rgb', theme.surfaceRgb);
  root.style.setProperty('--color-surface-muted', theme.surfaceMuted);
  root.style.setProperty('--color-surface-muted-rgb', theme.surfaceMutedRgb);
  root.style.setProperty('--color-border', theme.border);
  root.style.setProperty('--color-border-rgb', theme.borderRgb);

  // Text
  root.style.setProperty('--color-ink', theme.ink);
  root.style.setProperty('--color-ink-rgb', theme.inkRgb);
  root.style.setProperty('--color-ink-soft', theme.inkSoft);
  root.style.setProperty('--color-ink-soft-rgb', theme.inkSoftRgb);

  // Sidebar
  root.style.setProperty('--color-sidebar', theme.sidebar);
  root.style.setProperty('--color-sidebar-rgb', theme.sidebarRgb);
  root.style.setProperty('--color-sidebar-surface', theme.sidebarSurface);
  root.style.setProperty('--color-sidebar-surface-rgb', theme.sidebarSurfaceRgb);
  root.style.setProperty('--color-sidebar-text', theme.sidebarText);
  root.style.setProperty('--color-sidebar-text-rgb', theme.sidebarTextRgb);

  // Accent
  root.style.setProperty('--color-accent', theme.accent);
  root.style.setProperty('--color-accent-rgb', theme.accentRgb);
  root.style.setProperty('--color-accent-hover', theme.accentHover);
  root.style.setProperty('--color-accent-hover-rgb', theme.accentHoverRgb);
  root.style.setProperty('--color-accent-soft', theme.accentSoft);
  root.style.setProperty('--color-accent-soft-rgb', theme.accentSoftRgb);

  // Status
  root.style.setProperty('--color-success', theme.success);
  root.style.setProperty('--color-success-rgb', theme.successRgb);
  root.style.setProperty('--color-success-soft', theme.successSoft);
  root.style.setProperty('--color-success-soft-rgb', theme.successSoftRgb);
  root.style.setProperty('--color-error', theme.error);
  root.style.setProperty('--color-error-rgb', theme.errorRgb);
  root.style.setProperty('--color-error-soft', theme.errorSoft);
  root.style.setProperty('--color-error-soft-rgb', theme.errorSoftRgb);
  root.style.setProperty('--color-running', theme.running);
  root.style.setProperty('--color-running-rgb', theme.runningRgb);
  root.style.setProperty('--color-running-soft', theme.runningSoft);
  root.style.setProperty('--color-running-soft-rgb', theme.runningSoftRgb);
  root.style.setProperty('--color-warning', theme.warning);
  root.style.setProperty('--color-warning-rgb', theme.warningRgb);

  // Semantics
  root.style.setProperty('--color-info', theme.info);
  root.style.setProperty('--color-info-rgb', theme.infoRgb);
  root.style.setProperty('--color-neutral', theme.neutral);
  root.style.setProperty('--color-neutral-rgb', theme.neutralRgb);
  root.style.setProperty('--color-muted-purple', theme.mutedPurple);
  root.style.setProperty('--color-muted-purple-rgb', theme.mutedPurpleRgb);
}

// ============================================================
// Public API
// ============================================================

let currentThemeName = 'gruvbox-dark';

/**
 * Apply specified theme
 * @param themeName Theme name ('gruvbox-dark' | 'tokyo-night' | 'nord' | 'everforest' | 'kanagawa' | 'solarized-osaka' | 'monokai-pro' | 'dracula' | 'one-dark')
 */
export function applyTheme(themeName: string): void {
  const theme = themes[themeName];
  if (!theme) {
    console.warn(`Theme "${themeName}" not found, falling back to gruvbox-dark`);
    applyThemeToCSS(gruvboxDark);
    currentThemeName = 'gruvbox-dark';
    return;
  }
  
  applyThemeToCSS(theme);
  currentThemeName = themeName;
  
  // Save to localStorage for next load
  try {
    localStorage.setItem('argus-theme', themeName);
  } catch (e) {
    // localStorage unavailable (private mode, etc), ignore
  }
}

/**
 * Get current theme name
 */
export function getCurrentTheme(): string {
  return currentThemeName;
}

/**
 * Get all available themes
 */
export function getAvailableThemes(): string[] {
  return Object.keys(themes);
}

/**
 * Restore theme from localStorage (call on app startup)
 */
export function restoreTheme(): void {
  try {
    const savedTheme = localStorage.getItem('argus-theme');
    if (savedTheme && themes[savedTheme]) {
      applyTheme(savedTheme);
    } else {
      // Default theme
      applyTheme('ivory-coffee');
    }
  } catch (e) {
    // localStorage unavailable, use default theme
    applyTheme('ivory-coffee');
  }
}
