export function niceTicks(minVal: number, maxVal: number, targetCount = 5): number[] {
  if (!Number.isFinite(minVal) || !Number.isFinite(maxVal)) return [0, 1];
  if (Math.abs(maxVal - minVal) < 1e-12) return [minVal];
  const lo = Math.min(minVal, maxVal);
  const hi = Math.max(minVal, maxVal);
  const roughStep = (hi - lo) / Math.max(1, targetCount - 1);
  const pow10 = Math.pow(10, Math.floor(Math.log10(roughStep)));
  const rel = roughStep / pow10;
  let niceStep = pow10;
  if (rel >= 7.5) niceStep = 10 * pow10;
  else if (rel >= 3.5) niceStep = 5 * pow10;
  else if (rel >= 1.5) niceStep = 2 * pow10;

  const start = Math.ceil((lo - 1e-9 * niceStep) / niceStep) * niceStep;
  const ticks: number[] = [];
  for (let v = start; v <= hi + 1e-9 * niceStep; v += niceStep) {
    ticks.push(Math.abs(v) < 1e-10 ? 0 : Number(v.toPrecision(10)));
    if (ticks.length > 14) break;
  }
  if (ticks.length < 2) {
    return [lo, 0.5 * (lo + hi), hi];
  }
  return ticks;
}

export function fmtTick(v: number, forceDecimals?: number): string {
  if (!Number.isFinite(v)) return "0";
  if (typeof forceDecimals === "number") return v.toFixed(forceDecimals);
  const abs = Math.abs(v);
  if (abs === 0) return "0";
  if (abs >= 10000) return `${(v / 1000).toFixed(0)}k`;
  if (abs >= 100) return v.toFixed(0);
  if (abs >= 10) return v.toFixed(1);
  if (abs >= 1) return v.toFixed(2).replace(/\.00$/, "");
  if (abs >= 0.01) return v.toFixed(2);
  return v.toExponential(1);
}
