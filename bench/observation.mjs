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
  "Online",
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

import { frameOffset } from "../frontend/src/lastTimecode.ts";
const grouped = tracks.map((d) => ({ ...d, options: { tc_group: "Test" } }));
const pair = endFrames.map((f, i) => ({
  ...f,
  metrics: { ...f.metrics, rate: 1, frames: 101 + i * 3, correction: i * 2 },
}));
const diff = () => frameOffset(pair[0], pair, grouped);
assert.equal(diff().text, "Δ +1 F");
pair[1].metrics.frames--;
assert.equal(diff().text, "Δ 0 F");
pair[1].metrics.rate = 2;
assert.equal(diff(), undefined);
for (const f of pair)
  f.metrics = { running: "true", rate: 1, timecode: "01:00:00:00" };
assert.equal(diff(), undefined);
pair[0].difference = { id: 2, name: "MIDI-Timecode", frames: 0.4 };
assert.equal(diff().text, "Δ ≈ -0,4 F");
grouped[1].options.tc_group = "Andere";
assert.equal(diff(), undefined);

import { dashboardCategory } from "../frontend/src/observation.ts";
const moduleDevice = {
  status: "unknown",
  results: { Modul: { stamp: 100, communication: "ok" } },
};
const timerDevice = {
  status: "unknown",
  results: { "Timer-Client": { stamp: 100, communication: "ok" } },
};
for (const d of [app, moduleDevice, surface, timerDevice]) {
  const row = { ...d, observation: observation(d, 101) };
  assert.equal(dashboardCategory(row, "unknown", true), "ok");
  assert.equal(dashboardCategory(row, "unknown", false), "unknown");
  for (const status of ["warning", "error", "maintenance", "stale"])
    assert.equal(dashboardCategory(row, status, true), status);
  assert.equal(
    dashboardCategory(
      { ...d, observation: observation(d, 131) },
      "unknown",
      true,
    ),
    "unknown",
  );
}
for (const label of ["TCP erreichbar", "Erreichbar", undefined])
  assert.equal(
    dashboardCategory({ observation: label }, "unknown", true),
    "unknown",
  );

import { clientName } from "../frontend/src/clientName.ts";
assert.equal(clientName("Foyer"), "Show Timer · Foyer");
assert.equal(clientName("Show Timer · Foyer"), "Show Timer · Foyer");
assert.equal(
  dashboardCategory({ observation: "Online" }, "unknown", true),
  "ok",
);
const ndiOffline = {
  status: "error",
  checks: ["NDI-Quelle"],
  results: { "NDI-Quelle": { stamp: 100, metrics: { announced: false } } },
};
assert.equal(failureDetail(ndiOffline, 101), "Offline");
assert.equal(failureDetail(ndiOffline, 131), undefined);
assert.equal(dashboardCategory(ndiOffline, "error", true), "error");
for (const brand of ["Magewell", "BirdDog"]) {
  const decoder = {
    status: "unknown",
    options: { decoderVia: "api" },
    checks: [brand, "Ping"],
    results: {
      Ping: { stamp: 100, network: "error", metrics: {} },
      [brand]: { stamp: 100, network: "ok", communication: "ok", metrics: {} },
    },
  };
  assert.equal(observation(decoder, 101), "Online");
  decoder.status = "error";
  decoder.results[brand] = {
    stamp: 100,
    communication: "error",
    network: "unknown",
    metrics: {},
  };
  assert.equal(failureDetail(decoder, 101), "Offline");
}

const router = {
  ...dock,
  kind: "Netzwerkgerät",
  name: "Swissonic Stage Router 2 MKII",
  observation: observation(dock, 101),
};
assert.equal(dashboardCategory(router, "unknown", true), "ok");
assert.equal(
  dashboardCategory(
    { ...router, name: "Elgato Network Dock 1" },
    "unknown",
    true,
  ),
  "unknown",
);
assert.equal(
  dashboardCategory({ ...router, checks: ["Ping", "TCP"] }, "unknown", true),
  "unknown",
);
assert.equal(
  dashboardCategory(
    { ...router, observation: observation(router, 131) },
    "unknown",
    true,
  ),
  "unknown",
);
assert.equal(dashboardCategory(router, "error", true), "error");

import { badgeStatus } from "../frontend/src/observation.ts";
for (const [label, checks] of [
  [
    "Modul verbunden",
    ["Modul", "Sony", "Hisense", "BirdDog", "Magewell"],
  ],
  [
    "Verbunden",
    [
      "ATEM",
      "ATEM ISO",
      "Oberfläche",
      "Timer-Client",
      "Companion",
      "Show-Timer",
      "Shure QLXD4",
      "Midas M32R",
      "M4250",
      "QLab OSC",
      "grandMA3 OSC",
      "NDI-Multiview",
    ],
  ],
]) {
  for (const check of checks) {
    const d = {
      status: "unknown",
      checks: [check],
      options: { decoderVia: "companion" },
      results: {
        [check]: {
          stamp: 100,
          communication: "ok",
          operation: "unknown",
          metrics: {},
        },
      },
    };
    const row = { ...d, observation: observation(d, 101) };
    assert.equal(row.observation, label, check);
    assert.equal(badgeStatus(row), "ok", check);
    assert.equal(dashboardCategory(row, "unknown", true), "ok", check);
    assert.equal(dashboardCategory(row, "unknown", false), "unknown");
    assert.equal(observation(d, 131), undefined);
    assert.equal(observation(d, 99), undefined);
    for (const status of [
      "warning",
      "error",
      "critical",
      "stale",
      "maintenance",
    ]) {
      assert.equal(observation({ ...d, status }, 101), undefined);
      assert.equal(badgeStatus({ ...row, status }), status);
    }
    for (const communication of ["unknown", "error", "warning"]) {
      d.results[check].communication = communication;
      assert.equal(observation(d, 101), undefined);
    }
  }
}
for (const check of ["MIDI-Timecode", "ArtTimeCode", "TCP", "Ping"]) {
  const d = {
    status: "unknown",
    results: { [check]: { stamp: 100, communication: "ok", metrics: {} } },
  };
  assert.notEqual(
    badgeStatus({ ...d, observation: observation(d, 101) }),
    "ok",
  );
}
