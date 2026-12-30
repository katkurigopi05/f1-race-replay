// Colours for each car: the team's own colour from the timing data, plus a second and third
// colour that suit the team, and a helmet that tells team mates apart.

// Matched against the team name in this order. Colours only, no logos.
const TEAM_SCHEMES = Object.freeze([
  // part of the team name, trim, accent
  ["racing bulls", 0x10182e, 0xf4f6f8],
  ["red bull", 0x0b1026, 0xffc906],
  ["ferrari", 0x141417, 0xffe500],
  ["mercedes", 0x0a0b0d, 0xc8ced4],
  ["mclaren", 0x16181c, 0x47c7fc],
  ["aston martin", 0x08201b, 0xcedc00],
  ["alpine", 0x0b1024, 0xff87bc],
  ["williams", 0x041e42, 0xf2f5f7],
  ["haas", 0x101114, 0xe6002b],
  ["sauber", 0x0e0f11, 0xf2f5f7],
  ["alfa romeo", 0x0e0f11, 0xf2f5f7],
  ["alphatauri", 0x14213d, 0xf4f6f8],
  ["toro rosso", 0x14213d, 0xe6002b],
  ["renault", 0x111214, 0xf4f6f8],
  ["racing point", 0x12284b, 0xf4f6f8],
  ["force india", 0x12284b, 0xf4f6f8],
  ["audi", 0x101113, 0xe6002b],
  ["cadillac", 0x0c0d0f, 0xf4f6f8],
]);
const DEFAULT_TRIM = 0x111318;
const DEFAULT_ACCENT = 0xf4f6f8;
const HELMETS = Object.freeze([0xf2f4f6, 0xffd21f, 0x16a3ff, 0xff5a1f, 0x35d07f, 0xe0218a, 0x1b1d22, 0xb9f227]);

/**
 * @param {{team?: string, color?: string}} driver
 * @param {number} index place in the driver list
 * @returns {{paint: string, trim: number, accent: number, helmet: number}}
 */
export function liveryFor(driver, index) {
  const team = String(driver.team ?? "").toLowerCase();
  // "RB" was the whole name of a team in 2024, so it cannot be searched for inside other names
  const scheme = TEAM_SCHEMES.find(([name]) => team.includes(name)) ?? (/^(visa cash app )?rb\b/.test(team) ? TEAM_SCHEMES[0] : null);
  return {
    paint: driver.color || "#e10600",
    trim: scheme ? scheme[1] : DEFAULT_TRIM,
    accent: scheme ? scheme[2] : DEFAULT_ACCENT,
    helmet: HELMETS[index % HELMETS.length],
  };
}
