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
