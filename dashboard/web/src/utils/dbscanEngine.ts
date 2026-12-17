export interface DbscanInputPoint {
  x: number;
  y: number;
  mark?: number;
}

export type DbscanPointRole = "core" | "border" | "noise";

export interface DbscanStepFrame {
  stepIndex: number;
  clusterId: number;
  frontierCores: Array<{ x: number; y: number; cluster: number }>;
  newlyAssigned: Array<{
    idx: number;
    cluster: number;
    role: DbscanPointRole;
  }>;
  phaseNote: string;
}

export interface DbscanTraceResult {
  nPoints: number;
  epsKm: number;
  minPts: number;
  labels: Int32Array;
  roles: DbscanPointRole[];
  nClusters: number;
  nCore: number;
  nBorder: number;
  nNoise: number;
  noisePct: number;
  largestFrac: number;
  frames: DbscanStepFrame[];
  hulls: Array<{ cluster_id: number; rings: number[][][] }>;
}

function convexHull2D(pts: Array<[number, number]>): number[][] | null {
  if (pts.length < 3) return null;
  const sorted = [...pts].sort((a, b) =>
    a[0] === b[0] ? a[1] - b[1] : a[0] - b[0]
  );
  const cross = (
    o: [number, number],
    a: [number, number],
    b: [number, number]
  ) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);

  const lower: Array<[number, number]> = [];
  for (const p of sorted) {
    while (
      lower.length >= 2 &&
      cross(lower[lower.length - 2], lower[lower.length - 1], p) <= 0
    ) {
      lower.pop();
    }
    lower.push(p);
  }
  const upper: Array<[number, number]> = [];
  for (let i = sorted.length - 1; i >= 0; i--) {
    const p = sorted[i];
    while (
      upper.length >= 2 &&
      cross(upper[upper.length - 2], upper[upper.length - 1], p) <= 0
    ) {
      upper.pop();
    }
    upper.push(p);
  }
  lower.pop();
  upper.pop();
  const hull = lower.concat(upper);
  if (hull.length < 3) return null;
  hull.push(hull[0]);
  return hull;
}

export function deterministicSamplePoints<T>(items: T[], maxN: number): T[] {
  if (items.length <= maxN || maxN <= 0) return items;
  const out: T[] = [];
  const step = items.length / maxN;
  for (let i = 0; i < maxN; i++) {
    out.push(items[Math.floor(i * step)]);
  }
  return out;
}

export function runDbscanWithTrace(
  points: DbscanInputPoint[],
  epsKm: number,
  minPts: number,
  maxFrames = 75
): DbscanTraceResult {
  const n = points.length;
  const labels = new Int32Array(n).fill(-2); // -2 = unvisited, -1 = noise, >=0 = cluster
  const roles: DbscanPointRole[] = new Array<DbscanPointRole>(n).fill("noise");

  if (n === 0) {
    return {
      nPoints: 0,
      epsKm,
      minPts,
      labels,
      roles,
      nClusters: 0,
      nCore: 0,
      nBorder: 0,
      nNoise: 0,
      noisePct: 0,
      largestFrac: 0,
      frames: [],
      hulls: [],
    };
  }

  const cellSize = Math.max(epsKm, 0.5);
  const epsSq = epsKm * epsKm;
  const buckets = new Map<number, number[]>();
  const keyFor = (cx: number, cy: number) => (cx + 10000) * 100000 + (cy + 10000);

  for (let i = 0; i < n; i++) {
    const cx = Math.floor(points[i].x / cellSize);
    const cy = Math.floor(points[i].y / cellSize);
    const k = keyFor(cx, cy);
    const arr = buckets.get(k);
    if (arr) arr.push(i);
    else buckets.set(k, [i]);
  }

  const getNeighbors = (idx: number): number[] => {
    const px = points[idx].x;
    const py = points[idx].y;
    const cx = Math.floor(px / cellSize);
    const cy = Math.floor(py / cellSize);
    const out: number[] = [];
    for (let dx = -1; dx <= 1; dx++) {
      for (let dy = -1; dy <= 1; dy++) {
        const bucket = buckets.get(keyFor(cx + dx, cy + dy));
        if (!bucket) continue;
        for (let b = 0; b < bucket.length; b++) {
          const j = bucket[b];
          const ddx = points[j].x - px;
          const ddy = points[j].y - py;
          if (ddx * ddx + ddy * ddy <= epsSq) {
            out.push(j);
          }
        }
      }
    }
    return out;
  };

  // Precompute core flags & neighborhoods once
  const neighCache: number[][] = new Array(n);
  const isCore = new Uint8Array(n);
  for (let i = 0; i < n; i++) {
    const nbrs = getNeighbors(i);
    neighCache[i] = nbrs;
    if (nbrs.length >= minPts) {
      isCore[i] = 1;
    }
  }

  const rawWaves: Array<{
    clusterId: number;
    frontierCores: Array<{ x: number; y: number; cluster: number }>;
    newlyAssigned: Array<{ idx: number; cluster: number; role: DbscanPointRole }>;
    phaseNote: string;
  }> = [];

  let clusterId = 0;
  let noiseBatch: Array<{ idx: number; cluster: number; role: DbscanPointRole }> =
    [];

  const flushNoiseBatch = () => {
    if (noiseBatch.length === 0) return;
    rawWaves.push({
      clusterId: -1,
      frontierCores: [],
      newlyAssigned: noiseBatch,
      phaseNote: `${noiseBatch.length} eventos aislados descartados como ruido (< ${minPts} vecinos en ε = ${epsKm.toFixed(0)} km).`,
    });
    noiseBatch = [];
  };

  for (let i = 0; i < n; i++) {
    if (labels[i] !== -2) continue;
    if (!isCore[i]) {
      labels[i] = -1;
      roles[i] = "noise";
      noiseBatch.push({ idx: i, cluster: -1, role: "noise" });
      if (noiseBatch.length >= Math.max(25, Math.ceil(n / 60))) {
        flushNoiseBatch();
      }
      continue;
    }

    flushNoiseBatch();
    const cid = clusterId++;
    const queue: number[] = [i];
    labels[i] = cid;
    roles[i] = "core";

    let head = 0;
    let firstWave = true;
    while (head < queue.length) {
      const waveEnd = queue.length;
      const waveAssigned: Array<{
        idx: number;
        cluster: number;
        role: DbscanPointRole;
      }> = [];
      const waveFront: Array<{ x: number; y: number; cluster: number }> = [];

      if (firstWave) {
        waveAssigned.push({ idx: i, cluster: cid, role: "core" });
        firstWave = false;
      }

      for (let qIdx = head; qIdx < waveEnd; qIdx++) {
        const cur = queue[qIdx];
        if (!isCore[cur]) continue;
        waveFront.push({ x: points[cur].x, y: points[cur].y, cluster: cid });
        const nbrs = neighCache[cur];
        for (let k = 0; k < nbrs.length; k++) {
          const nb = nbrs[k];
          if (labels[nb] === -2 || labels[nb] === -1) {
            labels[nb] = cid;
            const role: DbscanPointRole = isCore[nb] ? "core" : "border";
            roles[nb] = role;
            waveAssigned.push({ idx: nb, cluster: cid, role });
            if (isCore[nb]) {
              queue.push(nb);
            }
          }
        }
      }
      head = waveEnd;

      if (waveAssigned.length > 0 || waveFront.length > 0) {
        // Subsample simultaneous SVG frontier circles when > 36 for 60fps rendering
        const cappedFront =
          waveFront.length <= 36
            ? waveFront
            : deterministicSamplePoints(waveFront, 36);
        rawWaves.push({
          clusterId: cid,
          frontierCores: cappedFront,
          newlyAssigned: waveAssigned,
          phaseNote: `Expandiendo clúster C${cid} desde ${waveFront.length} punto(s) núcleo (+${waveAssigned.length} eventos conectados).`,
        });
      }
    }
  }
  flushNoiseBatch();

  // Compact rawWaves into <= maxFrames smooth frames while preserving all assignments
  const frames: DbscanStepFrame[] = [];
  if (rawWaves.length <= maxFrames) {
    rawWaves.forEach((w, idx) => {
      frames.push({ stepIndex: idx, ...w });
    });
  } else {
    const groupSize = Math.ceil(rawWaves.length / maxFrames);
    for (let s = 0; s < rawWaves.length; s += groupSize) {
      const slice = rawWaves.slice(s, s + groupSize);
      const mergedAssigned: Array<{
        idx: number;
        cluster: number;
        role: DbscanPointRole;
      }> = [];
      let latestFront: Array<{ x: number; y: number; cluster: number }> = [];
      for (const item of slice) {
        for (const a of item.newlyAssigned) mergedAssigned.push(a);
        if (item.frontierCores.length > 0) latestFront = item.frontierCores;
      }
      const last = slice[slice.length - 1];
      frames.push({
        stepIndex: frames.length,
        clusterId: last.clusterId,
        frontierCores: latestFront,
        newlyAssigned: mergedAssigned,
        phaseNote: last.phaseNote,
      });
    }
  }

  let nCore = 0;
  let nBorder = 0;
  let nNoise = 0;
  const clusterPtsMap = new Map<number, Array<[number, number]>>();

  for (let i = 0; i < n; i++) {
    const lbl = labels[i];
    if (lbl < 0) {
      nNoise += 1;
    } else {
      if (roles[i] === "core") nCore += 1;
      else nBorder += 1;
      const arr = clusterPtsMap.get(lbl);
      if (arr) arr.push([points[i].x, points[i].y]);
      else clusterPtsMap.set(lbl, [[points[i].x, points[i].y]]);
    }
  }

  const sortedClusters = Array.from(clusterPtsMap.entries()).sort(
    (a, b) => b[1].length - a[1].length
  );
  const largestCount = sortedClusters[0]?.[1].length ?? 0;

  const hulls: Array<{ cluster_id: number; rings: number[][][] }> = [];
  for (const [cid, cpts] of sortedClusters.slice(0, 14)) {
    const ring = convexHull2D(cpts);
    if (ring) {
      hulls.push({ cluster_id: cid, rings: [ring] });
    }
  }

  return {
    nPoints: n,
    epsKm,
    minPts,
    labels,
    roles,
    nClusters: clusterId,
    nCore,
    nBorder,
    nNoise,
    noisePct: n > 0 ? (100 * nNoise) / n : 0,
    largestFrac: n > 0 ? largestCount / n : 0,
    frames,
    hulls,
  };
}
