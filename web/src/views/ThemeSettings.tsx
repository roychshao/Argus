import { useState } from "react";
import { themes, applyTheme, getCurrentTheme } from "../themes";

export default function ThemeSettings() {
  const currentTheme = getCurrentTheme();
  const [selectedTheme, setSelectedTheme] = useState(currentTheme);

  const handleThemeChange = (themeName: string) => {
    setSelectedTheme(themeName);
    applyTheme(themeName);
  };

  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold mb-2">Theme Settings</h1>
      <p className="text-ink-soft mb-6">
        Choose a color theme for the Argus interface. All themes are based on popular
        editor color schemes.
      </p>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {Object.entries(themes).map(([name, theme]) => (
          <button
            key={name}
            onClick={() => handleThemeChange(name)}
            className={`card p-4 text-left transition-all hover:shadow-md ${
              selectedTheme === name
                ? "ring-2 ring-accent"
                : ""
            }`}
          >
            <div className="flex items-center gap-3 mb-3">
              {/* Theme preview */}
              <div
                className="w-12 h-12 rounded border"
                style={{
                  background: `linear-gradient(135deg, ${theme.canvas} 0%, ${theme.surface} 100%)`,
                  borderColor: theme.border,
                }}
              >
                <div
                  className="w-3 h-3 rounded-full m-2"
                  style={{ background: theme.accent }}
                />
              </div>
              <div>
                <h3 className="font-semibold">{theme.name}</h3>
                <p className="text-xs text-ink-soft">{theme.description}</p>
              </div>
            </div>

            {/* Color swatches */}
            <div className="flex gap-1 mt-2">
              <div
                className="w-6 h-6 rounded border"
                style={{ background: theme.canvas, borderColor: theme.border }}
                title={`Canvas: ${theme.canvas}`}
              />
              <div
                className="w-6 h-6 rounded border"
                style={{ background: theme.surface, borderColor: theme.border }}
                title={`Surface: ${theme.surface}`}
              />
              <div
                className="w-6 h-6 rounded border"
                style={{ background: theme.accent, borderColor: theme.border }}
                title={`Accent: ${theme.accent}`}
              />
              <div
                className="w-6 h-6 rounded border"
                style={{ background: theme.success, borderColor: theme.border }}
                title={`Success: ${theme.success}`}
              />
              <div
                className="w-6 h-6 rounded border"
                style={{ background: theme.error, borderColor: theme.border }}
                title={`Error: ${theme.error}`}
              />
            </div>

            {selectedTheme === name && (
              <div className="mt-2 text-xs text-accent font-semibold">
                ✓ Current theme
              </div>
            )}
          </button>
        ))}
      </div>
    </div>
  );
}
