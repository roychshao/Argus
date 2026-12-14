/**
 * Theme Registry - Export all themes
 * 
 * Every theme has a complete 134-field color configuration
 */

export { gruvboxDark } from './gruvbox-dark';
export { gruvboxLight } from './gruvbox-light';
export { tokyoNight } from './tokyo-night';
export { nord } from './nord';
export { everforest } from './everforest';
export { kanagawa } from './kanagawa';
export { solarizedOsaka } from './solarized-osaka';
export { solarizedLight } from './solarized-light';
export { monokaiPro } from './monokai-pro';
export { dracula } from './dracula';
export { oneDark } from './one-dark';

import { gruvboxDark } from './gruvbox-dark';
import { gruvboxLight } from './gruvbox-light';
import { tokyoNight } from './tokyo-night';
import { nord } from './nord';
import { everforest } from './everforest';
import { kanagawa } from './kanagawa';
import { solarizedOsaka } from './solarized-osaka';
import { solarizedLight } from './solarized-light';
import { monokaiPro } from './monokai-pro';
import { dracula } from './dracula';
import { oneDark } from './one-dark';
import type { ThemeConfig } from '../themes-new';

/**
 * Registry of all themes
 */
export const themes: Record<string, ThemeConfig> = {
  'gruvbox-dark': gruvboxDark,
  'gruvbox-light': gruvboxLight,
  'tokyo-night': tokyoNight,
  'nord': nord,
  'everforest': everforest,
  'kanagawa': kanagawa,
  'solarized-osaka': solarizedOsaka,
  'solarized-light': solarizedLight,
  'monokai-pro': monokaiPro,
  'dracula': dracula,
  'one-dark': oneDark,
};

/**
 * Get all available theme names
 */
export function getThemeNames(): string[] {
  return Object.keys(themes);
}

/**
 * Get theme configuration
 */
export function getTheme(name: string): ThemeConfig | undefined {
  return themes[name];
}
