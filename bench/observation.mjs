import assert from "node:assert/strict";
import { observation, failureDetail } from "../frontend/src/observation.ts";

const dock = {
  status: "unknown",
  checks: ["Ping"],
  results: { Ping: { stamp: 100, network: "ok" } },
};
assert.equal(observation(dock, 101), "Erreichbar");
assert.equal(observation(dock, 131), undefined);
assert.equal(observation({ ...dock, maintenance: true }, 101), undefined);
assert.equal(observation({ ...dock, status: "error" }, 101), undefined);
assert.equal(
  failureDetail(
    {
      ...dock,
      status: "error",
      results: { Ping: { stamp: 100, network: "error" } },
    },
    101,
  ),
  "Keine Ping-Antwort",
);
const app = {
  status: "unknown",
  results: { "Mac-Prozess": { stamp: 100, metrics: { Prozess: "läuft" } } },
};
assert.equal(observation(app, 101), "Läuft");
assert.equal(observation({ ...app, stale: true }, 101), undefined);

const noAddress = {
  id: 8,
  name: "Elgato Network Dock 3",
  production: 2,
  status: "unconfigured",
};
const surface = {
  status: "unknown",
  production: 2,
  dependencies: [8],
  checks: ["Oberfläche"],
  results: { Oberfläche: { stamp: 100, communication: "ok" } },
};
assert.equal(observation(surface, 101), "Verbunden");
assert.equal(observation(noAddress, 101, [surface]), undefined);
assert.equal(observation(noAddress, 131, [surface]), undefined);
assert.equal(observation(noAddress, 101, [surface, surface]), undefined);
assert.equal(
  observation(
    {
      ...dock,
      results: { "NDI-Quelle": { stamp: 100, metrics: { announced: true } } },
    },
    101,
  ),
  "Angekündigt",
);
const offline = {
  checks: ["Timer-Client"],
  status: "error",
  results: { "Timer-Client": { stamp: 100, metrics: { online: false } } },
};
assert.equal(failureDetail(offline, 101), "Offline");
assert.equal(failureDetail(offline, 131), undefined);
assert.equal(failureDetail({ ...offline, maintenance: true }, 101), undefined);
const disconnected = {
  ...offline,
  checks: ["Oberfläche"],
  results: { Oberfläche: { stamp: 100, metrics: { isConnected: false } } },
};
assert.equal(failureDetail(disconnected, 101), "Offline");
assert.equal(failureDetail(disconnected, 131), undefined);

import { lastTimecode } from "../frontend/src/lastTimecode.ts";
const tracks = [
  { id: 1, checks: ["ArtTimeCode"] },
  { id: 2, checks: ["MIDI-Timecode"], timecodeLabel: "Signalverlust" },
];
const endFrames = tracks.map(({ id, checks }) => ({
  id,
  name: checks[0],
  metrics: { lost: true, received: 100 + id, timecode: "01:02:03:0" + id },
}));
assert.equal(lastTimecode(endFrames, tracks, 1000).value, "01:02:03:02");
assert.equal(
  lastTimecode(endFrames, tracks, 1000).detail,
  "MTC · Letzter Stand · Signalverlust",
);
assert.equal(
  lastTimecode(endFrames, tracks.slice(0, 1), 1000).detail,
  "Art-Net · Letzter Stand",
);
assert.equal(
  lastTimecode(
    endFrames,
    tracks.map((d) => ({ ...d, maintenance: true })),
    1000,
  ),
  undefined,
);
assert.equal(
  lastTimecode(
    endFrames,
    tracks.map((d) => ({ ...d, stale: true })),
    1000,
  ),
  undefined,
);
assert.equal(lastTimecode([], tracks, 1000), undefined);
